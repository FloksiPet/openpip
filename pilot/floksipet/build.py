#!/usr/bin/env python3
"""
build.py — FloksiPet producer-side PIP feed builder (pilot)
===========================================================

Turns the live FloksiPet Google/Facebook product catalog
(https://floksipet.com/facebook_feed.xml) into a SIGNED PIP v2.2 bundle and
writes it to .well-known/pip/index.json — exactly what FloksiPet hands to a
dealer (PForm) and what any verifier checks.

What it does:
  1. Fetch the Google/Facebook RSS feed (xmlns:g) — or read a local copy (--source FILE).
  2. Map each <item> → PIP buckets:
       invariant (signed, physical) · localized (signed, text/media) ·
       commerce (signed MSRP §6.4) · offers (UNSIGNED dealer offer §6.3/§10).
  3. Derive each PID and sign each product as its own GENESIS feed
     (seq=1, prev_hash=GENESIS) with the real Ed25519 private key.
  4. Assemble the §33 Variant C bundle (key "pip:feeds") and write index.json.

All cryptographic values are computed via reference/python/pip_core.py — NEVER invented.

Usage:
  python3 build.py                          # fetch live feed, sign all, write index.json
  python3 build.py --limit 5                # sample the first 5 products
  python3 build.py --source ./feed.xml      # offline: read a local feed copy

Requires: pip install cryptography
"""

import argparse
import csv
import datetime
import io
import os
import sys
import urllib.request
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "reference", "python"))

from pip_core import (  # noqa: E402  (path set above)
    derive_pid, canonical_json, compute_feed_hash, signing_payload,
    pubkey_to_hex, GENESIS_PREV_HASH, PROTOCOL_ID,
)

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    import base64
    import re
    import json
except ImportError:
    print("❌ This script requires: pip install cryptography")
    sys.exit(2)

# ─── Config ─────────────────────────────────────────────────────────────────────
FEED_URL_DEFAULT   = "https://floksipet.com/facebook_feed.xml"
ANCHOR_DOMAIN      = "floksipet.com"
# §9.1 lists brand_owner_id as MUST; §8.2 defines it and allows a domain as the value.
# Because this value IS a domain, is_domain() is true and by §8.2/I-054 it IS the anchor
# domain — so no pip:anchor_domain goes into the signed payload. ANCHOR_DOMAIN above
# survives only for the two surfaces that are NOT the signed feed: the §13.1 webhook
# payload and the (still unsigned) bundle header, which I-055 tells verifiers to ignore.
BRAND_OWNER_ID     = "floksipet.com"
PUBLISH_FEED_URL   = "https://floksipet.com/.well-known/pip/index.json"
ROLES              = ["creator", "manufacturer"]
COUNTRY_OF_ORIGIN  = "UA"
G = "{http://base.google.com/ns/1.0}"   # Google product namespace

AVAILABILITY_MAP = {
    "in stock": "InStock", "out of stock": "OutOfStock",
    "preorder": "PreOrder", "available for order": "InStock",
}


# ─── Key loading ────────────────────────────────────────────────────────────────
def load_private_key(path: str):
    """Load Ed25519 private key (64-char hex). Returns (priv, pub_b64url, pub_hex)."""
    if not os.path.exists(path):
        print(f"❌ Private key not found: {path}")
        print("   Generate it: python3 ../../scripts/generate-pid.py --new-keypair "
              '--nonce "_bootstrap" --save ./keys/')
        sys.exit(2)
    raw = open(path).read().strip()
    if not re.match(r"^[0-9a-fA-F]{64}$", raw):
        print(f"❌ Expected 64-char hex private key in {path} (did you point at the placeholder?)")
        sys.exit(2)
    priv = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(raw))
    pub_bytes = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    pub_b64url = "base64url:" + base64.urlsafe_b64encode(pub_bytes).decode().rstrip("=")
    return priv, pub_b64url, pub_bytes.hex()


# ─── Feed parsing helpers ────────────────────────────────────────────────────────
def text(item, tag):
    el = item.find(tag)
    return el.text.strip() if el is not None and el.text else None


def parse_weight_g(raw):
    """'0.04 kg' → 40 ; '40 g' → 40. Returns int grams or None."""
    if not raw:
        return None
    m = re.search(r"([0-9]*\.?[0-9]+)\s*(kg|g|grams?|кг|г)?", raw, re.I)
    if not m:
        return None
    val, unit = float(m.group(1)), (m.group(2) or "g").lower()
    grams = int(round(val * 1000 if unit in ("kg", "кг") else val))
    return grams if grams > 0 else None   # 0 g = unusable → treat as missing


def parse_price(raw):
    """'370.00 UAH' / '370,00' → (370, 'UAH'). Integer when whole, else float. <=0 → no price."""
    if not raw:
        return None, None
    m = re.search(r"([0-9]*\.?[0-9]+)\s*([A-Za-z]{3})?", raw.replace(",", "."))
    if not m:
        return None, None
    val = float(m.group(1))
    if val <= 0:
        return None, None   # price 0 (or absent) → no MSRP; commerce/offer price omitted
    val = int(val) if val.is_integer() else val
    return val, (m.group(2) or "UAH").upper()


# CSV header aliases (lower-cased) → normalized key. Works with a Google Sheets export.
CSV_ALIASES = {
    "id": ["артикул", "sku", "id"], "brand": ["бренд", "brand"], "material": ["матеріал", "material"],
    "color": ["колір", "color"], "pattern": ["принт", "pattern", "візерунок"],
    "size": ["розмір", "size"], "gender": ["стать", "gender"], "age_group": ["вік", "age_group"],
    "weight_g": ["вага_г", "weight_g", "weight"],
    "title": ["назва", "name", "title"], "description": ["опис", "description"],
    "modification": ["модифікації", "модифікація", "modification"],
    "type": ["тип", "type"], "fiber": ["волокно", "fiber"],
    "napped": ["начіс", "napped"], "stretch": ["stretch", "еластичність"],
    "keywords": ["ключові_слова", "keywords"], "category": ["категорія", "category"],
    "google_category": ["google_category", "google_product_category"],
    "image": ["фото", "image", "image_link", "photo"], "price": ["ціна", "price", "вартість"],
    "qty": ["кількість", "qty", "quantity"], "gtin": ["gtin"],
    "shipping_weight": ["shipping_weight", "вага"], "condition": ["condition", "стан"],
    "availability": ["availability", "наявність"], "link": ["link", "url", "посилання"],
}


def rows_from_xml(xml_bytes):
    """Google/Facebook RSS (xmlns:g) → list of normalized row dicts."""
    root = ET.fromstring(xml_bytes)
    return [{
        "id": text(it, f"{G}id"), "brand": text(it, f"{G}brand"), "material": text(it, f"{G}material"),
        "color": text(it, f"{G}color"), "size": text(it, f"{G}size"), "gtin": text(it, f"{G}gtin"),
        "shipping_weight": text(it, f"{G}shipping_weight"), "title": text(it, "title"),
        "description": text(it, "description"), "image": text(it, f"{G}image_link"),
        "price": text(it, f"{G}price"), "condition": text(it, f"{G}condition"),
        "availability": text(it, f"{G}availability"), "link": text(it, "link"),
    } for it in root.findall(".//item")]


def rows_from_csv(text_data):
    """CSV (e.g. Google Sheets export) → list of normalized row dicts, via header aliases."""
    reader = csv.reader(io.StringIO(text_data))
    try:
        header = next(reader)
    except StopIteration:
        return []
    colmap = {}
    for idx, h in enumerate(header):
        h = h.strip().lower()
        for key, aliases in CSV_ALIASES.items():
            if h in aliases:
                colmap[idx] = key
    rows = []
    for cells in reader:
        if not any((c or "").strip() for c in cells):
            continue
        rows.append({colmap[idx]: val for idx, val in enumerate(cells) if idx in colmap})
    return rows


def map_row(row, net_weights=None):
    """Map one normalized row (from XML or CSV) → PIP product buckets, or None to skip."""
    net_weights = net_weights or {}
    nonce = (row.get("id") or "").strip()
    if not nonce:
        return None

    # shipping_weight is GROSS (product + packaging). Packaging is logistics, not a physical
    # invariant, and a dealer may repackage — so it goes in the UNSIGNED offer, not invariant.
    shipping_g = parse_weight_g(row.get("shipping_weight") or "")
    price, currency = parse_price(row.get("price") or "")

    invariant = {"country_of_origin": COUNTRY_OF_ORIGIN}
    for key in ("gtin", "brand", "material", "color", "pattern", "size", "gender", "age_group"):
        v = (row.get(key) or "").strip()
        if v:
            invariant[key] = v
    # These are not Field Registry §3 fixed columns — they fall back to additionalProperty[]
    # on the dealer side (spec §6.6), same as any other unknown invariant key
    # (PipFeedReader::extractAdditional() already handles this automatically, and
    # ShopProducts::getFacets() picks up any additionalProperty key as a filter facet —
    # no dealer-side code change needed to make a new key filterable).
    for key in ("modification", "type", "fiber", "napped", "stretch"):
        v = (row.get(key) or "").strip()
        if v:
            invariant[key] = v
    net_g = net_weights.get(nonce)
    if not net_g:                                       # else NET weight from CSV column 'вага_г'
        try:
            wg = float((row.get("weight_g") or "").strip() or 0)
            net_g = wg if wg > 0 else None
        except ValueError:
            net_g = None
    if net_g:
        invariant["weight_g"] = net_g                  # NET product weight (signed, immutable)

    loc = {"inLanguage": "uk", "source": "manufacturer"}
    if (row.get("title") or "").strip():
        loc["name"] = row["title"].strip()
    if (row.get("description") or "").strip():
        loc["description"] = row["description"].strip()
    if (row.get("image") or "").strip():
        loc["images"] = [row["image"].strip()]
    kw = (row.get("keywords") or "").strip()
    if kw:
        loc["keywords"] = [k.strip() for k in kw.split(",") if k.strip()]   # SEO keywords (signed)
    if (row.get("category") or "").strip():
        loc["category"] = row["category"].strip()                           # breadcrumb path (signed)

    commerce = {"suggested_price": price, "price_currency": currency} if price is not None else {}

    avail = AVAILABILITY_MAP.get((row.get("availability") or "").strip().lower())
    if avail is None and str(row.get("qty") or "").strip():
        try:
            avail = "InStock" if int(row["qty"]) > 0 else "OutOfStock"
        except ValueError:
            avail = None
    offers = {
        "@type": "Offer",
        "itemCondition": (row.get("condition") or "").strip() or "new",
        "availability": avail or "InStock",
        "sku": nonce,
    }
    if price is not None:
        offers["price"] = price
        offers["priceCurrency"] = currency
    ship_g = shipping_g or net_g                        # shipping-weight hint (dealer may override for packaging)
    if ship_g:
        offers["shippingWeight"] = {"value": ship_g, "unitCode": "GRM"}
    if (row.get("link") or "").strip():
        offers["url"] = row["link"].strip()
    # Merchant presentation hints — UNSIGNED, dealer maps/overrides for its own Merchant account
    gpc = (row.get("google_category") or "").strip()
    if gpc:
        offers["google_product_category"] = gpc
    if (row.get("category") or "").strip():
        offers["product_type"] = row["category"].strip()

    return {"nonce": nonce, "invariant": invariant, "localized": {"uk": loc},
            "commerce": commerce, "offers": offers}


# ─── Sign one product, versioning it against its previous published record ────────
def _signed_data(rec: dict) -> dict:
    """The producer-SIGNED content that defines a version (invariant + localized + commerce).
    seq/vid/prev_hash/pid and transport fields are bookkeeping, not part of this."""
    return {k: rec[k] for k in ("invariant", "localized", "commerce") if k in rec}


def sign_product(prod, priv, pub_b64url, pub_hex, now, prev_by_pid=None):
    """
    Version a product against its PREVIOUS published record (per-PID hash chain, §23.5):
      - brand-new PID              → genesis: seq=1, prev_hash=GENESIS, vid=1
      - unchanged signed content   → keep the current version verbatim (no seq bump);
                                      only the UNSIGNED dealer `offers` may refresh
      - changed signed content     → new version: seq=prev_seq+1, prev_hash=prev feed_hash;
                                      vid bumps ONLY if `invariant` changed (§6.4/§12/I-052 —
                                      localized/commerce updates keep the same vid)
    Every distinct PID owns its OWN chain; the bundle carries each PID's CURRENT version.
    """
    pid  = derive_pid(pub_hex, prod["nonce"])
    prev = (prev_by_pid or {}).get(pid)
    status = "active"

    new_data = {
        "invariant": prod["invariant"],
        "localized": prod["localized"],
        **({"commerce": prod["commerce"]} if prod["commerce"] else {}),  # signed MSRP §6.4
    }

    if prev is not None:
        if _signed_data(prev) == new_data and prev.get("pip:status", "active") == status:
            # No change to SIGNED content → keep the current version untouched (same seq/sig/hash).
            record = dict(prev)
            if prod["offers"]:
                record["offers"] = prod["offers"]           # unsigned offer may refresh freely
            elif "offers" in record:
                del record["offers"]
            return record
        seq       = int(prev.get("pip:seq", 1)) + 1
        prev_hash = prev["pip:feed_hash"]
        vid       = int(prev.get("pip:vid", 1))
        if prev.get("invariant") != prod["invariant"]:      # physical change → new VID
            vid += 1
    else:
        seq, prev_hash, vid = 1, GENESIS_PREV_HASH, 1        # brand-new PID → genesis

    signed_payload = {
        # The key->domain binding must be INSIDE the signature: kept only in the
        # bundle header it is forgeable — repoint it and every signature still
        # verifies, so a verifier that trusts the header misattributes the whole
        # catalogue. But the binding does NOT need a field of its own here.
        # brand_owner_id IS a domain for this publisher, so by §8.2/I-054 it IS the
        # anchor, and emitting pip:anchor_domain alongside it is forbidden — the same
        # fact in two signed places is exactly the drift the rule prevents.
        "brand_owner_id":    BRAND_OWNER_ID,   # §9.1 MUST, §8.2 definition — signed
        "invariant":         prod["invariant"],
        "localized":         prod["localized"],
        **({"commerce": prod["commerce"]} if prod["commerce"] else {}),  # signed MSRP §6.4
        "pip:pid":           pid,
        "pip:prev_hash":     prev_hash,
        "pip:product_nonce": prod["nonce"],
        "pip:protocol_id":   PROTOCOL_ID,
        "pip:pubkey":        pub_b64url,
        "pip:seq":           seq,
        "pip:status":        status,
        "pip:vid":           vid,
    }

    canonical = canonical_json(signing_payload(signed_payload)).encode("utf-8")
    sig = priv.sign(canonical)

    record = dict(signed_payload)
    record["pip:roles"]     = ROLES
    record["pip:signature"] = "base64url:" + base64.urlsafe_b64encode(sig).decode().rstrip("=")
    record["pip:signed_at"] = now
    record["pip:feed_url"]  = PUBLISH_FEED_URL
    record["pip:feed_hash"] = compute_feed_hash(record)   # over the SAME bytes that were signed
    if prod["offers"]:
        record["offers"]    = prod["offers"]              # dealer offer — UNSIGNED §6.3/§10
    return record


# ─── Webhook push (spec §13 "Рівень 3" — nudge only, dealer still re-fetches+re-verifies) ────
def send_webhook(url, changed_pids, priv, pub_b64url, now):
    """
    POST a signed nudge to a dealer's api/pip-webhook.php so it re-checks sooner than the
    1h cron TTL (spec §11). Carries ONLY {pid, feed_hash} pairs — never product data; the
    dealer always re-fetches PUBLISH_FEED_URL and re-verifies before writing anything
    (see core/PipFeedReader.php / cron/pip-poll.php on the dealer side).
    """
    payload = {
        "pip:owner_pubkey": pub_b64url,
        "pip:anchor_domain": ANCHOR_DOMAIN,
        "pip:sent_at": now,
        "changed": changed_pids,   # [{"pid": ..., "feed_hash": ...}, ...]
    }
    canonical = canonical_json(payload).encode("utf-8")
    sig = priv.sign(canonical)
    payload["pip:signature"] = "base64url:" + base64.urlsafe_b64encode(sig).decode().rstrip("=")

    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "Content-Type": "application/json", "User-Agent": "PIP-FloksiPet-build/2.2",
    })
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            print(f"📣 Webhook {url} → HTTP {r.status}: {r.read().decode('utf-8', 'replace')}")
    except urllib.error.HTTPError as e:
        print(f"⚠️  Webhook {url} → HTTP {e.code}: {e.read().decode('utf-8', 'replace')}")
    except Exception as e:
        print(f"⚠️  Webhook {url} failed: {e}")


def load_previous_records(out_path):
    """{pid: record} from the previous index.json — lets sign_product continue each PID's chain."""
    prev = {}
    if os.path.exists(out_path):
        try:
            with open(out_path, encoding="utf-8") as f:
                old = json.load(f)
            for rec in old.get("pip:feeds", []):
                if "pip:pid" in rec:
                    prev[rec["pip:pid"]] = rec
        except (json.JSONDecodeError, OSError):
            pass
    return prev


def diff_changed_pids(old_out_path, new_records):
    """Compare against the previously written index.json (if any) → PIDs whose feed_hash
    changed (new, updated, or previously-absent). Nothing to compare → treat all as changed
    (first publish)."""
    old_hashes = {}
    if os.path.exists(old_out_path):
        try:
            with open(old_out_path, encoding="utf-8") as f:
                old = json.load(f)
            for rec in old.get("pip:feeds", []):
                if "pip:pid" in rec:
                    old_hashes[rec["pip:pid"]] = rec.get("pip:feed_hash")
        except (json.JSONDecodeError, OSError):
            pass

    changed = []
    for rec in new_records:
        pid = rec.get("pip:pid")
        if pid is None:
            continue
        if old_hashes.get(pid) != rec.get("pip:feed_hash"):
            changed.append({"pid": pid, "feed_hash": rec.get("pip:feed_hash")})
    return changed


# ─── Main ────────────────────────────────────────────────────────────────────────
def load_source(source: str) -> bytes:
    if os.path.exists(source):
        return open(source, "rb").read()
    print(f"🌐 Fetching {source} ...")
    req = urllib.request.Request(source, headers={"User-Agent": "PIP-FloksiPet-build/2.2"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def load_net_weights(path):
    """Optional CSV 'sku,grams' of NET product weights → {sku: grams}. Lines starting with # ignored."""
    if not path:
        return {}
    out = {}
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        sku, _, grams = line.partition(",")
        try:
            g = int(round(float(grams)))
            if g > 0:
                out[sku.strip()] = g
        except ValueError:
            pass
    return out


def main():
    ap = argparse.ArgumentParser(description="FloksiPet PIP feed builder")
    ap.add_argument("--source", default=FEED_URL_DEFAULT, help="feed URL or local XML file")
    ap.add_argument("--key", default=os.path.join(HERE, "keys", "private.key"))
    ap.add_argument("--out", default=os.path.join(HERE, ".well-known", "pip", "index.json"))
    ap.add_argument("--limit", type=int, default=0, help="only first N products (0 = all)")
    ap.add_argument("--net-weights", help="optional CSV 'sku,grams' of NET product weights "
                                          "→ signed invariant.weight_g")
    ap.add_argument("--webhook", action="append", default=[],
                     help="dealer api/pip-webhook.php URL to nudge after a successful write "
                          "(repeatable for multiple dealers)")
    args = ap.parse_args()

    priv, pub_b64url, pub_hex = load_private_key(args.key)
    print(f"🔑 Signing key public part: {pub_b64url}")

    net_weights = load_net_weights(args.net_weights)
    raw = load_source(args.source)
    is_csv = args.source.lower().endswith(".csv") or raw.lstrip()[:1] != b"<"
    rows = rows_from_csv(raw.decode("utf-8")) if is_csv else rows_from_xml(raw)
    print(f"📦 {len(rows)} rows ({'CSV' if is_csv else 'XML'})"
          + (f"; {len(net_weights)} net weights supplied" if net_weights else ""))
    if args.limit:
        rows = rows[: args.limit]

    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    prev_by_pid = load_previous_records(args.out)   # read BEFORE we overwrite it → version continuation
    if prev_by_pid:
        print(f"↻ {len(prev_by_pid)} previously published PID(s) loaded — changed ones get a new seq")
    records, skipped = [], 0
    for row in rows:
        prod = map_row(row, net_weights)
        if prod is None:
            skipped += 1   # only skip rows with no id (no nonce)
            continue
        records.append(sign_product(prod, priv, pub_b64url, pub_hex, now, prev_by_pid))

    bundle = {
        "pip:feed_version": "2.2",
        "pip:feed_type":    "bundle",
        "pip:owner_pubkey": pub_b64url,
        "pip:protocol_id":  PROTOCOL_ID,
        "pip:roles":        ROLES,
        "pip:anchor_domain": ANCHOR_DOMAIN,
        "pip:generated_at": now,
        "pip:feeds":        records,
    }

    # Diff against the PREVIOUS index.json before overwriting it — this is the only place
    # that still has both versions on hand to tell what actually changed.
    changed_pids = diff_changed_pids(args.out, records)

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(bundle, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"✅ Wrote {len(records)} signed products to {args.out}"
          + (f"  ({skipped} skipped: no g:id)" if skipped else ""))
    if records:
        print(f"   e.g. {records[0]['pip:pid']} ← nonce {records[0]['pip:product_nonce']!r}")
    print(f"   Verify:  python3 {os.path.relpath(os.path.join(HERE, 'verify.py'))}")

    if args.webhook:
        if not changed_pids:
            print("📣 No changed PIDs vs. previous index.json — skipping webhook(s)")
        else:
            print(f"📣 {len(changed_pids)} changed PID(s) — nudging {len(args.webhook)} dealer webhook(s)")
            for url in args.webhook:
                send_webhook(url, changed_pids, priv, pub_b64url, now)


if __name__ == "__main__":
    main()
