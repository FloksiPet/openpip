# PIP Producer Onboarding — step-by-step

*How any manufacturer/seller puts a **verifiable, dealer-ready** product feed online, using
**FloksiPet** as the live worked example. A dealer (e.g. PForm) pulls this feed, verifies the
signatures locally, and resells with its own markup — no central server, no permission needed.*

> You sign once with your private key. Anyone — a dealer, a customer, a crawler — can prove the data
> is yours and untampered, forever, offline. The "root of trust" is your key bound to your domain.

---

## Step 0 — Prerequisites

Pick whichever you already have — the result is identical:
- **Python** 3.10+ with `pip install cryptography` (the reference path), **or**
- **PHP** with `ext-sodium` — works on cheap **shared hosting**; `build.php` is dependency-light
  (pure-PHP Base58, no `gmp` needed), **or**
- **Nothing at all** — open `site/pip-studio.html` in a browser and do it by hand (see Step 6).

Your catalog can be any structured form. FloksiPet already publishes a Google/Facebook product feed
(`https://floksipet.com/facebook_feed.xml`, RSS 2.0 + `xmlns:g`), so we build straight from that — but a
**CSV exported from Google Sheets works the same** (the builder maps either; see the table in Step 2 and
[`sample-catalog.csv`](sample-catalog.csv)).

## Step 1 — Generate your keys (once)

```bash
python3 ../../scripts/generate-pid.py --new-keypair --nonce "_bootstrap" --save ./keys/
```
This writes `keys/private.key` (64-char hex) and `keys/public.key` (`base64url:…`).

> 🔐 **The private key is private.** It never leaves your machine/server and is **never committed**
> (here it is `.gitignore`d; the repo only ships `keys/private.key.example`, a placeholder). Anyone
> with it can sign feeds as you. The **public** key is safe to publish — it goes inside every feed as
> `pip:owner_pubkey` / `pip:pubkey`, and that is what verifiers use.

## Step 2 — Build the signed feed from your catalog

```bash
# Python (reference):
python3 build.py                              # fetch live XML feed, sign all, write index.json
python3 build.py --source ./catalog.csv       # …or from a CSV (Google Sheets export)
python3 build.py --limit 5                    # sample while testing

# PHP (shared hosting) — same output:
php build.php --source=catalog.csv            # CSV
php build.php --source=feed.xml               # XML (needs ext-simplexml; CSV needs nothing extra)
```

`build.py` maps each catalog item into the four PIP buckets and signs each product as its own
**genesis** feed (`pip:seq=1`, `pip:prev_hash=GENESIS`). Mapping used here:

| Source (`facebook_feed.xml`) | PIP bucket | Field | Signed? |
|---|---|---|---|
| `g:brand` | `invariant` | `brand` | ✅ |
| `g:material` | `invariant` | `material` | ✅ |
| `g:color` | `invariant` | `color` | ✅ |
| `g:size` | `invariant` | `size` | ✅ |
| `g:gtin` (when present) | `invariant` | `gtin` | ✅ |
| constant `UA` | `invariant` | `country_of_origin` | ✅ |
| your net weight (via `--net-weights sku,grams`) | `invariant` | `weight_g` (net, immutable) | ✅ |
| `g:shipping_weight` (`kg`→`g`) | `offers` | `shippingWeight` (packaging — dealer may override) | ❌ dealer-side |
| `title` | `localized.uk` | `name` | ✅ |
| `description` | `localized.uk` | `description` | ✅ |
| `g:image_link` | `localized.uk` | `images[]` | ✅ |
| `g:price` | `commerce` | `suggested_price` + `price_currency` (MSRP) | ✅ |
| `g:price` | `offers` | `price` / `priceCurrency` | ❌ dealer-side |
| `g:availability` | `offers` | `availability` (`in stock`→`InStock`) | ❌ |
| `g:condition` | `offers` | `itemCondition` | ❌ |
| `g:id` | core / `offers` | `pip:product_nonce` ; `sku` | core / ❌ |
| `link` | `offers` | `url` | ❌ |

**invariant** = immutable physical facts (changing them = a new product). **localized** = per-language
text/media. **commerce** = your suggested retail price (signed, but you may update it). **offers** =
the *dealer's* actual price/stock — **never** signed by you; the dealer fills it in.

Output: `.well-known/pip/index.json` — a §33 Variant C bundle (`pip:feeds[]`), each product
individually signed.

## Step 3 — Publish it on your domain

Upload `index.json` so it is served at:
```
https://floksipet.com/.well-known/pip/index.json
```
Serve it with `Content-Type: application/json` and `Access-Control-Allow-Origin: *` (dealers and
browsers fetch it cross-origin).

## Step 4 — Prove you own the domain (Access Level 2)

Cryptography proves *“key K signed this”*. Binding *“K = FloksiPet”* is done by publishing your key
under your domain. Add **one** DNS TXT record for the whole brand (your key owns every product under it):

```
_pip.floksipet.com.  TXT  "pip1 k=ed25519 pubkey=A7Oym-XJEcGFHRSv-rQ2ypVvv8oV9QSdJUPdEL8y1cA"
```
*(One record per KEY — there is no per-product form. Product authorship is already proved by
the feed signature; DNS only answers “does this key belong to this domain” (§18.1).)*

Alternatively (or in addition) publish the key at `https://floksipet.com/.well-known/pip-pubkey.json`.
The feed carries `brand_owner_id: "floksipet.com"` — since that value IS a domain, it is itself
the anchor telling a verifier which domain to check (§8.2, §18.3). No separate
`pip:anchor_domain` is emitted: the same fact in two signed places is forbidden by I-054.
Once DNS (or `.well-known`) matches the key in the feed → **Access Level 2 (domain-verified)**.

## Step 5 — Hand it to a dealer; the dealer verifies

A dealer (PForm) pulls your `index.json` and runs the **same** check before trusting/reselling:

```bash
python3 verify.py            # PID · Ed25519 signature · feed_hash · genesis — per product
```
It uses only the **public** key embedded in the feed. If any product was altered (price, name,
weight…), verification fails for that product — try it: change one value and re-run. After verifying,
the dealer adds its own `offers` (its price/stock) and sells. Your signed facts stay intact.

## Step 6 — See the whole process in a browser (no install)

To *watch* it happen end-to-end without any setup, open `site/pip-studio.html` in a browser:
1. **Generate keys** — an Ed25519 pair is created in the browser (private key stays in the page).
2. **Drop a CSV or XML** (e.g. [`sample-catalog.csv`](sample-catalog.csv) or your Google Sheets export),
   map the columns, and watch each row turn into a **PID** and a signed record.
3. **Download** the signed bundle (the same `index.json` the scripts produce).
4. There's a built-in **test panel** that checks the math against the spec vectors (D.1/D.2/D.4b).

This is the fastest way to "feel" what `build.py`/`build.php` do — the page runs the identical
algorithm (16-char PID, Ed25519, RFC 8785 canonical JSON).

---

## Updating the feed later (price, weight, sub-SKUs)

What you provide depends on **which bucket** changes:

- **Price (MSRP)** — `commerce` is signed but *updatable*. Keep the same `pip:product_nonce`/PID and
  publish the next feed for that PID with `pip:seq = seq+1` and `pip:prev_hash =` the previous feed's
  `pip:feed_hash` (the per-PID hash chain). Same for new photos/description (`localized`).
- **Packaging / shipping weight** — lives in the **unsigned** `offers`, so change it freely any time
  (a dealer overrides it anyway). No new signature is needed for that field; just republish.
- **Net product weight** (`invariant.weight_g`) — `invariant` is **immutable physical fact**. Changing
  it is, by definition, a *different* product → new `pip:product_nonce` → new PID. So set net weight
  correctly the first time (supply it via `--net-weights sku,grams`); don't put a guess there.
- **Sub-SKUs (sizes)** — each size is its own PID (`nonce = g:id`). Add/remove a size = add/remove that
  product's feed in the bundle; change its price = a `commerce` update on that PID.

> `build.py` currently emits each product as a fresh **genesis** (`seq=1`). For true *updates over time*
> (seq+1 + prev_hash chaining) use `scripts/sign-feed.py --prev <previous-signed.json>`, or extend
> `build.py` to read the previous `index.json` and carry each PID's `seq`/`prev_hash` forward.
