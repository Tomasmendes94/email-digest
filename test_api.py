import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import requests
from bs4 import BeautifulSoup
import re
import json

url = "https://www.hermes.com/pt/en/category/leather-goods/bags-and-clutches/"
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}
resp = requests.get(url, headers=headers, timeout=15)
resp.encoding = "utf-8"
soup = BeautifulSoup(resp.text, "html.parser")

# Look for "load more" button or pagination elements
load_more = soup.find_all(class_=lambda c: c and "load" in " ".join(c).lower() and "more" in " ".join(c).lower())
print(f"Load-more elements: {len(load_more)}")
for el in load_more:
    print(f"  Tag: {el.name}, Classes: {el.get('class')}")
    for attr, val in el.attrs.items():
        if attr.startswith("data-") or attr in ("href", "onclick"):
            print(f"    {attr}: {val}")
    print(f"    Text: {el.get_text(strip=True)[:100]}")

# Look for pagination elements
pagination = soup.find_all(class_=lambda c: c and "paginat" in " ".join(c).lower())
print(f"\nPagination elements: {len(pagination)}")
for el in pagination[:3]:
    print(f"  Tag: {el.name}, Classes: {el.get('class')}")

# Search scripts for API endpoints or pagination config
scripts = soup.find_all("script")
for s in scripts:
    if not s.string:
        continue
    text = s.string
    # Look for API URLs, pagination, or "load more" related config
    for pattern in [r'api[./]', r'page[_-]?size', r'offset', r'loadmore', r'load.more', r'/category/', r'pagination', r'totalCount', r'nbHits', r'total_count']:
        matches = re.findall(f'.*{pattern}.*', text, re.IGNORECASE)
        for m in matches[:2]:
            print(f"\n  Script match [{pattern}]: {m.strip()[:200]}")

# Look for any inline JSON state (Angular/React apps often embed initial state)
for s in scripts:
    if not s.string:
        continue
    if len(s.string) > 5000 and ("product" in s.string.lower()):
        print(f"\n=== Large script with 'product' ({len(s.string)} chars) ===")
        # Try to find JSON objects
        for m in re.finditer(r'(\{[^{}]{100,}\})', s.string):
            chunk = m.group(1)
            if "product" in chunk.lower():
                print(f"  JSON chunk: {chunk[:300]}...")
                break

# Try common API patterns
print("\n\n=== Testing API patterns ===")
for api_url in [
    "https://www.hermes.com/pt/en/category/leather-goods/bags-and-clutches/?pageindex=0&pagesize=100",
    "https://www.hermes.com/pt/en/category/leather-goods/bags-and-clutches/?page=1&size=100",
    "https://bck.hermes.com/products?locale=pt-en&category=leather-goods/bags-and-clutches",
]:
    try:
        r = requests.get(api_url, headers=headers, timeout=10)
        ct = r.headers.get("content-type", "")
        print(f"  {api_url[:80]}... -> {r.status_code} ({ct[:50]}), length={len(r.text)}")
        if "json" in ct:
            data = r.json()
            print(f"    Keys: {list(data.keys()) if isinstance(data, dict) else 'array'}")
    except Exception as e:
        print(f"  {api_url[:80]}... -> ERROR: {e}")
