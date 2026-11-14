"""Tests for HLS segment download failure handling and size probing.

Regression coverage for truncated downloads: a segment that fails (timeout,
5xx, short or empty body) must never be silently merged into the output.
"""

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import pytest

from src.services.downloader import hls


# --- Local HTTP server used as a fake CDN ---------------------------------


class Route:
    """One canned response. content_length may exceed len(body) to simulate a
    connection that dies mid-transfer."""

    def __init__(self, status=200, body=b"", content_length=None):
        self.status = status
        self.body = body
        self.content_length = len(body) if content_length is None else content_length


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def do_GET(self):
        self._serve("GET")

    def do_HEAD(self):
        self._serve("HEAD")

    def _serve(self, method):
        path = urlparse(self.path).path
        self.server.hits.append((method, path))
        queue = self.server.routes.get(path)
        if not queue:
            self.send_error(404)
            return
        # Pop unless it is the last response, which then repeats forever.
        route = queue.pop(0) if len(queue) > 1 else queue[0]
        self.send_response(route.status)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(route.content_length))
        self.send_header("Connection", "close")
        self.end_headers()
        if method == "GET" and route.body:
            self.wfile.write(route.body)
        self.close_connection = True


class _CDNServer(ThreadingHTTPServer):
    # socketserver defaults to a listen backlog of 5, which is too small for
    # the probe test that fires 12 concurrent HEAD requests - the surplus
    # connections get refused and the request never reaches the handler.
    request_queue_size = 128
    daemon_threads = True


@pytest.fixture(scope="module")
def cdn():
    server = _CDNServer(("127.0.0.1", 0), _Handler)
    server.routes = {}
    server.hits = []
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server
    server.shutdown()
    server.server_close()


@pytest.fixture(autouse=True)
def _cdn_reset(cdn):
    cdn.routes.clear()
    cdn.hits.clear()


@pytest.fixture(autouse=True)
def _no_proxy(monkeypatch):
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
        monkeypatch.setenv(key, "")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    monkeypatch.setenv("no_proxy", "127.0.0.1,localhost")


@pytest.fixture(autouse=True)
def _no_retry_backoff(monkeypatch):
    monkeypatch.setattr(hls, "_RETRY_BACKOFF", 0.0)


def _url(cdn, path):
    return f"http://127.0.0.1:{cdn.server_address[1]}{path}"


def _playlist(*names):
    lines = ["#EXTM3U", "#EXT-X-TARGETDURATION:6", "#EXT-X-PLAYLIST-TYPE:VOD"]
    for name in names:
        lines.append("#EXTINF:6.0,")
        lines.append(name)
    lines.append("#EXT-X-ENDLIST")
    return "\n".join(lines) + "\n"


# --- download_segment -------------------------------------------------------


def test_segment_retry_then_success(cdn, tmp_path):
    body = b"A" * 5000
    cdn.routes["/seg1.ts"] = [Route(500), Route(200, body)]
    out = tmp_path / "seg.ts"

    index, written = hls.download_segment(_url(cdn, "/seg1.ts"), str(out), 0, 1)

    assert (index, written) == (0, 5000)
    assert out.read_bytes() == body
    assert len([h for h in cdn.hits if h[1] == "/seg1.ts"]) == 2


def test_segment_failure_raises_after_retries(cdn, tmp_path):
    cdn.routes["/always500.ts"] = [Route(500, b"nope")]
    out = tmp_path / "seg.ts"

    with pytest.raises(hls.SegmentDownloadError):
        hls.download_segment(_url(cdn, "/always500.ts"), str(out), 3, 10)

    assert not out.exists(), "failed segment must not leave a file behind"
    # 1 initial attempt + 3 retries
    assert len(cdn.hits) == 4


def test_segment_short_body_detected(cdn, tmp_path):
    cdn.routes["/short.ts"] = [Route(200, b"x" * 100, content_length=1000)]
    out = tmp_path / "seg.ts"

    with pytest.raises(hls.SegmentDownloadError):
        hls.download_segment(_url(cdn, "/short.ts"), str(out), 1, 4)

    assert not out.exists()


def test_segment_empty_body_is_failure(cdn, tmp_path):
    cdn.routes["/empty.ts"] = [Route(200, b"", content_length=0)]
    out = tmp_path / "seg.ts"

    with pytest.raises(hls.SegmentDownloadError):
        hls.download_segment(_url(cdn, "/empty.ts"), str(out), 2, 4)

    assert not out.exists()


def test_segment_respects_cancel(cdn, tmp_path):
    import threading as _threading

    cdn.routes["/cancel.ts"] = [Route(200, b"data")]
    cancel = _threading.Event()
    cancel.set()
    out = tmp_path / "seg.ts"

    with pytest.raises(hls.DownloadCancelled):
        hls.download_segment(
            _url(cdn, "/cancel.ts"), str(out), 0, 1, cancel_event=cancel
        )

    assert not out.exists()
    assert cdn.hits == []


# --- download_hls_parallel --------------------------------------------------


def test_download_fails_when_any_segment_fails(cdn, tmp_path, monkeypatch):
    cdn.routes["/pl.m3u8"] = [Route(200, _playlist("ok.ts", "bad.ts").encode())]
    cdn.routes["/ok.ts"] = [Route(200, b"O" * 1000)]
    cdn.routes["/bad.ts"] = [Route(500)]
    monkeypatch.setattr(hls, "_merge_segments", _fake_merge)
    out = tmp_path / "out.mp4"

    with pytest.raises(RuntimeError, match="segments failed") as exc:
        hls.download_hls_parallel(_url(cdn, "/pl.m3u8"), str(out))

    # The message must name the root cause, not just the count.
    assert "HTTPError" in str(exc.value)
    assert not out.exists(), "truncated download must not be reported as output"


def test_download_succeeds_when_all_segments_ok(cdn, tmp_path, monkeypatch):
    cdn.routes["/pl.m3u8"] = [
        Route(200, _playlist("a.ts", "b.ts", "c.ts").encode())
    ]
    cdn.routes["/a.ts"] = [Route(200, b"A" * 500)]
    cdn.routes["/b.ts"] = [Route(200, b"B" * 700)]
    cdn.routes["/c.ts"] = [Route(200, b"C" * 900)]
    monkeypatch.setattr(hls, "_merge_segments", _fake_merge)
    out = tmp_path / "out.mp4"

    result = hls.download_hls_parallel(_url(cdn, "/pl.m3u8"), str(out))

    assert result == str(out)
    assert out.exists()
    for name in ("/a.ts", "/b.ts", "/c.ts"):
        assert any(h[1] == name for h in cdn.hits)


def _fake_merge(concat_file, output_path, cancel_event=None):
    with open(output_path, "wb") as handle:
        handle.write(b"M" * 100)
    return output_path


# --- probe_stream_size ------------------------------------------------------


def _head_route(size):
    return Route(200, b"", content_length=size)


def test_probe_sums_small_playlist_exactly(cdn):
    cdn.routes["/small.m3u8"] = [Route(200, _playlist("a.ts", "b.ts").encode())]
    cdn.routes["/a.ts"] = [_head_route(1000)]
    cdn.routes["/b.ts"] = [_head_route(3000)]

    total, count = hls.probe_stream_size(_url(cdn, "/small.m3u8"))

    assert count == 2
    assert total == 4000


def test_probe_samples_large_playlist(cdn):
    names = [f"s{i:03d}.ts" for i in range(40)]
    cdn.routes["/big.m3u8"] = [Route(200, _playlist(*names).encode())]
    for name in names:
        cdn.routes[f"/{name}"] = [_head_route(1000)]

    total, count = hls.probe_stream_size(_url(cdn, "/big.m3u8"))

    assert count == 40
    assert total == 40_000
    head_hits = [h for h in cdn.hits if h[0] == "HEAD"]
    assert len(head_hits) == hls._MAX_PROBE_HEADS
