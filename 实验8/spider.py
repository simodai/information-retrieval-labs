import sys
import os
sys.stdout.reconfigure(encoding='utf-8')

import re
import time
import hashlib
import urllib.request
import urllib.parse
import urllib.robotparser
from collections import deque

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

SEED_URL = "http://scst.suda.edu.cn"
ALLOWED_DOMAIN = "scst.suda.edu.cn"
HTML_DIR = os.path.join(BASE_DIR, "html_pages")
DELAY = 1.0
MAX_PAGES = 100
TIMEOUT = 15

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}


def normalize_url(url, base_url):
    url = url.strip()
    url = url.split("#")[0]
    if not url:
        return None
    url = urllib.parse.urljoin(base_url, url)
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return None
    if parsed.netloc.lower() != ALLOWED_DOMAIN:
        return None
    path = parsed.path.lower()
    if path.endswith(".pdf") or path.endswith(".doc") or path.endswith(".docx"):
        return None
    if path.endswith(".jpg") or path.endswith(".png") or path.endswith(".gif"):
        return None
    if path.endswith(".zip") or path.endswith(".rar") or path.endswith(".ppt"):
        return None
    if path.endswith(".xls") or path.endswith(".xlsx") or path.endswith(".pptx"):
        return None
    return url


def extract_links(html_content, base_url):
    links = []
    pattern = re.compile(r'<a[^>]+href=["\'](.*?)["\']', re.S | re.I)
    for match in pattern.finditer(html_content):
        href = match.group(1)
        normalized = normalize_url(href, base_url)
        if normalized:
            links.append(normalized)
    return links


def is_html_url(url):
    parsed = urllib.parse.urlparse(url)
    path = parsed.path.lower()
    if not path or path.endswith("/"):
        return True
    if path.endswith(".html") or path.endswith(".htm"):
        return True
    if "." not in os.path.basename(path):
        return True
    return False


def fetch_url(url):
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            content_type = resp.headers.get("Content-Type", "")
            if "text/html" not in content_type and "text/plain" not in content_type:
                return None, None
            raw = resp.read()
            charset_match = re.search(rb"charset=([\w\-]+)", raw[:2048], re.I)
            if charset_match:
                encoding = charset_match.group(1).decode("ascii", errors="ignore")
            else:
                encoding = "utf-8"
            html = raw.decode(encoding, errors="ignore")
            return html, url
    except Exception:
        return None, None


def get_filename(url):
    parsed = urllib.parse.urlparse(url)
    path = parsed.path.strip("/")
    if not path or path.endswith("/"):
        path = path.rstrip("/") + "/index.html" if path else "index.html"
    if not path.lower().endswith((".html", ".htm")):
        path = path + ".html"
    safe = re.sub(r'[\\/*?:"<>|]', "_", path)
    safe = safe.strip("._")
    if len(safe) > 200:
        name, ext = os.path.splitext(safe)
        name_hash = hashlib.md5(name.encode()).hexdigest()[:8]
        safe = name[:50] + "_" + name_hash + ext
    return safe


def save_html(content, filename):
    filepath = os.path.join(HTML_DIR, filename)
    with open(filepath, "w", encoding="utf-8", errors="ignore") as f:
        f.write(content)
    return filepath


def main():
    os.makedirs(HTML_DIR, exist_ok=True)

    visited = set()
    queue = deque()
    queue.append(SEED_URL)

    print(f"开始爬取: {SEED_URL}")
    print(f"目标域名: {ALLOWED_DOMAIN}")
    print(f"保存目录: {HTML_DIR}")
    print(f"最大页面数: {MAX_PAGES}")
    print("-" * 50)

    saved_count = 0

    while queue and saved_count < MAX_PAGES:
        url = queue.popleft()
        normalized = normalize_url(url, url)
        if not normalized:
            continue
        if normalized in visited:
            continue
        visited.add(normalized)

        if not is_html_url(normalized):
            continue

        print(f"[{saved_count + 1}] 正在爬取: {normalized}")

        html_content, final_url = fetch_url(normalized)
        if html_content is None:
            print(f"  下载失败，跳过")
            continue

        filename = get_filename(final_url or normalized)
        saved_path = save_html(html_content, filename)
        saved_count += 1
        print(f"  已保存: {filename}")

        links = extract_links(html_content, final_url or normalized)
        new_links = 0
        for link in links:
            if link not in visited and link not in queue:
                queue.append(link)
                new_links += 1
        print(f"  发现 {len(links)} 个链接，新增 {new_links} 个待爬取")

        time.sleep(DELAY)

    print("-" * 50)
    print(f"爬取完成！共保存 {saved_count} 个网页到 {HTML_DIR}")


if __name__ == "__main__":
    main()
