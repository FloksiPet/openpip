#!/usr/bin/env python3
"""
resign-brand-owner-id.py — one-off migration: emit brand_owner_id, drop pip:anchor_domain.

Why
---
Two separate defects, one re-signing:

1. §9.1 lists `brand_owner_id` as a MUST, but nothing enforced it: it was absent from
   the schema's `required` AND from its `properties`, the validator never mentioned it,
   and so it was missing from every published feed. With it absent, nothing in a feed
   names its owner — which is also why nothing could locate the DNS TXT record.

2. `pip:anchor_domain` was added to answer "which domain do I query", but it duplicates
   `brand_owner_id` whenever that value is a domain, and §8.2/I-031/App. B leave no case
   where the two legitimately differ (one key belongs to exactly one brand_owner_id, and
   Challenge/Transfer change both together). I-054 therefore makes the anchor domain
   *be* `brand_owner_id` when that is a domain, and forbids sending both.

For this publisher `brand_owner_id` is `floksipet.com` — a domain — so the anchor is
already there and `pip:anchor_domain` MUST NOT be emitted alongside it.

What this does
--------------
Republishes each ALREADY PUBLISHED feed as a new version of itself. It does NOT rebuild
from the source catalogue, so nothing changes except the two intended fields:

    brand_owner_id     added to the signed payload   (§9.1, §8.2)
    pip:anchor_domain  removed from the signed payload (I-054)
    pip:seq            +1                            (a new publication, §12)
    pip:prev_hash      = the previous feed_hash       (the chain continues, §23.5)
    pip:vid            unchanged                      (no physical data changed)

Unsigned fields (roles, feed_url, offers) are carried over untouched. Both the bundle
and the per-PID files are rewritten from the SAME re-signed records, so they cannot drift.

`index.json` is left alone on purpose: it is a §34 discovery_index over a PID list, and
no PID changes here.

Usage
-----
    python3 resign-brand-owner-id.py                 # dry run — verifies, writes nothing
    python3 resign-brand-owner-id.py --write         # rewrite bundle.json + <PID>.json
"""
from __future__ import annotations

import argparse
import base64
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "reference" / "python"))

from pip_core import canonical_json, compute_feed_hash, derive_pid, signing_payload  # noqa: E402

try:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey,
        Ed25519PublicKey,
    )
    from cryptography.exceptions import InvalidSignature
except ImportError:
    sys.exit("needs: pip install cryptography")

WK = HERE / ".well-known" / "pip"
BUNDLE = WK / "bundle.json"
KEYFILE = HERE / "pip" / "keys" / "private.key"

BRAND_OWNER_ID = "floksipet.com"


def is_domain(boi: str) -> bool:
    """§8.2 normative test: ':' → registry code/URL/IPv6; no '.' → handle."""
    return ":" not in boi and "." in boi


def b64u_decode(s: str) -> bytes:
    s = s.split("base64url:")[-1]
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def b64u(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def load_key() -> Ed25519PrivateKey:
    raw = KEYFILE.read_text().strip()
    data = bytes.fromhex(raw) if len(raw) == 64 else b64u_decode(raw)
    return Ed25519PrivateKey.from_private_bytes(data)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="rewrite files (default: dry run)")
    args = ap.parse_args()

    if not is_domain(BRAND_OWNER_ID):
        return print(f"{BRAND_OWNER_ID!r} is not a domain — this migration assumes it is") or 1

    bundle = json.loads(BUNDLE.read_text(encoding="utf-8"))
    priv = load_key()
    pub_raw = priv.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )
    pub_b64 = "base64url:" + b64u(pub_raw)
    if pub_b64 != bundle["pip:owner_pubkey"]:
        return print(f"KEY MISMATCH\n  key file: {pub_b64}\n  bundle:   {bundle['pip:owner_pubkey']}") or 1

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out, skipped = [], 0

    for rec in bundle["pip:feeds"]:
        if rec.get("brand_owner_id") == BRAND_OWNER_ID and "pip:anchor_domain" not in rec:
            out.append(rec)
            skipped += 1
            continue

        signed = signing_payload(rec)                     # what was signed last time
        signed["brand_owner_id"] = BRAND_OWNER_ID         # §9.1 MUST
        signed.pop("pip:anchor_domain", None)             # I-054 — brand_owner_id IS the anchor
        signed["pip:prev_hash"] = rec["pip:feed_hash"]    # chain to the previous version
        signed["pip:seq"] = int(rec.get("pip:seq", 1)) + 1
        # pip:vid untouched — no physical data changed (§12)

        sig = priv.sign(canonical_json(signed).encode("utf-8"))

        new = dict(signed)
        for k in ("pip:roles", "pip:feed_url", "offers"):  # unsigned, carried over
            if k in rec:
                new[k] = rec[k]
        new["pip:signature"] = "base64url:" + b64u(sig)
        new["pip:signed_at"] = now
        new["pip:feed_hash"] = compute_feed_hash(new)
        out.append(new)

    bundle["pip:feeds"] = out
    bundle["pip:generated_at"] = now
    # I-058: the header is advisory. anchor_domain there duplicated a fact that now lives
    # in every signed feed as brand_owner_id, so it goes rather than lingering as a
    # value a careless verifier might trust.
    bundle.pop("pip:anchor_domain", None)

    # ── verify every feed before writing anything ───────────────────────────
    pk = Ed25519PublicKey.from_public_bytes(pub_raw)
    ok_pid = ok_sig = ok_hash = ok_boi = ok_noanchor = 0
    problems: list[str] = []
    for rec in out:
        pid = rec["pip:pid"]
        if derive_pid(b64u_decode(rec["pip:pubkey"]).hex(), rec["pip:product_nonce"]) == pid:
            ok_pid += 1
        else:
            problems.append(f"{pid}: PID derivation")
        sp = signing_payload(rec)
        try:
            pk.verify(b64u_decode(rec["pip:signature"]), canonical_json(sp).encode())
            ok_sig += 1
        except InvalidSignature:
            problems.append(f"{pid}: signature")
        if compute_feed_hash(rec) == rec["pip:feed_hash"]:
            ok_hash += 1
        else:
            problems.append(f"{pid}: feed_hash")
        if sp.get("brand_owner_id") == BRAND_OWNER_ID:
            ok_boi += 1
        else:
            problems.append(f"{pid}: brand_owner_id not signed")
        if "pip:anchor_domain" not in rec:
            ok_noanchor += 1
        else:
            problems.append(f"{pid}: pip:anchor_domain still present (I-054)")

    n = len(out)
    print(f"brand_owner_id        : {BRAND_OWNER_ID}  (is_domain → it IS the anchor, §18.3)")
    print(f"feeds                 : {n}   (already migrated: {skipped})")
    print(f"PID derivation        : {ok_pid}/{n}")
    print(f"Ed25519 signature     : {ok_sig}/{n}")
    print(f"feed_hash             : {ok_hash}/{n}")
    print(f"brand_owner_id SIGNED : {ok_boi}/{n}")
    print(f"no pip:anchor_domain  : {ok_noanchor}/{n}")
    if problems:
        print(f"\nPROBLEMS ({len(problems)}):")
        for p in problems[:10]:
            print("   ", p)
        return 1

    if not args.write:
        print("\ndry run — nothing written. Re-run with --write.")
        return 0

    BUNDLE.write_text(json.dumps(bundle, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    written = 1
    for rec in out:                       # same records → bundle and per-PID cannot drift
        (WK / f"{rec['pip:pid']}.json").write_text(
            json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        written += 1
    print(f"\nwritten: {written} file(s) under {WK.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
