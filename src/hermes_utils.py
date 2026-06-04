import json
import re
import requests
from bs4 import BeautifulSoup
from google.cloud import storage


def fetch_products(url):
    """Scrapes the Hermès product listing page and returns a list of product dicts."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }
    resp = requests.get(url, headers=headers, timeout=15)
    resp.raise_for_status()
    resp.encoding = "utf-8"

    soup = BeautifulSoup(resp.text, "html.parser")
    items = soup.select("div.product-item")

    products = []
    for item in items:
        link_el = item.find("a", class_="product-item-name", href=True)
        if not link_el:
            continue

        href = link_el["href"]
        sku_match = re.search(r'-([A-Z0-9]+)/$', href)
        sku = sku_match.group(1) if sku_match else href

        title_attr = link_el.get("title", "")
        name_el = item.find("span", class_="product-title")
        name = name_el.get_text(strip=True) if name_el else title_attr.split(",")[0].strip()

        price_el = item.find("span", class_="price")
        price = ""
        if price_el:
            price = price_el.get_text(strip=True)
            price = re.sub(r'^[,\s]*Price\s*', '', price).strip()

        color = ""
        if "," in title_attr:
            color = title_attr.split(",", 1)[1].strip()

        products.append({
            "sku": sku,
            "name": name,
            "price": price,
            "color": color,
            "link": f"https://www.hermes.com{href}",
        })

    return products


def load_snapshot(bucket_name, blob_name):
    """Downloads previous product snapshot from GCS. Returns empty list if none exists."""
    try:
        client = storage.Client()
        bucket = client.bucket(bucket_name)
        blob = bucket.blob(blob_name)
        data = blob.download_as_text()
        return json.loads(data)
    except Exception:
        return []


def save_snapshot(bucket_name, blob_name, products):
    """Uploads current product list to GCS as JSON."""
    client = storage.Client()
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(blob_name)
    blob.upload_from_string(json.dumps(products, ensure_ascii=False, indent=2), content_type="application/json")


def diff_products(current, previous):
    """Returns (added, removed) product lists, compared by SKU."""
    current_skus = {p["sku"] for p in current}
    previous_skus = {p["sku"] for p in previous}
    added = [p for p in current if p["sku"] not in previous_skus]
    removed = [p for p in previous if p["sku"] not in current_skus]
    return added, removed


def build_email_html(added, removed):
    """Builds a simple HTML email listing added and removed products."""
    def product_row(p):
        return (
            f'<tr>'
            f'<td style="padding:8px 12px;border-bottom:1px solid #eee">'
            f'<a href="{p["link"]}" style="color:#333;text-decoration:none;font-weight:600">{p["name"]}</a>'
            f'</td>'
            f'<td style="padding:8px 12px;border-bottom:1px solid #eee;color:#666">{p["color"]}</td>'
            f'<td style="padding:8px 12px;border-bottom:1px solid #eee;text-align:right">{p["price"]}</td>'
            f'</tr>'
        )

    html = '<div style="font-family:Helvetica,Arial,sans-serif;max-width:600px;margin:0 auto;color:#333">'
    html += f'<p style="font-size:15px"><strong>{len(added)} new</strong> product(s) added'
    if removed:
        html += f', <strong>{len(removed)}</strong> removed'
    html += '.</p>'

    if added:
        html += '<h3 style="margin:24px 0 8px;font-size:14px;text-transform:uppercase;color:#555;letter-spacing:1px">New Products</h3>'
        html += '<table style="width:100%;border-collapse:collapse;font-size:14px">'
        for p in added:
            html += product_row(p)
        html += '</table>'

    if removed:
        html += '<h3 style="margin:24px 0 8px;font-size:14px;text-transform:uppercase;color:#999;letter-spacing:1px">Removed</h3>'
        html += '<table style="width:100%;border-collapse:collapse;font-size:14px;color:#999">'
        for p in removed:
            html += product_row(p)
        html += '</table>'

    html += '</div>'
    return html
