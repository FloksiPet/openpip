# Dealer guide — reselling a PIP feed (PForm & any reseller)

*The producer side is [`GUIDE.md`](GUIDE.md). This is the other end: how a dealer (e.g. PForm) pulls
FloksiPet's signed feed, verifies it locally, and resells with its **own** price, stock and packaging —
while the producer's signed facts stay provably intact.* UI counterpart: `site/openpip-dealer.html`.

## Step 1 — Pull the feed

```
GET https://floksipet.com/.well-known/pip/index.json
```
A §33 Variant C bundle: `pip:feeds[]`, each product individually signed.

## Step 2 — Verify before you trust (do not skip)

Run the producer's verifier or your own — it needs only the **public** key inside the feed:
```bash
python3 verify.py --feed ./index.json     # PID · Ed25519 signature · feed_hash · genesis
```
Only resell products that pass. A failure means the data was altered after signing — reject that product.

## Step 3 — Confirm who the key belongs to

The signature proves *“this key signed it.”* To know the key is **FloksiPet**, check the key↔domain binding:
the feed declares `brand_owner_id: "floksipet.com"` — a domain, so it is itself the
anchor (§18.3); verify the matching DNS TXT
(`_pip.floksipet.com`) or `https://floksipet.com/.well-known/pip-pubkey.json` carries the same pubkey.
That is **Access Level 2** (domain-verified) — see [`GUIDE.md`](GUIDE.md) Step 4.

## Step 4 — Add YOUR offer (and nothing else)

You sell by filling the **unsigned** `offers` object per product — your price, stock, packaging, link.
You must **never** modify the signed buckets; doing so breaks verification for everyone.

| Bucket | Dealer may change? | Notes |
|---|---|---|
| `invariant` (brand, material, color, size, gtin, net `weight_g`) | ❌ read-only | signed physical facts |
| `localized` (name, description, images) | ❌ read-only | signed; you may display/translate locally but keep `source` honest |
| `commerce` (`suggested_price`) | ❌ read-only | producer MSRP — reference only |
| `offers` (`price`, `priceCurrency`, `availability`, `shippingWeight`, `sku`, `url`) | ✅ **yours** | your actual price/stock; **your packaging weight** |

Example — your own listing for one product (replace only `offers`):
```json
"offers": {
  "@type": "Offer",
  "price": 420, "priceCurrency": "UAH",
  "availability": "InStock",
  "shippingWeight": { "value": 90, "unitCode": "GRM" },   // YOUR packaging
  "sku": "PFORM-FLP0119203-S",
  "url": "https://pform.example/p/FLP0119203-S"
}
```
Total shipping weight you charge = net product weight (`invariant.weight_g`, when present) + **your**
`offers.shippingWeight`. Changing `offers.shippingWeight` does **not** invalidate the producer's signature.

## Step 5 — Stay in sync

Re-fetch periodically. Detect changes via each product's `pip:feed_hash` (and `pip:seq` once the producer
publishes updates): unchanged hash → nothing to do; changed → re-verify, then refresh your listing.

**Optional: webhook push (spec §13.1).** `build.php --webhook-url=https://your-dealer-endpoint/...` sends a
signed delta (`{pid, feed_hash, seq}` per changed product) right after a build — a nudge to check sooner,
never a replacement for the periodic re-fetch above. Your receiver MUST still verify the signature, MUST
NOT trust product data carried in the webhook body, and MUST re-fetch + re-verify the real feed before
applying anything. Full format and rules: spec §13.1. Reference implementation (both sides): this file's
sibling `build.php` (`sendWebhook()`). The dealer-side receiver and poller
(`api/pip-webhook.php`, `cron/pip-poll.php`) live outside this repository, in the PForm codebase.
