# src/services/downloader/milfnut.py - Milfnut-specific download link extraction

import base64
import html
import re
import urllib.parse

import requests

from src.core.config import get_request_timeout, get_user_agent


def _headers() -> dict:
    return {"User-Agent": get_user_agent()}


def extract_download_url(page_url: str) -> dict:
    """
    Extract the best-quality download URL (m3u8) from a milfnut.com video page.

    Flow:
    1. Fetch the page HTML
    2. Find the iframe with the player (clean-tube-player)
    3. Decode the base64 'q' parameter to get the video HTML
    4. Extract the m3u8 source URL from the decoded HTML

    Returns dict with keys: url, title, ext, poster
    """
    # 1. Fetch the page
    resp = requests.get(page_url, headers=_headers(), timeout=get_request_timeout())
    resp.raise_for_status()
    page_html = resp.text

    # 2. Find the player HTML. Older markup used an iframe src with a base64
    # 'q' param; newer markup embeds escaped player HTML in iframe srcdoc.
    iframe_match = re.search(r'<iframe[^>]*src=["\']([^"\']+)["\']', page_html)
    if iframe_match:
        # 3. Extract and decode the q parameter
        iframe_url = iframe_match.group(1)
        q_match = re.search(r"[?&]q=([^&]+)", iframe_url)
        if not q_match:
            raise ValueError(f"No 'q' parameter found in iframe URL: {iframe_url}")

        q_encoded = q_match.group(1)
        try:
            decoded = base64.b64decode(q_encoded).decode("utf-8")
        except Exception as e:
            raise ValueError(f"Failed to decode player parameter: {e}")

        # 4. Parse the tag parameter (URL-encoded HTML)
        tag_match = re.search(r"tag=([^&]+)", decoded)
        if not tag_match:
            raise ValueError(f"No 'tag' parameter found in decoded player data")

        tag_html = urllib.parse.unquote(tag_match.group(1))
    else:
        # 3. Decode the srcdoc attribute; some iframes are ads, so pick the
        # first candidate that actually carries an m3u8 source.
        raw_docs = re.findall(r'<iframe[^>]*srcdoc="([^"]*)"', page_html) + re.findall(
            r"<iframe[^>]*srcdoc='([^']*)'", page_html
        )
        tag_html = ""
        for raw in raw_docs:
            candidate = html.unescape(raw)
            if re.search(r'<source[^>]*src="([^"]+\.m3u8)"', candidate):
                tag_html = candidate
                break
        if not tag_html:
            raise ValueError(f"No player iframe found on page: {page_url}")

    # 5. Extract the m3u8 source URL
    src_match = re.search(r'<source[^>]*src="([^"]+\.m3u8)"', tag_html)
    if not src_match:
        raise ValueError(f"No m3u8 source found in player HTML")

    m3u8_url = src_match.group(1)

    # 6. Extract title from the page
    title_match = re.search(r"<title>([^<]+)</title>", page_html)
    title = html.unescape(title_match.group(1).strip()) if title_match else ""

    # 7. Extract poster URL
    poster_match = re.search(r'poster="([^"]+)"', tag_html)
    poster = poster_match.group(1) if poster_match else ""

    return {
        "url": m3u8_url,
        "title": title,
        "ext": "mp4",
        "poster": poster,
    }
