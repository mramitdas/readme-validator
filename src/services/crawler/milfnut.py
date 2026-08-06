# src/services/crawler/milfnut.py - Milfnut crawler: fetch video URLs from search pages

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Optional

import requests
from bs4 import BeautifulSoup

from src.core.config import get_crawler_max_pages, get_crawler_max_urls, get_request_timeout, get_user_agent


def _headers() -> dict:
    return {"User-Agent": get_user_agent()}


def collect_urls_from_page(page_url: str) -> List[str]:
    """
    Fetch a single milfnut page and extract all video URLs.
    Returns a list of unique video URLs found on the page.
    """
    try:
        resp = requests.get(page_url, headers=_headers(), timeout=get_request_timeout())
        resp.raise_for_status()
    except Exception as e:
        print(f"⚠️ Failed to fetch {page_url}: {e}")
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    urls = []

    # Look for article elements with class "loop-video"
    articles = soup.find_all("article", class_="loop-video")
    for article in articles:
        a_tag = article.find("a", href=True)
        if a_tag:
            href = a_tag["href"]
            if href and href not in urls:
                urls.append(href)

    # Fallback: look for any links to milfnut.com video pages
    if not urls:
        for a_tag in soup.find_all("a", href=True):
            href = a_tag["href"]
            if href and "milfnut.com" in href and href not in urls:
                # Filter out non-video pages (search, category, etc.)
                if not any(x in href for x in ["/page/", "/?s=", "/category/", "/tag/", "/wp-"]):
                    urls.append(href)

    return urls


def crawl_search_url(
    search_url: str,
    max_pages: Optional[int] = None,
    max_urls: Optional[int] = None,
    last_url: Optional[str] = None,
) -> List[str]:
    """
    Crawl a milfnut search URL and collect all video URLs.

    Args:
        search_url: e.g., https://milfnut.com/?s=mom
        max_pages: Maximum number of pages to crawl (defaults to config)
        max_urls: Maximum number of URLs to collect (defaults to config)
        last_url: Stop when this URL is found (already in DB)

    Returns:
        List of unique video URLs
    """
    max_pages = max_pages or get_crawler_max_pages()
    max_urls = max_urls or get_crawler_max_urls()
    all_urls: List[str] = []
    page = 1

    # Parse the base search URL
    base_url = search_url
    if "?" in search_url:
        base_url, query = search_url.split("?", 1)
    else:
        query = ""

    while page <= max_pages and len(all_urls) < max_urls:
        # Construct page URL
        if page == 1:
            page_url = search_url
        else:
            if query:
                page_url = f"{base_url}/page/{page}/?{query}"
            else:
                page_url = f"{base_url}/page/{page}/"

        print(f"🔎 Crawling: {page_url}")

        urls = collect_urls_from_page(page_url)
        if not urls:
            print(f"⚠️ No URLs found on page {page}, stopping.")
            break

        for url in urls:
            if url not in all_urls:
                all_urls.append(url)

            # Stop if we found the last URL (already in DB)
            if last_url and url == last_url:
                print(f"🎯 Found last URL: {url}, stopping crawl.")
                return all_urls

            # Stop if we've reached the max URL limit
            if len(all_urls) >= max_urls:
                print(f"⏹️ Reached max URL limit ({max_urls}), stopping.")
                return all_urls

        page += 1

    print(f"✅ Crawl complete: {len(all_urls)} unique URLs collected")
    return all_urls


def collect_urls(keyword: str, target_url: str, max_pages: int = 100):
    """Collect URLs for a keyword, stopping when target_url is found."""
    collected_urls = []
    page = 1
    found = False

    while page <= max_pages and not found:
        url = f"https://milfnut.com/page/{page}/?s={keyword}"
        print(f"🔎 Visiting: {url}")

        try:
            response = requests.get(url, headers=_headers(), timeout=get_request_timeout())
            response.raise_for_status()
        except Exception as e:
            print(f"⚠️ Failed to fetch {url}: {e}")
            break

        soup = BeautifulSoup(response.text, "html.parser")
        articles = soup.find_all("article", class_="loop-video")

        for article in articles:
            a_tag = article.find("a", href=True)
            if not a_tag:
                continue

            href = a_tag["href"]

            # Avoid duplicates
            if href not in collected_urls:
                collected_urls.append(href)

            # Stop once target URL found
            if href == target_url:
                print(f"🎯 Found target URL: {href}")
                found = True
                break

        page += 1

    return collected_urls


def collect_all_urls(
    target: Dict[str, str], max_pages: int = 10, max_workers: int = 5
):
    """
    Run collect_urls() concurrently for multiple keywords with target URLs.
    Returns a unique list of collected URLs.
    """
    all_urls = set()

    def task(keyword, target_url):
        urls = collect_urls(keyword, target_url, max_pages)
        print(f"✅ Finished crawling for keyword: '{keyword}' ({len(urls)} URLs)")
        return urls

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(task, keyword, target_url): keyword
            for keyword, target_url in target.items()
        }

        for future in as_completed(futures):
            keyword = futures[future]
            try:
                urls = future.result()
                all_urls.update(urls)
            except Exception as e:
                print(f"⚠️ Error while processing '{keyword}': {e}")

    return list(all_urls)
