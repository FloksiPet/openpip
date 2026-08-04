#!/usr/bin/env python3
"""
split-bundle.py — publish one file per product plus a small signed pointer index.

Why
---
Spec §33 already recommends this: "Variant A for < 10 PIDs. Variant B + A for
> 10 PIDs. Variant C only for batch upload/sync." Variant C is the bundle. The
pilot published a bundle at the path reserved for the index, and that single
deviation caused three separate problems at once:

  * §34 collision — the crawler is told index.json is a discovery index (I-050),
    but found a bundle
  * the §22 512 KB fetch limit — a real catalogue is 1.9 MB, four times over
  * mixing — I-051 forbids foreign keys in a bundle, so aggregation was blocked

Publishing per product fixes all three and makes subscription dramatically
cheaper. §13 Level 1 ("ETag polling, zero load") cannot work against a bundle:
one product changing invalidates the ETag of the whole file. Per file it works
as designed, and the pointer index carries feed_hash per PID, so ONE small
request tells a dealer what changed across the entire catalogue.

Measured on this catalogue (661 products), a dealer tracking 3 of them and
polling hourly transfers ~46.6 MB/day against the bundle and ~312 KB/day
against the index — and near zero once ETags start returning 304.

No re-signing
-------------
Splitting needs no private key for the product feeds: each feed is already
signed independently (I-049), and pip:feed_url is in SIGNING_EXCLUDED, so
repointing it at the product's own file changes nothing that was signed. The
key is used only to sign the index itself (I-051).

Output
------
    .well-known/pip/index.json      signed pointer index  (§34)
    .well-known/pip/{pid}.json      one signed feed per product  (§33 Variant A)
    .well-known/pip/bundle.json     the whole catalogue, for bulk sync (§33 C)

Usage
-----
    python3 split-bundle.py            # dry run
    python3 split-bundle.py --write
"""
from __future__ import annotations

import argparse
import base64
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "reference" / "python"))

from pip_core import canonical_json, compute_feed_hash, signing_payload  # noqa: E402

try:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey,
        Ed25519PublicKey,
    )
    from cryptography.exceptions import InvalidSignature
except ImportError:
    sys.exit("needs: pip install cryptography")

WELLKNOWN = HERE / ".well-known" / "pip"
# The catalogue is bundle.json (§33 Variant C). Historically it sat at index.json, and
# this script is what moved it — so reading index.json meant the script could not be run
# twice: after the first pass that path holds a §34 discovery_index with no feeds in it.
SOURCE = WELLKNOWN / "bundle.json"
if not SOURCE.exists():
    SOURCE = WELLKNOWN / "index.json"
KEYFILE = HERE / "pip" / "keys" / "private.key"
BASE_URL = "https://floksipet.com/.well-known/pip/"


def b64u_decode(s: str) -> bytes:
    s = s.split("base64url:")[-1]
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def b64u(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def anchor_domain_of(bundle: dict) -> str:
    """Anchor domain per §18.3, taken from the SIGNED part of the first feed.

    brand_owner_id when that value is a domain (§8.2 is_domain), else
    pip:anchor_domain (I-054). Never the unsigned header (I-055, I-058).
    """
    for feed in bundle.get("pip:feeds", []):
        boi = str(feed.get("brand_owner_id", ""))
        if ":" not in boi and "." in boi:
            return boi
        if feed.get("pip:anchor_domain"):
            return str(feed["pip:anchor_domain"])
    return ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="write files (default: dry run)")
    args = ap.parse_args()

    bundle = json.loads(SOURCE.read_text(encoding="utf-8"))
    feeds = bundle["pip:feeds"]
    if not feeds:
        return print("bundle is empty") or 1

    raw = KEYFILE.read_text().strip()
    priv = Ed25519PrivateKey.from_private_bytes(
        bytes.fromhex(raw) if len(raw) == 64 else b64u_decode(raw)
    )
    pub_raw = priv.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )
    owner = "base64url:" + b64u(pub_raw)
    if owner != bundle["pip:owner_pubkey"]:
        return print("KEY MISMATCH — refusing to sign an index for a bundle it does not own") or 1

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # ── one file per product ────────────────────────────────────────────────
    # pip:feed_url is unsigned (SIGNING_EXCLUDED), so repointing it at the
    # product's own file leaves every signature intact.
    per_product: dict[str, dict] = {}
    for feed in feeds:
        pid = feed["pip:pid"]
        one = dict(feed)
        one["pip:feed_url"] = f"{BASE_URL}{pid}.json"
        per_product[pid] = one

    # ── signed pointer index (§34) ──────────────────────────────────────────
    # feed_hash per PID is what makes one small request enough to detect change
    # across the whole catalogue. §34 lists bare PID strings; carrying the hash
    # is the extension PRC-0004 proposes.
    index = {
        "pip:feed_type": "discovery_index",
        "pip:domain": anchor_domain_of(bundle),   # §18.3 — from the SIGNED part
        "pip:pubkey": owner,
        "pip:protocol_id": bundle["pip:protocol_id"],
        "pip:feed_base_url": BASE_URL,
        "pip:index_updated": now,
        "pip:bundle_url": f"{BASE_URL}bundle.json",
        "pip:pids": [
            {"pid": p, "feed_hash": f["pip:feed_hash"], "seq": f["pip:seq"], "status": f["pip:status"]}
            for p, f in per_product.items()
        ],
    }
    index["pip:signature"] = "base64url:" + b64u(
        priv.sign(canonical_json(index).encode("utf-8"))
    )

    # ── verification before anything is written ─────────────────────────────
    pk = Ed25519PublicKey.from_public_bytes(pub_raw)
    ok = 0
    problems: list[str] = []
    for pid, f in per_product.items():
        try:
            pk.verify(b64u_decode(f["pip:signature"]), canonical_json(signing_payload(f)).encode())
        except InvalidSignature:
            problems.append(f"{pid}: signature broke during split")
            continue
        if compute_feed_hash(f) != f["pip:feed_hash"]:
            problems.append(f"{pid}: feed_hash mismatch")
            continue
        ok += 1
    idx_check = dict(index)
    sig = idx_check.pop("pip:signature")
    try:
        pk.verify(b64u_decode(sig), canonical_json(idx_check).encode())
        idx_ok = True
    except InvalidSignature:
        idx_ok = False
        problems.append("index signature invalid")

    n = len(per_product)
    sizes = [len(json.dumps(f, ensure_ascii=False).encode()) for f in per_product.values()]
    idx_size = len(json.dumps(index, ensure_ascii=False).encode())
    bundle_size = len(json.dumps(bundle, ensure_ascii=False).encode())

    print(f"products              : {n}")
    print(f"signatures still valid: {ok}/{n}   (nothing was re-signed)")
    print(f"index signature       : {'valid' if idx_ok else 'INVALID'}")
    print(f"per-product file      : avg {sum(sizes)//n:,} b   max {max(sizes):,} b")
    print(f"index.json            : {idx_size:,} b   ({idx_size/bundle_size*100:.1f}% of the bundle)")
    print(f"bundle.json           : {bundle_size:,} b   (kept for bulk sync)")
    if problems:
        print(f"\nPROBLEMS ({len(problems)}):")
        for p in problems[:10]:
            print("   ", p)
        return 1
    if not args.write:
        print("\ndry run — nothing written. Re-run with --write.")
        return 0

    # Explicit destinations. Earlier this wrote the index back to SOURCE, which was
    # safe only while SOURCE was index.json; once the catalogue moved to bundle.json
    # that same line would have overwritten the catalogue with its own index.
    bundle_out = WELLKNOWN / "bundle.json"
    index_out = WELLKNOWN / "index.json"
    if SOURCE.resolve() != bundle_out.resolve():
        shutil.copy2(SOURCE, bundle_out)
    for pid, f in per_product.items():
        (WELLKNOWN / f"{pid}.json").write_text(
            json.dumps(f, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    index_out.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"\nwritten to {WELLKNOWN.relative_to(REPO)}/")
    print(f"  index.json    {index_out.stat().st_size:,} b   (pointer index)")
    print(f"  bundle.json   {bundle_out.stat().st_size:,} b")
    print(f"  {n} product files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
