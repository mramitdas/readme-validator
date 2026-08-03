import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from bs4 import BeautifulSoup


def get_video_links(url: str) -> list[str]:
    """Fetch all video links from a page where <a id='videolink'> exists."""
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
    except requests.RequestException as e:
        # print(f"Error fetching {url}: {e}")
        return []

    soup = BeautifulSoup(response.text, "html.parser")
    return [
        f"https:{a.get('href')}"
        for a in soup.find_all("a", id="videolink")
        if a.get("href")
    ]


def crawl_until_found(
    base_url: str, target_domain: str, start_x: int = 1, delay: float = 1.0
):
    """Increment x, visit each page, collect all URLs, and stop when target_domain is found."""
    x = start_x
    all_urls = []

    while True:
        page_url = f"{base_url.rstrip('/')}/{x}"
        # print(f"Visiting: {page_url}")
        links = get_video_links(page_url)

        # Accumulate URLs
        all_urls.extend(links)

        # if not links:
        # print(f"No video links found on {page_url}")
        # else:
        # print(f"Found {len(links)} links")

        # Check if target_domain is in the list
        matching_links = [link for link in links if target_domain in link]
        if matching_links:
            # print(f"✅ Found {target_domain} on {page_url}")
            return {
                "found_on": page_url,
                "matching_links": matching_links,
                "all_urls": all_urls,
            }

        # Optional delay between requests
        time.sleep(delay)
        x += 1


def get_video_tags(url: str) -> list[str]:
    """Extract tags from <div id='videotags'> <a> elements."""
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
    except requests.RequestException as e:
        # print(f"❌ Error fetching {url}: {e}")
        return []

    soup = BeautifulSoup(response.text, "html.parser")
    wrapper = soup.find("div", id="incflix-videowrap")
    tag_div = wrapper.find("div", id="videotags")

    if not wrapper:
        return []

    tag_div = wrapper.find("div", id="videotags")
    if not tag_div:
        return []

    return [
        a.get_text(strip=True).lower()
        for a in tag_div.find_all("a")
        if a.get_text(strip=True)
    ]


def filter_urls_by_tags(
    urls: list[str], exclude_tags: list[str], max_workers=10
) -> list[str]:
    """Remove URLs whose video tags match any of the exclude tags."""
    filtered_urls = []
    included_tags = set()
    exclude_tags = [tag.lower() for tag in exclude_tags]  # normalize for comparison

    def process_url(url):
        tags = get_video_tags(url)
        return url, tags

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(process_url, url): url for url in urls}
        for future in as_completed(futures):
            url, tags = future.result()
            included_tags.update(tags)

            if not tags:
                filtered_urls.append(url)
                continue

            if any(tag in exclude_tags for tag in tags):
                # URL is dropped
                continue
            else:
                filtered_urls.append(url)

    return filtered_urls, included_tags


def main(target_url):
    base_url = "https://www.incestflix.com/tag/Mother/page"

    result = crawl_until_found(base_url, target_url)
    all_urls = result["all_urls"]
    
    first_url = all_urls[0]
    
    excluded_tags = ["joi", "virtual taboo", "virtual sex", "dirty talk"]
    filtered_urls, tags = filter_urls_by_tags(all_urls, excluded_tags)

    return first_url, filtered_urls, tags


if __name__ == "__main__":
    main(target_domain="")
