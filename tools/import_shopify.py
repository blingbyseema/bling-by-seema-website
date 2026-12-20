"""One-off import of the Shopify backup into this repository's data/ folder.

Usage: python3 tools/import_shopify.py <backup-data-dir> <product-images-dir>

Reads the JSON exported from the live Shopify store, downloads every image
that the pages, blog and collections reference (Shopify's CDN stops serving
them once the store closes), resizes images for the web and writes:
  data/site.json, data/products.json, data/collections.json,
  data/pages/*.html, data/blog/*.html, data/policies/*.html, assets/img/**
"""
import html
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from io import BytesIO

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, PIMG = sys.argv[1], sys.argv[2]
IMG_OUT = os.path.join(ROOT, "assets", "img")
MAX_W = 1600


def load(name):
    with open(os.path.join(SRC, name)) as f:
        return json.load(f)


def save_image(data_or_path, dest_rel, max_w=MAX_W):
    """Resize to max_w and save as JPEG (or PNG when it has transparency)."""
    im = Image.open(data_or_path)
    im.load()
    has_alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
    if has_alpha:
        im = im.convert("RGBA")
        if im.getextrema()[3][0] == 255:  # alpha fully opaque, drop it
            has_alpha = False
    if im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    base = os.path.splitext(dest_rel)[0]
    if has_alpha:
        rel = base + ".png"
        out = os.path.join(IMG_OUT, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        im.save(out, optimize=True)
    else:
        rel = base + ".jpg"
        out = os.path.join(IMG_OUT, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        im.convert("RGB").save(out, quality=84, optimize=True, progressive=True)
    return "assets/img/" + rel


_cache = {}


def fetch_image(url, folder):
    url = html.unescape(url)
    if url.startswith("//"):
        url = "https:" + url
    clean = url.split("?")[0]
    if clean in _cache:
        return _cache[clean]
    name = re.sub(r"[^A-Za-z0-9._-]", "-", clean.rsplit("/", 1)[-1])
    with urllib.request.urlopen(clean, timeout=60) as r:
        data = r.read()
    rel = save_image(BytesIO(data), f"{folder}/{name}")
    _cache[clean] = rel
    return rel


def localise_html(body, folder):
    """Download images in a block of HTML and point it at the local copies."""
    def repl(m):
        return 'src="{{ROOT}}' + fetch_image(m.group(1), folder) + '"'
    body = re.sub(r'src="((?:https?:)?//cdn\.shopify\.com/[^"]+)"', repl, body)
    body = re.sub(r'src="(https://www\.blingbyseema\.in/cdn/[^"]+)"', repl, body)
    # internal links → relative to site root
    body = re.sub(r'href="https?://(?:www\.)?blingbyseema\.in/', 'href="{{ROOT}}', body)
    body = re.sub(r'href="/(?!/)', 'href="{{ROOT}}', body)
    return body


def write(rel, text):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def main():
    # ---- products -------------------------------------------------------
    raw = load("products_1.json")["products"]
    files = sorted(os.listdir(PIMG))
    products = []
    for p in raw:
        v = p["variants"][0]
        imgs = []
        for i, im in enumerate(p["images"]):
            ext = im["src"].split("?")[0].rsplit(".", 1)[-1]
            fn = f"{p['handle']}-{i + 1}.{ext}"
            imgs.append(save_image(os.path.join(PIMG, fn), f"products/{p['handle']}-{i + 1}"))
        products.append({
            "handle": p["handle"],
            "title": p["title"],
            "type": p["product_type"],
            "rental": p["product_type"] == "Rental",
            "price": v["price"],
            "compare_at_price": v["compare_at_price"],
            "available": any(x["available"] for x in p["variants"]),
            "tags": p["tags"],
            "images": imgs,
            "created_at": p["created_at"],
            "description_html": localise_html(p["body_html"] or "", "content"),
        })

    # ---- collections ----------------------------------------------------
    cols = []
    for c in load("collections.json")["collections"]:
        members = [x["handle"] for x in load(f"collection_{c['handle']}.json")["products"]]
        image = fetch_image(c["image"]["src"], "collections") if c.get("image") else None
        cols.append({
            "handle": c["handle"],
            "title": c["title"],
            "description_html": localise_html(c.get("description") or c.get("body_html") or "", "content"),
            "image": image,
            "products": members,
        })

    # ---- pages ----------------------------------------------------------
    for h in ["about-us", "contact", "spotted-in-bling", "rental-policy"]:
        pg = load(f"page_{h}.json")["page"]
        write(f"data/pages/{h}.html",
              f"<!-- title: {pg['title']} -->\n" + localise_html(pg["body_html"], "content"))

    # ---- policies -------------------------------------------------------
    for h in ["privacy-policy", "refund-policy", "terms-of-service", "shipping-policy", "contact-information"]:
        pol = load(f"policy_{h}.json")["policy"]
        write(f"data/policies/{h}.html",
              f"<!-- title: {pol['title']} -->\n" + localise_html(pol["body"], "content"))

    # ---- blog -----------------------------------------------------------
    ns = {"a": "http://www.w3.org/2005/Atom"}
    tree = ET.parse(os.path.join(SRC, "blog_styling-guides.atom"))
    articles = []
    for e in tree.getroot().findall("a:entry", ns):
        link = e.find("a:link", ns).get("href")
        handle = link.rstrip("/").rsplit("/", 1)[-1]
        content = e.find("a:content", ns).text or ""
        summary_el = e.find("a:summary", ns)
        published = e.find("a:published", ns).text
        author = e.find("a:author/a:name", ns)
        first_img = re.search(r'src="([^"]+)"', content)
        articles.append({
            "handle": handle,
            "title": e.find("a:title", ns).text,
            "published": published,
            "author": author.text if author is not None else "Bling By Seema",
            "summary": re.sub(r"<[^>]+>", "", html.unescape(summary_el.text or ""))[:220] if summary_el is not None else "",
        })
        body = localise_html(content, "blog")
        articles[-1]["image"] = re.search(r'src="\{\{ROOT\}\}([^"]+)"', body).group(1) if first_img else None
        write(f"data/blog/{handle}.html", body)

    # ---- theme images ---------------------------------------------------
    logo = fetch_image("https://cdn.shopify.com/s/files/1/0684/7352/0231/files/34e9259d-b676-4196-a7bb-fe9f587f0a06.jpg", "brand")

    site = {
        "name": "Bling By Seema",
        "domain": "www.blingbyseema.in",
        "title": "Hand-Picked Kundan & Fine Jewellery",
        "description": load("collections.json") and "Welcome to Bling By Seema, home to kundan necklace sets, jhumka earrings, pendant sets, malas and maang tikka. Every piece is hand-picked by Seema for its finish, detailing and value. Whether it's a family puja, a festive evening or a wedding, find jewellery to wear, gift or rent.",
        "whatsapp": "918777684199",
        "email": "blingbyseema@gmail.com",
        "phone_display": "+91 87776 84199",
        "instagram": "https://www.instagram.com/blingbyseema",
        "facebook": "https://www.facebook.com/blingbyseema",
        "announcement": "Check out our new arrivals !",
        "logo": logo,
        "hero_image": logo,
        "footer_tagline": "embrace subtlety",
        "blog": {"handle": "styling-guides", "title": "Styling Guides", "articles": articles},
    }
    write("data/site.json", json.dumps(site, indent=2, ensure_ascii=False) + "\n")
    write("data/products.json", json.dumps(products, indent=2, ensure_ascii=False) + "\n")
    write("data/collections.json", json.dumps(cols, indent=2, ensure_ascii=False) + "\n")
    print(len(products), "products,", len(cols), "collections,", len(articles), "articles,", len(_cache), "downloaded images")


if __name__ == "__main__":
    main()
