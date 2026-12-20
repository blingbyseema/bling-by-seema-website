# Bling By Seema website

The www.blingbyseema.in catalogue site, moved off Shopify in December 2026.
Customers browse here and order or rent on WhatsApp.

**To update the website, see [GUIDE.md](GUIDE.md).** Every change can be made on github.com in the browser.

## How it works

- `data/`: the content. One file per product (`data/products`), collection, page, blog post and policy. Plus `site.json` for the WhatsApp number, menu, announcement and socials.
- `assets/img/`: every photo. They're self-hosted, so nothing depends on Shopify.
- `src/`: the stylesheet and script. Colours and fonts come from the old Shopify "Whisper" theme.
- `tools/build.py`: turns `data/` into the website in `_site/`. It checks for mistakes (missing photos, bad prices, unknown collections) and refuses to publish if it finds any.
- `.github/workflows/publish.yml`: runs the build and publishes to GitHub Pages on every save to `main`.

Run it locally: `pip install markdown pillow && python3 tools/build.py`, then open `_site/`.

URLs match the old Shopify store (`/products/<handle>`, `/collections/<handle>`, `/pages/<handle>`), so existing links keep working.
`tools/import_shopify.py` was the one-off import from Shopify and is kept for reference.
