# Bling By Seema website

The www.blingbyseema.in catalogue site, moved off Shopify in December 2026.
Customers browse here and order or rent on WhatsApp.

- `data/` – the content: `products.json`, `collections.json`, `site.json` (WhatsApp number, socials, announcement), and page/blog/policy HTML.
- `assets/img/` – all product and page photos (self-hosted; Shopify's image server stops once the store closes).
- `src/` – stylesheet and script (colours and fonts carried over from the Shopify "Whisper" theme).
- `tools/build.py` – builds the site into `docs/`, which GitHub Pages serves. Run `python3 tools/build.py` after any change to `data/` or `src/` (needs Python 3; `tools/import_shopify.py` was the one-off import and also needs Pillow).

URLs match the old Shopify store (`/products/<handle>`, `/collections/<handle>`, `/pages/<handle>`), so existing links keep working.
