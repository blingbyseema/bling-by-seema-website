"""Build the Bling By Seema website into _site/ (GitHub Actions publishes it).

Usage: python3 tools/build.py        (needs: pip install markdown pillow)

Everything the site shows comes from data/ (see GUIDE.md):
  site.json            shop name, WhatsApp number, socials, announcement, menu
  products/<link>.md   one file per product; the file name is its web address
  collections/<link>.md  one file per collection
  pages/, blog/, policies/   one file per page, blog post or policy
Photos live in assets/img/. URLs match the old Shopify store
(/products/<handle>, /collections/<handle>, ...) so old links keep working.
"""
import html
import json
import os
import re
import shutil
import sys
from datetime import date, datetime
from urllib.parse import quote

import markdown
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "_site")
esc = html.escape
ERRORS = []
MAX_IMAGE_WIDTH = 1600


def load(rel):
    with open(os.path.join(ROOT, rel)) as f:
        return json.load(f)


def read_md(path):
    """Read a file with a '---' header of 'name: value' lines and a body."""
    with open(path, encoding="utf-8-sig") as f:
        text = f.read().replace("\r\n", "\n")
    meta, body = {}, text
    if text.lstrip().startswith("---"):
        parts = text.lstrip().split("---", 2)
        if len(parts) < 3:
            ERRORS.append(f"{rel(path)}: the header needs a closing --- line")
            return meta, ""
        for line in parts[1].strip().splitlines():
            if not line.strip() or line.strip().startswith("#"):
                continue
            if ":" not in line:
                ERRORS.append(f"{rel(path)}: this header line needs a colon: {line.strip()!r}")
                continue
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip()
        body = parts[2]
    return meta, markdown.markdown(body.strip(), extensions=["extra", "sane_lists"])


def rel(path):
    return os.path.relpath(path, ROOT)


def as_list(v):
    return [x.strip() for x in (v or "").split(",") if x.strip()]


def yes(v, default=False):
    if v is None or v == "":
        return default
    return v.strip().lower() in ("yes", "y", "true", "1")


def files(folder):
    d = os.path.join(ROOT, "data", folder)
    return sorted(os.path.join(d, f) for f in os.listdir(d) if f.endswith(".md")) if os.path.isdir(d) else []


def handle_of(path):
    return os.path.splitext(os.path.basename(path))[0]


def check_handle(path):
    h = handle_of(path)
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", h):
        ERRORS.append(f"{rel(path)}: file names may only use small letters, numbers and dashes (e.g. ruby-jhumka-earrings.md)")
    return h


def image_path(folder, name, source):
    if not name:
        return None
    path = f"assets/img/{folder}/{name}" if "/" not in name else f"assets/img/{name}"
    if not os.path.exists(os.path.join(ROOT, path)):
        ERRORS.append(f"{source}: photo not found: {path} (check the spelling, including capital letters and .jpg/.png)")
    return path


def load_products():
    out = []
    for path in files("products"):
        m, body = read_md(path)
        h = check_handle(path)
        if not m.get("title"):
            ERRORS.append(f"{rel(path)}: missing 'title:'")
        rental = yes(m.get("rental"))
        raw_price = m.get("price") or "0"
        price = re.sub(r"(?i)^\s*(rs\.?|inr|₹)\s*", "", raw_price).replace(",", "").strip()
        try:
            float(price)
        except ValueError:
            ERRORS.append(f"{rel(path)}: price should be a number, like 2499 (it says {raw_price!r})")
            price = None
        if price is None:
            price = "0"
        elif not rental and float(price) == 0:
            ERRORS.append(f"{rel(path)}: price is missing (write 'rental: yes' for rent-only pieces)")
        added = m.get("added") or date.today().isoformat()
        out.append({
            "handle": h, "title": m.get("title", h), "type": m.get("type", ""), "rental": rental,
            "price": price, "compare_at_price": m.get("compare_at_price") or None,
            "available": yes(m.get("available"), True), "tags": as_list(m.get("tags")),
            "images": [p for p in (image_path("products", i, rel(path)) for i in as_list(m.get("images"))) if p],
            "created_at": added, "collections": as_list(m.get("collections")), "description_html": body,
            "hidden": yes(m.get("hidden")),
        })
    return [p for p in out if not p["hidden"]]


def load_collections(products):
    cols = []
    for path in files("collections"):
        m, body = read_md(path)
        h = check_handle(path)
        order = as_list(m.get("order"))
        members = [p for p in products if h in p["collections"]]
        pos = {x: i for i, x in enumerate(order)}
        # products listed in 'order' keep that order; new ones go first, newest first
        new = sorted([p for p in members if p["handle"] not in pos], key=lambda p: p["created_at"], reverse=True)
        old = sorted([p for p in members if p["handle"] in pos], key=lambda p: pos[p["handle"]])
        cols.append({"handle": h, "title": m.get("title", h), "description_html": body,
                     "image": image_path("collections", m.get("image"), rel(path)),
                     "products": [p["handle"] for p in new + old]})
    known = {c["handle"] for c in cols} | {"all"}
    for p in products:
        for c in p["collections"]:
            if c not in known:
                ERRORS.append(f"data/products/{p['handle']}.md: no collection called '{c}' (see the list in data/collections)")
    return cols


def load_posts(folder):
    posts = []
    for path in files(folder):
        m, body = read_md(path)
        posts.append({"handle": check_handle(path), "title": m.get("title", handle_of(path)), "body": body,
                      "date": m.get("date", ""), "author": m.get("author", "Bling By Seema"),
                      "summary": m.get("summary", ""), "image": image_path("", m.get("image"), rel(path)) if m.get("image") else None})
    return posts


SITE = load("data/site.json")
PRODUCTS = load_products()
COLLECTIONS = load_collections(PRODUCTS)
PAGES = load_posts("pages")
POLICY_PAGES = load_posts("policies")
ARTICLES = sorted(load_posts("blog"), key=lambda a: a["date"], reverse=True)
BY_HANDLE = {p["handle"]: p for p in PRODUCTS}
COL = {c["handle"]: c for c in COLLECTIONS}
BASE_URL = "https://" + SITE["domain"]


def _menu(items):
    out = []
    for it in items:
        link = it["link"].lstrip("/")
        out.append((it["label"], link, _menu(it["submenu"])) if it.get("submenu") else (it["label"], link))
    return out


MENU = _menu(SITE["menu"])
SHAADI_FUNCTIONS = SITE["shaadi_edit_sections"]
POLICY_ORDER = ["privacy-policy", "refund-policy", "terms-of-service", "shipping-policy", "contact-information"]
POLICIES = [(p["title"], p["handle"]) for p in sorted(POLICY_PAGES, key=lambda p: POLICY_ORDER.index(p["handle"]) if p["handle"] in POLICY_ORDER else 99)]

# ---------------------------------------------------------------- helpers


def money(amount):
    return "Rs. {:,.2f}".format(float(amount))


def wa_link(text):
    return f"https://wa.me/{SITE['whatsapp']}?text={quote(text)}"


def price_html(p):
    if p["rental"] or float(p["price"]) == 0:
        return '<span class="price">Price on enquiry</span>'
    out = f'<span class="price">{money(p["price"])}</span>'
    if p.get("compare_at_price") and float(p["compare_at_price"]) > float(p["price"]):
        out = f'<s class="price price--compare">{money(p["compare_at_price"])}</s> ' + out
    return out


def col_image(c):
    if c.get("image"):
        return c["image"]
    for h in c["products"]:
        if h in BY_HANDLE and BY_HANDLE[h]["images"]:
            return BY_HANDLE[h]["images"][0]
    return SITE["logo"]


def product_card(p, r):
    imgs = p["images"] or [SITE["logo"]]
    second = f'<img class="card__img card__img--hover" src="{r}{imgs[1]}" alt="" loading="lazy">' if len(imgs) > 1 else ""
    badge = '<span class="badge">Sold out</span>' if not p["available"] else ""
    return f"""<a class="card" href="{r}products/{p['handle']}/" data-title="{esc(p['title'].lower())}" data-price="{p['price']}" data-date="{p['created_at']}" data-available="{1 if p['available'] else 0}">
  <div class="card__media">{badge}<img class="card__img" src="{r}{imgs[0]}" alt="{esc(p['title'])}" loading="lazy">{second}</div>
  <div class="card__title">{esc(p['title'])}</div>
  <div class="card__price">{price_html(p)}</div>
</a>"""


def grid(products, r, cls="grid"):
    return f'<div class="{cls}">' + "\n".join(product_card(p, r) for p in products) + "</div>"


def members(handle):
    return [BY_HANDLE[h] for h in COL[handle]["products"] if h in BY_HANDLE]


ICON_SEARCH = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
ICON_WA = '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M17.5 14.4c-.3-.1-1.8-.9-2-1s-.5-.1-.7.1-.8 1-.9 1.2-.3.2-.6.1a8 8 0 0 1-2.4-1.5 9 9 0 0 1-1.6-2c-.2-.3 0-.5.1-.6l.5-.5.3-.5v-.5l-.9-2.2c-.2-.6-.5-.5-.7-.5h-.6a1.1 1.1 0 0 0-.8.4 3.4 3.4 0 0 0-1 2.5 5.9 5.9 0 0 0 1.2 3.1 13.5 13.5 0 0 0 5.2 4.6c1.9.8 2.7.9 3.6.7a3.1 3.1 0 0 0 2-1.4 2.5 2.5 0 0 0 .2-1.4c-.1-.1-.3-.2-.6-.4ZM12 21.8a9.8 9.8 0 0 1-5-1.4l-.4-.2-3.7 1 1-3.6-.2-.4A9.8 9.8 0 1 1 12 21.8Zm8.4-18.2A11.8 11.8 0 0 0 1.8 17.8L.1 24l6.3-1.7a11.8 11.8 0 0 0 5.6 1.4A11.9 11.9 0 0 0 20.4 3.6Z"/></svg>'
ICON_MENU = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18"/></svg>'


def nav_html(r, current):
    items = []
    for entry in MENU:
        label, href = entry[0], entry[1]
        active = ' aria-current="page"' if href == current else ""
        if len(entry) == 3:
            sub = "".join(f'<li><a href="{r}{h}">{esc(l)}</a></li>' for l, h in entry[2])
            items.append(f'<li class="has-sub"><a href="{r}{href}"{active}>{label}</a><ul class="sub">{sub}</ul></li>')
        else:
            items.append(f'<li><a href="{r}{href}"{active}>{label}</a></li>')
    return "".join(items)


def page(rel_dir, title, body, current=None, description=None, image=None, body_class="", root=None):
    """Write docs/<rel_dir>/index.html. rel_dir '' is the home page."""
    depth = 0 if rel_dir == "" else rel_dir.strip("/").count("/") + 1
    r = root if root is not None else "../" * depth
    body = body.replace("{{ROOT}}", r)
    body = re.sub(r'(href|src)="/(?!/)', lambda m: f'{m.group(1)}="{r}', body)
    full_title = f"{title} – {SITE['name']}" if title != SITE["name"] else f"{SITE['title']} – {SITE['name']}"
    desc = esc(description or SITE["description"])
    canonical = f"{BASE_URL}/{rel_dir}"
    og_image = f"{BASE_URL}/{image or SITE['logo']}"
    foot_menu = "".join(f'<li><a href="{r}{e[1]}">{e[0]}</a></li>' for e in MENU)
    policies = "".join(f'<a href="{r}policies/{h}/">{l}</a>' for l, h in POLICIES)
    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canonical}">
<meta property="og:site_name" content="{SITE['name']}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{og_image}">
<meta property="og:url" content="{canonical}">
<link rel="icon" href="{r}{SITE['logo']}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cormorant:wght@500;600&family=Montserrat:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{r}assets/site.css">
</head>
<body class="{body_class}">
<a class="skip" href="#main">Skip to content</a>
<header class="header">
  <div class="header__inner">
    <details class="mnav"><summary aria-label="Menu">{ICON_MENU}</summary><nav><ul>{nav_html(r, current)}</ul></nav></details>
    <nav class="nav" aria-label="Main"><ul>{nav_html(r, current)}</ul></nav>
    <a class="logo" href="{r}"><img src="{r}{SITE['logo']}" alt="{SITE['name']}" width="45" height="45"></a>
    <div class="header__icons">
      <a href="{r}search/" aria-label="Search">{ICON_SEARCH}</a>
      <a href="https://wa.me/{SITE['whatsapp']}" aria-label="WhatsApp us" target="_blank" rel="noopener">{ICON_WA}</a>
    </div>
  </div>
</header>
<div class="announce">{esc(SITE['announcement'])}</div>
<main id="main">
{body}
</main>
<footer class="footer">
  <div class="footer__inner">
    <div class="footer__cols">
      <div><h2 class="footer__h">Main menu</h2><ul class="footer__list">{foot_menu}</ul></div>
      <div><h3 class="footer__h2">Connect</h3><ul class="footer__list">
        <li><a href="{SITE['facebook']}" target="_blank" rel="noopener">Facebook</a></li>
        <li><a href="{SITE['instagram']}" target="_blank" rel="noopener">Instagram</a></li>
        <li><a href="https://wa.me/{SITE['whatsapp']}" target="_blank" rel="noopener">WhatsApp</a></li>
      </ul></div>
    </div>
    <div class="footer__side">
      <p class="footer__tag">{esc(SITE['footer_tagline'])}</p>
      <p class="footer__contact"><a href="mailto:{SITE['email']}">{SITE['email']}</a><br><a href="tel:+{SITE['whatsapp']}">{SITE['phone_display']}</a></p>
    </div>
  </div>
  <div class="footer__bottom"><span>© {datetime.now().year} {SITE['name']}</span><span class="footer__policies">{policies}</span></div>
</footer>
<script src="{r}assets/site.js" defer></script>
</body>
</html>
"""
    out = os.path.join(OUT, rel_dir, "index.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        f.write(doc)
    return rel_dir


# ---------------------------------------------------------------- pages

def build_home():
    r = ""
    cards = "".join(
        f'<a class="colcard" href="{r}collections/{h}/"><div class="colcard__media"><img src="{r}{col_image(COL[h])}" alt="{esc(COL[h]["title"])}" loading="lazy"></div><span class="colcard__title">{esc(COL[h]["title"])}</span></a>'
        for h in SITE["home_collections"] if h in COL)
    best = members("best-sellers")[:8]
    spotted = next((p["body"] for p in PAGES if p["handle"] == "spotted-in-bling"), "")
    imgs = re.findall(r'<img[^>]+>', spotted)[:3]
    spotted_imgs = "".join(f'<figure class="spotted__item">{i}</figure>' for i in imgs)
    rent_msg = wa_link("Hi Bling By Seema, I would like to enquire about renting jewellery for an upcoming function")
    body = f"""
<section class="hero"><img src="{{{{ROOT}}}}{SITE['hero_image']}" alt="Bling By Seema – Jadau, Kundan, Fine Jewellery"></section>
<section class="intro wrap">
  <h1>Hand-Picked Kundan &amp; Jadau Jewellery</h1>
  <p>Every piece at Bling By Seema is chosen by Seema herself: necklace sets, jhumkas and chandbalis, malas, maang tikkas and groom jewellery for every wedding function, from haldi to the reception. Buy to keep, or rent for the big day. Rentals are booked on WhatsApp, with a refundable deposit and a 3-day rental period.</p>
  <div class="btns"><a class="btn" href="collections/the-shaadi-edit/">Shop the Shaadi Edit</a><a class="btn btn--outline" href="{rent_msg}" target="_blank" rel="noopener">Enquire about renting</a></div>
</section>
<section class="wrap section">
  <h3 class="section__h">Shop by collection</h3>
  <div class="colgrid">{cards}</div>
</section>
<section class="wrap section">
  <div class="section__head"><h3 class="section__h">{esc(COL['best-sellers']['title'])}</h3><a class="link" href="collections/best-sellers/">View all</a></div>
  {grid(best, r, "grid grid--carousel")}
</section>
<section class="spotted">
  <div class="spotted__inner">
    <h2 class="spotted__h">Spotted in Bling</h2>
    <p class="spotted__sub">Our customers, shining in their Bling By Seema jewellery.</p>
    <div class="spotted__grid">{spotted_imgs}</div>
    <p class="center"><a class="btn" href="pages/spotted-in-bling/">See more</a></p>
  </div>
</section>"""
    page("", SITE["name"], body, current="", body_class="home")


def build_collection(c):
    r = "../../"
    prods = members(c["handle"])
    controls = f"""<div class="toolbar">
  <label class="toggle"><input type="checkbox" data-instock> In stock only</label>
  <span class="toolbar__count"><span data-count>{len(prods)}</span> items</span>
  <label class="sort">Sort <select data-sort>
    <option value="">Featured</option><option value="az">Alphabetically, A-Z</option><option value="za">Alphabetically, Z-A</option>
    <option value="plh">Price, low to high</option><option value="phl">Price, high to low</option>
    <option value="new">Date, new to old</option><option value="old">Date, old to new</option>
  </select></label>
</div>"""
    body = f"""<section class="wrap colhead"><h1>{esc(c['title'])}</h1><div class="rte colhead__desc">{c['description_html']}</div></section>
<section class="wrap" data-collection>{controls}{grid(prods, r)}</section>"""
    image = col_image(c)
    page(f"collections/{c['handle']}", c["title"], body, current=f"collections/{c['handle']}/", image=image)


def build_all_collection():
    r = "../../"
    prods = sorted(PRODUCTS, key=lambda p: p["created_at"], reverse=True)
    c = {"handle": "all", "title": "Products", "description_html": "", "products": [p["handle"] for p in prods]}
    COL["all"] = c
    build_collection(c)


def build_shaadi():
    c = COL["the-shaadi-edit"]
    r = "../../"
    groups = []
    for h in SHAADI_FUNCTIONS:
        if h not in COL:
            continue
        groups.append(f"""<section class="wrap section shaadi__group">
  <div class="section__head"><h2 class="shaadi__h">{esc(COL[h]['title'])}</h2><a class="btn btn--sm" href="{r}collections/{h}/">See more</a></div>
  {grid(members(h)[:4], r)}
</section>""")
    intro = f'<h1 class="shaadi__h">{esc(c["title"])}</h1>' + c["description_html"]
    body = f'<section class="wrap shaadi__intro rte">{intro}</section><hr class="shaadi__rule">' + "".join(groups)
    page("collections/the-shaadi-edit", c["title"], body, current="collections/the-shaadi-edit/", body_class="shaadi")


def related(p):
    seen, out = {p["handle"]}, []
    for c in COLLECTIONS:
        if p["handle"] in c["products"] and c["handle"] not in ("best-sellers",):
            for h in c["products"]:
                if h not in seen and h in BY_HANDLE:
                    seen.add(h)
                    out.append(BY_HANDLE[h])
    return out[:4]


def build_product(p):
    r = "../../"
    url = f"{BASE_URL}/products/{p['handle']}"
    imgs = p["images"] or [SITE["logo"]]
    main = "".join(f'<img src="{r}{im}" alt="{esc(p["title"])}" {"" if i == 0 else "loading=lazy"} data-slide="{i}">' for i, im in enumerate(imgs))
    thumbs = "" if len(imgs) < 2 else '<div class="gallery__thumbs">' + "".join(
        f'<button type="button" data-thumb="{i}" aria-label="Show image {i + 1}"><img src="{r}{im}" alt="" loading="lazy"></button>' for i, im in enumerate(imgs)) + "</div>"
    if p["rental"]:
        note = '<p class="pnote">Available to rent only. Message us for availability and the rental fee.</p>'
        btn = f'<a class="btn btn--wa btn--block" href="{wa_link(f"Hi Bling By Seema, I would like to enquire about renting: {p["title"]}. {url}")}" target="_blank" rel="noopener">{ICON_WA} Enquire to rent on WhatsApp</a>'
        btn += f'<a class="link pnote" href="{r}pages/rental-policy/">How renting works</a>'
    elif not p["available"]:
        note = '<p class="pnote"><strong>Sold out.</strong> Message us and we will tell you when it is back.</p>'
        btn = f'<a class="btn btn--wa btn--block" href="{wa_link(f"Hi Bling By Seema, is this piece available again? {p["title"]}. {url}")}" target="_blank" rel="noopener">{ICON_WA} Ask about availability</a>'
    else:
        note = ""
        btn = f'<a class="btn btn--wa btn--block" href="{wa_link(f"Hi Bling By Seema, I would like to order: {p["title"]} ({money(p["price"])}). {url}")}" target="_blank" rel="noopener">{ICON_WA} Order on WhatsApp</a>'
    rel = related(p)
    rel_html = f'<section class="wrap section"><h3 class="section__h section__h--plain">You may also like</h3>{grid(rel, r)}</section>' if rel else ""
    plain = re.sub(r"<[^>]+>", " ", p["description_html"])
    plain = re.sub(r"\s+", " ", html.unescape(plain)).strip()[:160]
    body = f"""<section class="wrap product">
  <div class="gallery"><div class="gallery__main" data-gallery>{main}</div>{thumbs}</div>
  <div class="pinfo">
    <h1 class="pinfo__title">{esc(p['title'])}</h1>
    <div class="pinfo__price">{price_html(p)}</div>
    <hr>
    {note}
    {btn}
    <div class="rte pinfo__desc">{p['description_html']}</div>
  </div>
</section>
{rel_html}
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@type": "Product", "name": p["title"], "image": [f"{BASE_URL}/{i}" for i in imgs], "description": plain, "brand": SITE["name"], "offers": {"@type": "Offer", "priceCurrency": "INR", "price": p["price"], "availability": "https://schema.org/" + ("InStock" if p["available"] else "OutOfStock"), "url": url}})}</script>"""
    page(f"products/{p['handle']}", p["title"], body, description=plain or None, image=imgs[0])


def build_simple(rel_dir, title, html_body, current=None, extra=""):
    body = f'<section class="wrap narrow"><h1 class="page__h">{esc(title)}</h1><div class="rte">{html_body}</div>{extra}</section>'
    page(rel_dir, title, body, current=current)


def build_pages():
    for pg in PAGES:
        extra = ""
        if pg["handle"] == "contact":
            extra = f'<div class="btns btns--left"><a class="btn btn--wa" href="https://wa.me/{SITE["whatsapp"]}" target="_blank" rel="noopener">{ICON_WA} Message us on WhatsApp</a><a class="btn btn--outline" href="mailto:{SITE["email"]}">Email us</a></div>'
        build_simple(f"pages/{pg['handle']}", pg["title"], pg["body"], current=f"pages/{pg['handle']}/", extra=extra)
    for pol in POLICY_PAGES:
        build_simple(f"policies/{pol['handle']}", pol["title"], pol["body"])


def nice_date(d):
    try:
        return datetime.fromisoformat(d).strftime("%B %-d, %Y")
    except ValueError:
        return d


def build_blog():
    b = SITE["blog"]
    r = "../../"
    items = []
    for a in ARTICLES:
        date_s = nice_date(a["date"])
        img = f'<img src="{r}{a["image"]}" alt="" loading="lazy">' if a.get("image") else ""
        items.append(f'<a class="post" href="{r}blogs/{b["handle"]}/{a["handle"]}/"><div class="post__media">{img}</div><div class="post__meta">{date_s}</div><h2 class="post__title">{esc(a["title"])}</h2><p>{esc(a["summary"])}</p></a>')
        art = f'<article class="wrap narrow"><p class="post__meta">{date_s} · {esc(a["author"])}</p><h1 class="page__h">{esc(a["title"])}</h1><div class="rte">{a["body"]}</div><p><a class="link" href="../">← Back to {esc(b["title"])}</a></p></article>'
        page(f"blogs/{b['handle']}/{a['handle']}", a["title"], art, current=f"blogs/{b['handle']}/", description=a["summary"] or None, image=a.get("image"))
    body = f'<section class="wrap"><h1 class="page__h">{esc(b["title"])}</h1><div class="posts">{"".join(items)}</div></section>'
    page(f"blogs/{b['handle']}", b["title"], body, current=f"blogs/{b['handle']}/")


def build_search():
    index = [{"h": p["handle"], "t": p["title"], "p": price_html(p), "i": p["images"][0] if p["images"] else SITE["logo"],
              "k": " ".join([p["title"], p["type"]] + p["tags"]).lower()} for p in PRODUCTS]
    with open(os.path.join(OUT, "assets", "search.json"), "w") as f:
        json.dump(index, f, ensure_ascii=False)
    body = """<section class="wrap"><h1 class="page__h">Search</h1>
<form class="search" role="search" onsubmit="return false"><input type="search" placeholder="Search for jhumkas, kundan, mala…" data-search autofocus aria-label="Search"></form>
<div class="grid" data-results></div><p class="center" data-noresults hidden>No products found.</p></section>"""
    page("search", "Search", body)


def build_404():
    page("404-tmp", "Page not found", '<section class="wrap narrow center"><h1 class="page__h">Page not found</h1><p>The page you were looking for does not exist.</p><p><a class="btn" href="/collections/all/">Continue shopping</a></p></section>', root="/")
    shutil.move(os.path.join(OUT, "404-tmp", "index.html"), os.path.join(OUT, "404.html"))
    os.rmdir(os.path.join(OUT, "404-tmp"))


def build_seo(urls):
    with open(os.path.join(OUT, "sitemap.xml"), "w") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for u in urls:
            f.write(f"  <url><loc>{BASE_URL}/{u}</loc></url>\n")
        f.write("</urlset>\n")
    with open(os.path.join(OUT, "robots.txt"), "w") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n")


def copy_images():
    """Copy photos into the site, shrinking big phone photos so pages load fast."""
    src_root = os.path.join(ROOT, "assets", "img")
    for dp, _, fs in os.walk(src_root):
        for f in fs:
            src = os.path.join(dp, f)
            dst = os.path.join(OUT, "assets", "img", os.path.relpath(src, src_root))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            ext = f.lower().rsplit(".", 1)[-1]
            if ext not in ("jpg", "jpeg", "png", "webp"):
                if ext in ("heic", "heif"):
                    ERRORS.append(f"{rel(src)}: iPhone HEIC photos can't be shown on websites. Please upload it as JPG")
                shutil.copy(src, dst)
                continue
            try:
                im = Image.open(src)
                im = ImageOps.exif_transpose(im)
                if im.width <= MAX_IMAGE_WIDTH and os.path.getsize(src) < 600_000:
                    shutil.copy(src, dst)
                    continue
                if im.width > MAX_IMAGE_WIDTH:
                    im = im.resize((MAX_IMAGE_WIDTH, round(im.height * MAX_IMAGE_WIDTH / im.width)), Image.LANCZOS)
                if ext == "png" and im.mode in ("RGBA", "LA", "P"):
                    im.save(dst, optimize=True)
                else:
                    im.convert("RGB").save(dst, format="PNG" if ext == "png" else ("WEBP" if ext == "webp" else "JPEG"), quality=84, optimize=True)
            except Exception as e:  # unreadable image
                ERRORS.append(f"{rel(src)}: could not read this photo ({e})")


def main():
    if ERRORS:
        fail()
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "assets"))
    copy_images()
    for f in ["site.css", "site.js"]:
        shutil.copy(os.path.join(ROOT, "src", f), os.path.join(OUT, "assets", f))
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    if SITE.get("custom_domain"):
        with open(os.path.join(OUT, "CNAME"), "w") as f:
            f.write(SITE["domain"] + "\n")

    build_home()
    for c in COLLECTIONS:
        if c["handle"] != "the-shaadi-edit":
            build_collection(c)
    build_all_collection()
    if "the-shaadi-edit" in COL:
        build_shaadi()
    for p in PRODUCTS:
        build_product(p)
    build_pages()
    build_blog()
    build_search()
    build_404()
    urls = [""] + [f"collections/{c['handle']}/" for c in COLLECTIONS] + \
        [f"products/{p['handle']}/" for p in PRODUCTS] + [f"pages/{p['handle']}/" for p in PAGES] + \
        [f"blogs/{SITE['blog']['handle']}/"] + [f"blogs/{SITE['blog']['handle']}/{a['handle']}/" for a in ARTICLES]
    build_seo(urls)
    if ERRORS:
        fail()
    print(f"Built {len(urls)} pages ({len(PRODUCTS)} products) into _site/")


def fail():
    print("The website was NOT updated, because of these problems:\n", file=sys.stderr)
    for e in ERRORS:
        print(" - " + e, file=sys.stderr)
    print("\nFix them in the files named above, then save again. The live site keeps showing the last good version.", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
