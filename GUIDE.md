# How to update the Bling By Seema website

You can make every change on **github.com** in your web browser. You don't need to install anything.
When you save a change, GitHub rebuilds the website for you. The new version goes live in about **2 minutes**.

> **Tip:** You can also ask Claude to make any of these changes for you.

---

## The basics

- All the website's content is in the **`data`** folder of this repository.
- Every product is a small text file in **`data/products`**.
- Product photos go in **`assets/img/products`**.
- **To edit a file:** open it, then click the **pencil icon ✏️** (top right of the file).
- **To save:** click the green **Commit changes…** button, then **Commit changes** again in the box that opens.
- **To check your update went live:** open the **Actions** tab at the top of the repository.
  - A **green tick ✅** means the website is updated.
  - A **red cross ❌** means something in your change needs fixing. The live site keeps showing the last good version. See [When something goes wrong](#when-something-goes-wrong).

---

## Change a price, title or description

1. Go to **`data/products`** and open the product's file. The file names match the web addresses. For example, the page `blingbyseema.in/products/rajgaj-pearl-earrings` comes from `rajgaj-pearl-earrings.md`.
   Tip: press **`t`** on the repository page and type part of the name to find a file fast.
2. Click the **pencil ✏️**.
3. Change what you need, for example `price: 1099` → `price: 1299`.
4. Click **Commit changes…** → **Commit changes**.

A product file looks like this:

```
---
title: Rajgaj Pearl Earrings
price: 1099
rental: no
available: yes
type: Earrings
collections: earrings, carnival-pool-party, best-sellers
images: rajgaj-pearl-earrings-1.jpg, rajgaj-pearl-earrings-2.jpg
tags: earrings, pearl, festive
added: 2026-09-18
---
Make a regal statement with the **Rajgaj Pearl Earrings**.

- Royal elephant-inspired design
- Antique gold-tone finish
```

What each line means:

| Line | What it does |
|---|---|
| `title:` | The product name. |
| `price:` | Price in rupees, numbers only (e.g. `2499`). For rent-only pieces, use `0`. |
| `compare_at_price:` | *(optional)* An old price to show crossed out, for a sale. |
| `rental:` | `yes` for rent-only pieces. They show "Price on enquiry" and an **Enquire to rent on WhatsApp** button. |
| `available:` | `no` marks a product **Sold out**. Its button changes to **Ask about availability**. |
| `type:` | The kind of piece, e.g. Earrings or Necklace Sets. Used by search. |
| `collections:` | Which collection pages the product appears on, separated by commas. Use the file names from `data/collections`. See the list below. |
| `images:` | The photo file names, separated by commas. The first one is the main photo. |
| `tags:` | Extra words that help people find it in search. |
| `added:` | The date it was added (year-month-day). New products appear first. |
| `hidden:` | *(optional)* `yes` hides a product without deleting it. |

Everything **below the second `---`** is the description. Write it as normal text:
- Leave an empty line between paragraphs.
- Start a line with `- ` for a bullet point.
- Put `**two stars**` around words to make them **bold**.

### Collection names you can use

`necklace-sets`, `earrings`, `pendant-sets`, `mala-s`, `hair-accessories`, `the-dulha-collection`, `groom`,
`jewellery-on-rent`, `best-sellers` (shown as "Most Viewed" on the home page),
and for the Shaadi Edit: `haldi`, `mehendi`, `sangeet`, `carnival-pool-party`.

---

## Add a new product

**Step 1: Upload the photos**

1. Go to the **`assets/img/products`** folder.
2. Click **Add file** → **Upload files**, then drag in your photos.
3. Click **Commit changes**.

Tips for photos:
- Use **JPG** or **PNG**. iPhone photos are sometimes HEIC. To fix that, on your iPhone go to Settings → Camera → Formats → **Most Compatible**, or send the photo to yourself on WhatsApp first.
- Name them simply, without spaces, e.g. `ruby-jhumka-1.jpg`, `ruby-jhumka-2.jpg`.
- Big photos are fine. The website shrinks them automatically.
- Portrait photos look best, because product cards are 4:5.

**Step 2: Create the product file**

1. Go to the **`data/products`** folder.
2. Click **Add file** → **Create new file**.
3. Name it after the product, using **small letters and dashes only**, ending in `.md`. For example, `ruby-jhumka-earrings.md` becomes `blingbyseema.in/products/ruby-jhumka-earrings`.
4. Paste this, then fill it in:

```
---
title: Ruby Jhumka Earrings
price: 2499
rental: no
available: yes
type: Earrings
collections: earrings
images: ruby-jhumka-1.jpg, ruby-jhumka-2.jpg
tags: earrings, ruby, jhumka, festive
added: 2026-12-20
---
Describe the piece here.

- What's included
- Finish and stones
- Ideal for
```

5. Click **Commit changes…** → **Commit changes**.

---

## Mark a product as sold out, or back in stock

Open its file, then change `available: yes` to `available: no` (or back again). Save.

## Remove a product

Open its file, click the **⋯** menu (top right), choose **Delete file**, then click **Commit changes**.
To hide it only for now, add a line `hidden: yes` instead.

## Change a product's photos

Upload the new photos (as in "Add a new product", step 1). Then update the `images:` line in the product's file.
The first photo listed is the main one.

---

## Edit a page (About Us, Contact, Rental Policy, Spotted in Bling…)

Pages are in **`data/pages`**. Open the file, click the **pencil ✏️**, edit the text and save.

## Create a new page

1. In **`data/pages`**, click **Add file** → **Create new file**.
2. Name it, for example `bridal-styling.md`. It will appear at `blingbyseema.in/pages/bridal-styling`.
3. Paste and fill in:

```
---
title: Bridal Styling
---
Your text here.

## A heading

More text. To add a photo, upload it to assets/img/content, then write:

![Description of the photo](/assets/img/content/my-photo.jpg)
```

4. Save. To put the page in the website's menu, see the next section.

## Add a blog post

Same as a new page, but create the file in **`data/blog`**, with this header:

```
---
title: Your blog title
date: 2026-12-20
author: Seema Daga
summary: One or two sentences shown on the blog list.
image: content/cover-photo.jpg
---
```

---

## Change the menu, WhatsApp number, announcement bar or social links

These are in **`data/site.json`**. Edit carefully: keep every `"quote mark"` and `,` comma exactly as they are, and change only the words inside the quotes.

- `"announcement"`: the text in the pink bar at the top ("Check out our new arrivals !").
- `"whatsapp"`: the WhatsApp number, with country code and no `+` or spaces (`918777684199`).
- `"phone_display"`, `"email"`, `"instagram"`, `"facebook"`: contact details and links.
- `"menu"`: the menu. To add a page, copy a line like
  `{"label": "About Us", "link": "/pages/about-us/"},` and change the label and link.
- `"home_collections"`: the 6 collections shown on the home page under "Shop by collection".
- `"shaadi_edit_sections"`: the collections shown on The Shaadi Edit page, in order.

## Edit a collection page's text or photo

Collections are in **`data/collections`**. The text below the `---` lines is shown at the top of the collection page.
`image:` is the photo used for the collection's card on the home page, and it lives in `assets/img/collections`.
Which products appear in a collection is set **in each product's file**, on the `collections:` line.

---

## When something goes wrong

If the **Actions** tab shows a red ❌:
1. Click the failed run, then click **build**, then open **Build the website**.
2. Read the message under "The website was NOT updated". It names the file and the problem. For example:
   - *photo not found: assets/img/products/ruby-jhumka-1.jpg*: the photo name doesn't match. Check capital letters and `.jpg` vs `.jpeg`.
   - *file names may only use small letters, numbers and dashes*: rename the file. Open it, click the pencil, and edit the name at the top.
   - *price should be a number*: write `2499`, not `Rs 2,499`.
3. Fix it and save again. The live website keeps showing the last good version until then.

If you are stuck, ask Claude: *"My website update failed, can you fix it?"*
