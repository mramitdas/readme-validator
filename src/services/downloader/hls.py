# src/services/downloader/hls.py - Parallel HLS segment downloader with merging

import concurrent.futures
import os
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.parse
from typing import Dict, List, Optional, Tuple

import requests

from src.core.config import get_parallel_segments, get_request_timeout, get_user_agent


class DownloadCancelled(Exception):
    """Raised when a download is stopped via its cancel event."""


class SegmentDownloadError(Exception):
    """Raised when a single segment still fails after every retry."""

    def __init__(self, index: int, total: int, cause: BaseException):
        self.index = index
        self.total = total
        self.cause = cause
        super().__init__(f"segment {index + 1}/{total} failed after retries: {cause}")


# Seconds before the first retry; doubles on each further attempt.
_RETRY_BACKOFF = 0.5
_DEFAULT_RETRIES = 3

# Cap on the pre-flight HEAD flood. Large playlists are sampled and scaled
# up so probing a 500-segment stream does not send 500 requests up front.
_MAX_PROBE_HEADS = 12


def _headers() -> dict:
    return {"User-Agent": get_user_agent()}


def parse_m3u8(playlist_content: str) -> List[str]:
    """
    Parse an m3u8 playlist and return the list of segment filenames/URLs.
    Handles both relative and absolute segment URLs.
    """
    segments = []
    lines = playlist_content.strip().split("\n")
    for i, line in enumerate(lines):
        line = line.strip()
        if line.startswith("#EXTINF"):
            # Next non-comment line is the segment
            for j in range(i + 1, len(lines)):
                seg = lines[j].strip()
                if seg and not seg.startswith("#"):
                    segments.append(seg)
                    break
    return segments


def resolve_segment_url(m3u8_url: str, segment: str) -> str:
    """Resolve a segment filename to a full URL."""
    if segment.startswith("http://") or segment.startswith("https://"):
        return segment
    # Relative URL - resolve against the m3u8 URL
    base = m3u8_url.rsplit("/", 1)[0] + "/"
    return urllib.parse.urljoin(base, segment)


def _sample_indices(count: int, limit: int) -> List[int]:
    """Evenly spaced indices covering the whole playlist, capped at `limit`."""
    if count <= limit:
        return list(range(count))
    step = count / limit
    return sorted({int(i * step) for i in range(limit)})


def probe_stream_size(
    m3u8_url: str,
    max_workers: Optional[int] = None,
    cancel_event: Optional[threading.Event] = None,
    pause_event: Optional[threading.Event] = None,
) -> Tuple[int, int]:
    """
    Pre-flight size probe: fetch the playlist, HEAD a sample of the segments
    in parallel, and extrapolate. Used to show total size + ETA before the
    download begins. Sampling keeps the probe from doubling the request load
    on large playlists, which can trip origin rate limits.

    Returns (total_bytes, segment_count). Returns 0 for the size when no
    sampled HEAD reported a length.

    Honors cancel_event (abort) and pause_event (wait between HEAD batches).
    """
    max_workers = max_workers or get_parallel_segments()

    resp = requests.get(m3u8_url, headers=_headers(), timeout=get_request_timeout())
    resp.raise_for_status()
    segments = parse_m3u8(resp.text)
    if not segments:
        raise ValueError(f"No segments found in m3u8 playlist: {m3u8_url}")

    seg_urls = [resolve_segment_url(m3u8_url, s) for s in segments]
    total_segments = len(seg_urls)
    sample_urls = [seg_urls[i] for i in _sample_indices(total_segments, _MAX_PROBE_HEADS)]

    def head_size(seg_url: str) -> Optional[int]:
        try:
            if cancel_event is not None and cancel_event.is_set():
                raise DownloadCancelled()
            head = requests.head(
                seg_url, headers=_headers(), timeout=get_request_timeout()
            )
            head.raise_for_status()
            return int(head.headers.get("Content-Length") or 0) or None
        except DownloadCancelled:
            raise
        except Exception:
            return None

    sizes: List[Optional[int]] = []
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(head_size, u) for u in sample_urls]
            for future in concurrent.futures.as_completed(futures):
                if cancel_event is not None and cancel_event.is_set():
                    raise DownloadCancelled()
                # Cooperative pause between HEAD results.
                while pause_event is not None and pause_event.is_set():
                    if cancel_event is not None and cancel_event.is_set():
                        raise DownloadCancelled()
                    time.sleep(0.2)
                sizes.append(future.result())
    except DownloadCancelled:
        raise

    known = [s for s in sizes if s is not None and s > 0]
    if known:
        avg = sum(known) / len(known)
        return int(avg * total_segments), total_segments

    return 0, total_segments


def _remove_quiet(path: str) -> None:
    """Delete a segment file, ignoring anything already gone."""
    try:
        os.remove(path)
    except OSError:
        pass


def _fetch_segment(
    seg_url: str,
    output_path: str,
    cancel_event: Optional[threading.Event],
    pause_event: Optional[threading.Event],
) -> int:
    """
    Single attempt at fetching one segment. Returns the bytes written.

    Raises on any problem: HTTP error, connection dropped mid-body, body
    shorter than the declared Content-Length, or an empty body. Callers must
    treat a raised error as "this segment is not usable".
    """
    # Cooperative pause: wait while paused, still observing cancel.
    while pause_event is not None and pause_event.is_set():
        if cancel_event is not None and cancel_event.is_set():
            raise DownloadCancelled()
        time.sleep(0.2)

    if cancel_event is not None and cancel_event.is_set():
        raise DownloadCancelled()

    # Stream in chunks so pause/cancel can interrupt mid-transfer.
    with requests.get(
        seg_url, headers=_headers(), timeout=get_request_timeout(), stream=True
    ) as resp:
        resp.raise_for_status()
        declared = resp.headers.get("Content-Length")
        written = 0
        with open(output_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=64 * 1024):
                # Cooperative pause/cancel within a large segment.
                while pause_event is not None and pause_event.is_set():
                    if cancel_event is not None and cancel_event.is_set():
                        raise DownloadCancelled()
                    time.sleep(0.2)
                if cancel_event is not None and cancel_event.is_set():
                    raise DownloadCancelled()
                if chunk:
                    f.write(chunk)
                    written += len(chunk)

    if written == 0:
        raise IOError("empty response body")
    if declared and written != int(declared):
        raise IOError(f"truncated body: got {written} of {declared} bytes")
    return written


def download_segment(
    seg_url: str,
    output_path: str,
    index: int,
    total: int,
    cancel_event: Optional[threading.Event] = None,
    pause_event: Optional[threading.Event] = None,
    retries: int = _DEFAULT_RETRIES,
) -> Tuple[int, int]:
    """
    Download a single HLS segment with retries.
    Returns (index, bytes_downloaded).

    A failed attempt never leaves a partial file behind, so a retry always
    starts clean. When every attempt fails, SegmentDownloadError is raised —
    the caller fails the whole download rather than merging a truncated
    stream into a file that looks complete.
    """
    last_error: Optional[BaseException] = None

    for attempt in range(retries + 1):
        try:
            written = _fetch_segment(seg_url, output_path, cancel_event, pause_event)
            return index, written
        except DownloadCancelled:
            _remove_quiet(output_path)
            raise
        except Exception as e:
            last_error = e
            _remove_quiet(output_path)
            if attempt < retries:
                delay = _RETRY_BACKOFF * (2 ** attempt)
                if delay:
                    time.sleep(delay)

    print(
        f"⚠️ Segment {index}/{total} failed after {retries + 1} attempts: {last_error}"
    )
    raise SegmentDownloadError(index, total, last_error)


def _merge_segments(
    concat_file: str,
    output_path: str,
    cancel_event: Optional[threading.Event] = None,
) -> str:
    """
    Merge the segment files listed in `concat_file` into `output_path` with
    ffmpeg, falling back to a re-encode when a stream copy is not possible.

    Raises DownloadCancelled when cancel_event fires mid-merge.
    """
    print("🔗 Merging segments with ffmpeg...")

    proc_holder = {}

    def run_ffmpeg(cmd: List[str]) -> subprocess.CompletedProcess:
        proc = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        proc_holder["proc"] = proc
        try:
            out, err = proc.communicate(timeout=600)
        except subprocess.TimeoutExpired:
            proc.kill()
            out, err = proc.communicate()
            raise RuntimeError("ffmpeg merge timed out")
        return subprocess.CompletedProcess(proc.args, proc.returncode, out, err)

    def merge_with_cancel(cmd: List[str]) -> Optional[subprocess.CompletedProcess]:
        """Run ffmpeg, polling cancel_event; kill the subprocess on cancel."""
        proc_holder.clear()
        executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        try:
            future = executor.submit(run_ffmpeg, cmd)
            while True:
                if cancel_event is not None and cancel_event.is_set():
                    proc = proc_holder.get("proc")
                    if proc is not None:
                        proc.kill()
                    future.cancel()
                    return None
                if future.done():
                    return future.result()
                time.sleep(0.2)
        finally:
            executor.shutdown(wait=False)

    cmd = [
        "ffmpeg",
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", concat_file,
        "-c", "copy",
        output_path,
    ]

    result = merge_with_cancel(cmd)
    if result is None:
        raise DownloadCancelled()

    if result.returncode != 0:
        # Try with re-encode as fallback
        print("⚠️ Direct copy failed, re-encoding...")
        cmd = [
            "ffmpeg",
            "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", concat_file,
            "-c:v", "libx264",
            "-c:a", "aac",
            output_path,
        ]
        result = merge_with_cancel(cmd)
        if result is None:
            raise DownloadCancelled()
        if result.returncode != 0:
            raise RuntimeError(f"ffmpeg merge failed: {result.stderr[-500:]}")

    return output_path


def download_hls_parallel(
    m3u8_url: str,
    output_path: str,
    max_workers: Optional[int] = None,
    progress_callback=None,
    cancel_event: Optional[threading.Event] = None,
    pause_event: Optional[threading.Event] = None,
) -> str:
    """Download HLS stream in parallel and merge with ffmpeg."""
    return _download_hls_parallel_impl(
        m3u8_url,
        output_path,
        max_workers or get_parallel_segments(),
        progress_callback,
        cancel_event,
        pause_event,
    )


def _download_hls_parallel_impl(
    m3u8_url: str,
    output_path: str,
    max_workers: int = 16,
    progress_callback=None,
    cancel_event: Optional[threading.Event] = None,
    pause_event: Optional[threading.Event] = None,
) -> str:
    """
    Download an HLS stream by downloading all segments in parallel,
    then merging them into a single file using ffmpeg.

    Args:
        m3u8_url: URL of the m3u8 playlist
        output_path: Path to save the final merged file
        max_workers: Number of parallel segment downloads
        progress_callback: Optional callback(completed, total, bytes_downloaded)
        cancel_event: When set, downloads abort and temp files are removed
        pause_event: When set, segment downloads pause in place

    Returns:
        Path to the merged output file

    Raises:
        DownloadCancelled: If cancel_event was set during download
    """
    # 1. Fetch the m3u8 playlist
    resp = requests.get(m3u8_url, headers=_headers(), timeout=get_request_timeout())
    resp.raise_for_status()
    playlist = resp.text

    # 2. Parse segments
    segments = parse_m3u8(playlist)
    if not segments:
        raise ValueError(f"No segments found in m3u8 playlist: {m3u8_url}")

    total_segments = len(segments)
    print(f"📋 Found {total_segments} segments, downloading with {max_workers} parallel workers...")

    # 3. Create temp directory for segments
    temp_dir = tempfile.mkdtemp(prefix="swiftgrab_")
    seg_paths = [os.path.join(temp_dir, f"seg_{i:05d}.ts") for i in range(total_segments)]

    # 4. Resolve all segment URLs
    seg_urls = [resolve_segment_url(m3u8_url, s) for s in segments]

    try:
        # 5. Download all segments in parallel
        completed = 0
        total_bytes = 0
        start_time = time.time()

        failures: List[BaseException] = []

        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(
                    download_segment,
                    seg_urls[i],
                    seg_paths[i],
                    i,
                    total_segments,
                    cancel_event,
                    pause_event,
                ): i
                for i in range(total_segments)
            }

            for future in concurrent.futures.as_completed(futures):
                if cancel_event is not None and cancel_event.is_set():
                    raise DownloadCancelled()
                try:
                    _, bytes_dl = future.result()
                except DownloadCancelled:
                    raise
                except Exception as e:
                    # A failed segment is recorded, never counted as progress.
                    failures.append(e)
                    continue

                completed += 1
                total_bytes += bytes_dl

                if progress_callback:
                    progress_callback(completed, total_segments, total_bytes)

                if completed % 10 == 0 or completed == total_segments:
                    elapsed = time.time() - start_time
                    speed = total_bytes / elapsed / 1024 / 1024 if elapsed > 0 else 0
                    print(f"  ⬇️ {completed}/{total_segments} segments ({speed:.1f} MB/s)")

        # Never merge a partial stream: every segment must exist and be
        # non-empty. Without this check ffmpeg happily concatenates the
        # 0-byte leftovers of failed requests into a short but valid file
        # that the queue would then record as a completed download.
        missing = [
            path
            for path in seg_paths
            if not os.path.exists(path) or os.path.getsize(path) == 0
        ]
        if failures or missing:
            # Aggregate by root cause so the error says *why* segments died
            # (ReadTimeout vs ConnectionError vs 5xx), not just how many.
            causes: Dict[str, int] = {}
            for failure in failures:
                root = getattr(failure, "cause", failure)
                name = type(root).__name__
                causes[name] = causes.get(name, 0) + 1
            cause_summary = ", ".join(
                f"{count} x {name}"
                for name, count in sorted(causes.items(), key=lambda kv: -kv[1])
            )
            raise RuntimeError(
                f"{len(failures)}/{total_segments} segments failed after retries "
                f"[{cause_summary}]; {len(missing)} segment files missing or "
                f"empty (first: {failures[0] if failures else 'unknown'})"
            )

        elapsed = time.time() - start_time
        speed = total_bytes / elapsed / 1024 / 1024 if elapsed > 0 else 0
        print(f"✅ Downloaded {total_segments} segments in {elapsed:.1f}s ({speed:.1f} MB/s)")

        # 6. Merge segments using ffmpeg
        merge_start = time.time()

        # Create concat list file
        concat_file = os.path.join(temp_dir, "concat.txt")
        with open(concat_file, "w") as f:
            for seg_path in seg_paths:
                f.write(f"file '{seg_path}'\n")

        _merge_segments(concat_file, output_path, cancel_event)

        merge_time = time.time() - merge_start
        print(f"✅ Merged in {merge_time:.1f}s")

    finally:
        # Always clean up temp files, even on cancellation/failure
        shutil.rmtree(temp_dir, ignore_errors=True)

    return output_path
