# FloksiPet — PIP producer pilot

Real producer-side pilot of **PIP v2.2**: FloksiPet turns its live product catalog
(`https://floksipet.com/facebook_feed.xml`) into a **signed, dealer-ready** feed published at
`/.well-known/pip/index.json`. It is both (a) the real feed FloksiPet hands to a dealer (PForm),
and (b) a test that runs the protocol end-to-end on real data.

**Step-by-step onboarding (any producer can follow): → [`GUIDE.md`](GUIDE.md).**

## Contents

| File | What |
|---|---|
| [`build.py`](build.py) / [`build.php`](build.php) | Build the signed feed (Python reference **or** PHP for shared hosting) |
| [`verify.py`](verify.py) / [`verify.php`](verify.php) | The verifier / test — PID · signature · feed_hash · genesis per product |
| [`sample-catalog.csv`](sample-catalog.csv) | Example CSV input (Google Sheets columns) — `build` reads CSV **or** XML |
| [`GUIDE.md`](GUIDE.md) | Producer onboarding roadmap (keys → feed → publish → DNS TXT → dealer) |
| [`DEALER.md`](DEALER.md) | Dealer/reseller guide (PForm): pull → verify → add your offer → sell |
| `.well-known/pip/index.json` | The signed §33 Variant C bundle (the published artifact) |
| `keys/public.key` | Public signing key (safe to publish) |
| `keys/private.key.example` | Placeholder — the **real** `keys/private.key` is gitignored, never committed |

## Two languages, two input formats — same result

The PID/signature/feed_hash depend only on your key + the SKU, **not** on the language or the input
format. Proven: a feed signed by `build.php` from a **CSV** is byte-identical to one signed by
`build.py` from the **XML feed** (same PID, same signature), and either verifier accepts either feed.

```bash
# Python (reference) — from the live XML feed:
python3 build.py            &&  python3 verify.py
# PHP (shared hosting, only ext-sodium needed) — from a CSV (Google Sheets export):
php build.php --source=sample-catalog.csv  &&  php verify.php
```
Want to **see it without installing anything?** Open `site/pip-studio.html` in a browser:
generate keys, drop a CSV/XML, and watch each product become a PID + signed feed (it has a built-in
test panel against the spec vectors).

## Quick start

```bash
python3 build.py        # build the signed feed (cryptography required)
python3 verify.py       # verify every product with the public key only
```

## 🔐 Private key

The real `keys/private.key` is generated locally, `chmod 600`, **gitignored**, and **never
committed** — this is the production key FloksiPet signs with. In the repo its slot is held by
`keys/private.key.example` (a clearly-marked placeholder). Anyone holding the private key can sign
feeds as FloksiPet; if it leaks, rotate it (KeyRotation).

## This pilot's public identity

- **pubkey:** `base64url:A7Oym-XJEcGFHRSv-rQ2ypVvv8oV9QSdJUPdEL8y1cA`
- **brand_owner_id:** `floksipet.com` (§9.1; being a domain it IS the anchor — §18.3, I-054) · **feed_url:** `https://floksipet.com/.well-known/pip/index.json`
- **nonce scheme:** `pip:product_nonce = g:id` (the SKU, e.g. `FLP0119203-S`)
- **roles:** `["creator","manufacturer"]`
- **scale:** 661 products signed & verified — the count in `.well-known/pip/index.json`, the published artefact (a few are published without `commerce`, see below)

---

## Findings (what the pilot surfaced)

The pilot's second job was to find bugs. It found four, all addressed:

1. **`scripts/sign-feed.py` dropped `commerce` from the signed output.** `commerce` is part of the
   signing payload (so it *is* signed), but the output assembler omitted it → the published feed
   couldn't be re-verified. **Fixed** in `sign-feed.py`; `build.py` carries `commerce` correctly.
   The tamper test (flip a `suggested_price` → verification fails) confirms MSRP is now signed.
2. **Docs prototypes truncated the PID to 10 chars** in 3 of 4 languages (`openpip-docs.html`:
   JS ×2, PHP). The spec mandates **16**. **Fixed**; the `impl/*.md` guides are master-aligned.
3. **Cross-product hash chaining is non-spec for a bundle.** The docs `build_feed` chained
   `pip:prev_hash` across *different* products with increasing `pip:seq`. In a bundle of **distinct**
   products each is its own **genesis** (`seq=1`, `prev_hash=GENESIS`); the per-PID hash chain is for
   a product's **future updates**, not other bundle members. `build.py`/`verify.py` use the correct
   per-product genesis model.
4. **Data quality in `facebook_feed.xml`** (confirmed against the live feed, not a parse bug):
   3 products literally contain `<g:price>0.00 UAH</g:price>` —
   `FLP0318422-L`, `FLP0310116-L`, `FLP0311316-M`. A non-positive MSRP is invalid, so `build.py`
   publishes those products **without** `commerce` (invariant + localized still signed).
   → **Action for FloksiPet:** set real prices for these SKUs in the catalog, then rebuild.
5. **PHP canonical JSON escaped `/`.** `impl/php.md`'s `canonicalJson` used `json_encode($v,
   JSON_UNESCAPED_UNICODE)` — PHP escapes `/` by default (`https:\/\/…`), which would break
   cross-language signatures for any URL in `localized.images`. **Fixed** (`JSON_UNESCAPED_SLASHES`);
   `build.php` does this too. Proven: PHP↔Python signed feeds are now byte-identical.

**Weight model.** `g:shipping_weight` is **gross** (product + packaging). Packaging is logistics and a
dealer may repackage, so it is published in the **unsigned** `offers.shippingWeight` (dealer-overridable —
proven: changing it does not break the signature). The signed `invariant.weight_g` is reserved for **net**
product weight and is emitted only when supplied via `build.py --net-weights sku,grams` (the catalog feed
has no net weight today). **GTIN:** `g:gtin` is empty for all 661 items (`g:identifier_exists=false`), so
`gtin` is omitted; it maps into `invariant.gtin` automatically once you start populating it.
