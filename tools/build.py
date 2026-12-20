"""Build the Bling By Seema website into docs/ (served by GitHub Pages).

Usage: python3 tools/build.py

Everything the site shows comes from data/:
  site.json         shop name, WhatsApp number, socials, announcement, blog list
  products.json     every product (title, price, images, description, rental, available)
  collections.json  every collection and the products in it, in display order
  pages/, blog/, policies/   the HTML body of each page
URLs match the old Shopify store (/products/<handle>, /collections/<handle>, ...)
so existing links and Google results keep working.
"""
import html
import json
import os
import shutil
from datetime import datetime
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs")
esc = html.escape


def load(rel):
    with open(os.path.join(ROOT, rel)) as f:
        return json.load(f)


def read(rel):
    with open(os.path.join(ROOT, rel)) as f:
        text = f.read()
    title = None
    if text.startswith("<!-- title:"):
        first, text = text.split("\n", 1)
        title = first[len("<!-- title:"):-len("-->")].strip()
    return title, text


SITE = load("data/site.json")
PRODUCTS = load("data/products.json")
COLLECTIONS = load("data/collections.json")
BY_HANDLE = {p["handle"]: p for p in PRODUCTS}
COL = {c["handle"]: c for c in COLLECTIONS}
BASE_URL = "https://" + SITE["domain"]

MENU = [
    ("Home", ""),
    ("Shop", "collections/all/", [
        ("Necklace Sets", "collections/necklace-sets/"),
        ("Earrings", "collections/earrings/"),
        ("Pendant Sets", "collections/pendant-sets/"),
        ("Mala’s", "collections/mala-s/"),
        ("The Dulha Collection", "collections/the-dulha-collection/"),
        ("Hair Accessories", "collections/hair-accessories/"),
    ]),
    ("The Shaadi Edit", "collections/the-shaadi-edit/"),
    ("Rent", "collections/jewellery-on-rent/"),
    ("Contact", "pages/contact/"),
    ("Blogs", "blogs/styling-guides/"),
    ("About Us", "pages/about-us/"),
    ("Spotted In Bling", "pages/spotted-in-bling/"),
]
SHAADI_FUNCTIONS = ["sangeet", "haldi", "mehendi", "carnival-pool-party", "groom"]
POLICIES = [("Privacy policy", "privacy-policy"), ("Refund policy", "refund-policy"),
            ("Terms of service", "terms-of-service"), ("Shipping policy", "shipping-policy"),
            ("Contact information", "contact-information")]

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
        for h, *_ in [(e[1].split("/")[1],) for e in MENU[1][2]])
    best = members("best-sellers")[:8]
    _, spotted = read("data/pages/spotted-in-bling.html")
    import re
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
    intro = """<h1 class="shaadi__h">The Shaadi Edit</h1>
<p>A wedding isn't one outfit — it's five or six. The Shaadi Edit groups our jewellery by function, so you can plan your looks for the whole celebration in one place: haldi, mehendi, sangeet, the pool party and the groom.</p>
<h2>How do I choose jewellery for each wedding function?</h2>
<p>Start with the main wedding look, then work backwards. Daytime functions like haldi and mehendi suit lighter earrings and matar malas. Sangeet is the night for a statement kundan or jadau set. The groom's look is finished with a kalgi for the turban and a layered mala.</p>
<h2>Is this edit for brides only?</h2>
<p>No. These pieces are chosen for brides, bridesmaids, family and guests. Repeat a favourite set across two functions, or mix one statement piece with simpler earrings.</p>
<p>Every piece is hand-picked by Seema. Want to ask about renting a piece for a function? <a href="https://wa.me/{wa}" target="_blank" rel="noopener">Message us on WhatsApp.</a></p>""".format(wa=SITE["whatsapp"])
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
    import re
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
    for h in ["about-us", "spotted-in-bling", "rental-policy", "contact"]:
        title, body = read(f"data/pages/{h}.html")
        extra = ""
        if h == "contact":
            extra = f'<div class="btns btns--left"><a class="btn btn--wa" href="https://wa.me/{SITE["whatsapp"]}" target="_blank" rel="noopener">{ICON_WA} Message us on WhatsApp</a><a class="btn btn--outline" href="mailto:{SITE["email"]}">Email us</a></div>'
        build_simple(f"pages/{h}", title, body, current=f"pages/{h}/", extra=extra)
    for label, h in POLICIES:
        title, body = read(f"data/policies/{h}.html")
        build_simple(f"policies/{h}", title or label, body)


def build_blog():
    b = SITE["blog"]
    r = "../../"
    items = []
    for a in b["articles"]:
        date = datetime.fromisoformat(a["published"]).strftime("%B %-d, %Y")
        img = f'<img src="{r}{a["image"]}" alt="" loading="lazy">' if a.get("image") else ""
        items.append(f'<a class="post" href="{r}blogs/{b["handle"]}/{a["handle"]}/"><div class="post__media">{img}</div><div class="post__meta">{date}</div><h2 class="post__title">{esc(a["title"])}</h2><p>{esc(a["summary"])}</p></a>')
        _, body = read(f"data/blog/{a['handle']}.html")
        art = f'<article class="wrap narrow"><p class="post__meta">{date} · {esc(a["author"])}</p><h1 class="page__h">{esc(a["title"])}</h1><div class="rte">{body}</div><p><a class="link" href="../">← Back to {esc(b["title"])}</a></p></article>'
        page(f"blogs/{b['handle']}/{a['handle']}", a["title"], art, current=f"blogs/{b['handle']}/", description=a["summary"], image=a.get("image"))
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


def main():
    cname = os.path.join(OUT, "CNAME")
    keep_cname = open(cname).read() if os.path.exists(cname) else None
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "assets"))
    shutil.copytree(os.path.join(ROOT, "assets", "img"), os.path.join(OUT, "assets", "img"))
    for f in ["site.css", "site.js"]:
        shutil.copy(os.path.join(ROOT, "src", f), os.path.join(OUT, "assets", f))
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    if keep_cname:
        open(cname, "w").write(keep_cname)

    build_home()
    for c in COLLECTIONS:
        if c["handle"] != "the-shaadi-edit":
            build_collection(c)
    build_all_collection()
    build_shaadi()
    for p in PRODUCTS:
        build_product(p)
    build_pages()
    build_blog()
    build_search()
    build_404()
    urls = [""] + [f"collections/{c['handle']}/" for c in COLLECTIONS] + ["collections/all/"] + \
        [f"products/{p['handle']}/" for p in PRODUCTS] + \
        [f"pages/{h}/" for h in ["about-us", "contact", "spotted-in-bling", "rental-policy"]] + \
        [f"blogs/{SITE['blog']['handle']}/"] + [f"blogs/{SITE['blog']['handle']}/{a['handle']}/" for a in SITE["blog"]["articles"]]
    build_seo(urls)
    print(f"Built {len(urls)} pages into docs/")


if __name__ == "__main__":
    main()
