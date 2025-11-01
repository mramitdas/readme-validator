from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from bs4 import BeautifulSoup


def collect_urls(keyword: str, target_url: str, max_pages: int = 100):
    collected_urls = []
    page = 1
    found = False

    while page <= max_pages and not found:
        url = f"https://milfnut.com/page/{page}/?s={keyword}"
        print(f"🔎 Visiting: {url}")

        try:
            response = requests.get(url, timeout=10)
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
    target: dict[str, str], max_pages: int = 10, max_workers: int = 5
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


if __name__ == "__main__":
    target = {
        "mom": "https://random.com/mom123",
        "mother": "https://random.com/teacher456",
        "son": "https://random.com/office789",
    }

    unique_urls = collect_all_urls(target, max_pages=30, max_workers=3)

    print(f"\n🔗 Total unique URLs collected: {len(unique_urls)}")
