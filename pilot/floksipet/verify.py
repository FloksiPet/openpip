#!/usr/bin/env python3
"""
verify.py — verify FloksiPet's signed PIP bundle (the dealer's check / the test)
================================================================================

This is exactly what a dealer (e.g. PForm) runs after pulling FloksiPet's feed,
before trusting/reselling it. It needs ONLY the PUBLIC key (embedded in the feed) —
never the private key.

For every product in .well-known/pip/index.json it checks:
  1. PID            — derive_pid(pubkey, nonce) == pip:pid
  2. signature      — Ed25519 over canonical_json(signing_payload) verifies
  3. feed_hash      — recomputed == pip:feed_hash
  4. version chain  — seq≥1; genesis(seq=1)→prev_hash=GENESIS; seq>1→prev_hash=sha256:<64hex>; protocol_id

Exit code 0 = all valid, 1 = at least one failure.

Usage:
  python3 verify.py                  # verify ./.well-known/pip/index.json
  python3 verify.py --feed PATH

Requires: pip install cryptography
"""

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "reference", "python"))

from pip_core import (  # noqa: E402
    derive_pid, canonical_json, compute_feed_hash, signing_payload,
    pubkey_to_hex, GENESIS_PREV_HASH, PROTOCOL_ID,
)

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey  # noqa: E402
from cryptography.exceptions import InvalidSignature  # noqa: E402
import base64  # noqa: E402


def b64u_decode(s: str) -> bytes:
    s = s.replace("base64url:", "")
    return base64.urlsafe_b64decode(s + "=" * ((4 - len(s) % 4) % 4))


def verify_record(rec: dict) -> list[str]:
    """Return list of error strings for one product. Empty = valid."""
    errors = []
    pubkey, nonce, pid = rec.get("pip:pubkey", ""), rec.get("pip:product_nonce", ""), rec.get("pip:pid", "")

    # 1. PID
    if derive_pid(pubkey, nonce) != pid:
        errors.append("PID does not match derive_pid(pubkey, nonce)")

    # 2. Signature (Ed25519 over canonical_json of the signing payload)
    canonical = canonical_json(signing_payload(rec)).encode("utf-8")
    try:
        pub = Ed25519PublicKey.from_public_bytes(bytes.fromhex(pubkey_to_hex(pubkey)))
        pub.verify(b64u_decode(rec.get("pip:signature", "")), canonical)
    except (InvalidSignature, ValueError, Exception) as e:  # noqa: BLE001
        errors.append(f"signature invalid ({type(e).__name__})")

    # 3. feed_hash
    if compute_feed_hash(rec) != rec.get("pip:feed_hash"):
        errors.append("feed_hash mismatch")

    # 4. version chain: genesis (seq=1) OR a well-formed seq>1 link.
    #    Full chain linkage (seq>1 prev_hash == previous version's feed_hash) needs the history;
    #    a single bundle snapshot carries only each PID's CURRENT version, so here we check format.
    seq = rec.get("pip:seq")
    prev_hash = rec.get("pip:prev_hash", "")
    valid_hash = (isinstance(prev_hash, str) and prev_hash.startswith("sha256:")
                  and len(prev_hash) == 71 and all(c in "0123456789abcdef" for c in prev_hash[7:]))
    if not isinstance(seq, int) or seq < 1:
        errors.append(f"pip:seq must be a positive int, got {seq!r}")
    elif seq == 1 and prev_hash != GENESIS_PREV_HASH:
        errors.append("genesis (pip:seq=1) must have pip:prev_hash = GENESIS")
    elif seq > 1 and not valid_hash:
        errors.append(f"pip:seq>1 requires pip:prev_hash = sha256:<64hex>, got {prev_hash!r}")
    if rec.get("pip:protocol_id") != PROTOCOL_ID:
        errors.append(f"wrong pip:protocol_id: {rec.get('pip:protocol_id')!r}")

    return errors


def main():
    ap = argparse.ArgumentParser(description="Verify FloksiPet PIP bundle")
    # The catalogue lives in bundle.json (§33 Variant C). index.json is a §34
    # discovery_index — a list of PID strings with no feeds in it — so pointing here
    # at index.json silently verified nothing at all. Older layouts did put the
    # bundle at index.json, so fall back to it rather than fail on a historic tree.
    default_feed = os.path.join(HERE, ".well-known", "pip", "bundle.json")
    if not os.path.exists(default_feed):
        default_feed = os.path.join(HERE, ".well-known", "pip", "index.json")
    ap.add_argument("--feed", default=default_feed)
    args = ap.parse_args()

    if not os.path.exists(args.feed):
        print(f"❌ Feed not found: {args.feed}  (run build.py first)")
        sys.exit(2)

    bundle = json.load(open(args.feed, encoding="utf-8"))
    if bundle.get("pip:protocol_id") != PROTOCOL_ID:
        print(f"❌ Bundle pip:protocol_id is wrong: {bundle.get('pip:protocol_id')!r}")
        sys.exit(1)

    feeds = bundle.get("pip:feeds") or bundle.get("products") or []
    if not feeds:
        # Verifying nothing is not a pass. Reporting "ALL 0 products verified" as
        # success is how a broken path hides for months.
        print(f"❌ No feeds in {os.path.relpath(args.feed)} "
              f"(pip:feed_type={bundle.get('pip:feed_type')!r}). "
              f"A §34 discovery_index holds PID strings, not signed feeds — "
              f"point --feed at the bundle.")
        sys.exit(2)
    print(f"🔍 Verifying {len(feeds)} products in {os.path.relpath(args.feed)}\n")

    failures = 0
    for i, rec in enumerate(feeds):
        errs = verify_record(rec)
        pid = rec.get("pip:pid", "?")
        if errs:
            failures += 1
            print(f"  ❌ [{i}] {pid}  ← {rec.get('pip:product_nonce')}")
            for e in errs:
                print(f"        • {e}")
        else:
            print(f"  ✅ [{i}] {pid}  PID·sig·feed_hash·genesis OK  ({rec.get('pip:product_nonce')})")

    print(f"\n{'─' * 60}")
    if failures:
        print(f"  ❌ {failures}/{len(feeds)} products FAILED verification")
        sys.exit(1)
    print(f"  ✅ ALL {len(feeds)} products verified — feed is authentic & untampered")
    sys.exit(0)


if __name__ == "__main__":
    main()
