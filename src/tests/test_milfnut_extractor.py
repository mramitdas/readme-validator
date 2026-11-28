import base64
import html
import urllib.parse

import pytest

from src.services.downloader import milfnut


class _Resp:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        pass


def _serve(monkeypatch, page_html):
    monkeypatch.setattr(milfnut.requests, "get", lambda *a, **k: _Resp(page_html))


def _srcdoc(player_html):
    return html.escape(player_html)


def test_extracts_from_srcdoc_skipping_ad_iframe(monkeypatch):
    page = (
        "<html><head><title>My Title</title></head><body>"
        f'<iframe srcdoc="{_srcdoc("<div>ad</div>")}"></iframe>'
        '<iframe srcdoc="'
        + _srcdoc(
            '<video poster="https://cdn/p.png">'
            '<source src="https://cdn/v.m3u8" type="application/x-mpegURL"></video>'
        )
        + '"></iframe></body></html>'
    )
    _serve(monkeypatch, page)

    info = milfnut.extract_download_url("https://milfnut.com/x/")

    assert info["url"] == "https://cdn/v.m3u8"
    assert info["title"] == "My Title"
    assert info["poster"] == "https://cdn/p.png"


def test_extracts_from_legacy_q_param(monkeypatch):
    inner = urllib.parse.quote(
        '<video><source src="https://cdn/old.m3u8"></video>', safe=""
    )
    q = base64.b64encode(f"tag={inner}".encode()).decode()
    page = (
        "<html><head><title>Old Title</title></head><body>"
        f'<iframe src="https://player.example/?q={q}"></iframe></body></html>'
    )
    _serve(monkeypatch, page)

    info = milfnut.extract_download_url("https://milfnut.com/old/")

    assert info["url"] == "https://cdn/old.m3u8"
    assert info["title"] == "Old Title"


def test_raises_when_no_player(monkeypatch):
    _serve(monkeypatch, "<html><body><p>Nothing here</p></body></html>")

    with pytest.raises(ValueError, match="No player iframe"):
        milfnut.extract_download_url("https://milfnut.com/none/")
