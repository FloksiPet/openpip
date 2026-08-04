#!/usr/bin/env python3
"""
resign-anchor-domain.py — one-off migration: move pip:anchor_domain into the signature.

Why
---
The key -> domain binding used to live only in the bundle header, outside every
signature. Changing it there breaks nothing: all signatures still verify, so a
verifier that trusts the header will attribute the entire catalogue to whatever
domain an attacker puts in a copy of the file. Integrity was never at risk —
no signed field can be altered — but *attribution* was forgeable.

PRC-0003 moves the field inside the signed payload. `signing_payload()` does not
exclude it, so no cryptographic change is needed: the field simply has to be in
the record before signing.

What this does
--------------
Takes the ALREADY PUBLISHED bundle and republishes each feed as a new version
of itself. It does NOT rebuild from the source catalogue, so nothing changes
except the one intended field:

    pip:anchor_domain  added to the signed payload
    pip:seq            +1                       (a new publication, §12)
    pip:prev_hash      = the previous feed_hash  (the chain continues, §23.5)
    pip:vid            unchanged                 (no physical data changed)

Unsigned fields (roles, feed_url, offers) are carried over untouched.

Usage
-----
    python3 resign-anchor-domain.py                 # dry run — shows what changes
    python3 resign-anchor-domain.py --write         # rewrite index.json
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

BUNDLE = HERE / ".well-known" / "pip" / "index.json"
KEYFILE = HERE / "pip" / "keys" / "private.key"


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
    ap.add_argument("--write", action="store_true", help="rewrite index.json (default: dry run)")
    args = ap.parse_args()

    bundle = json.loads(BUNDLE.read_text(encoding="utf-8"))
    anchor = bundle.get("pip:anchor_domain")
    if not anchor:
        return print("bundle has no pip:anchor_domain — nothing to migrate") or 1

    priv = load_key()
    pub_raw = priv.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )
    pub_b64 = "base64url:" + b64u(pub_raw)
    if pub_b64 != bundle["pip:owner_pubkey"]:
        return print(f"KEY MISMATCH\n  key file: {pub_b64}\n  bundle:   {bundle['pip:owner_pubkey']}") or 1

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    feeds = bundle["pip:feeds"]
    out, skipped = [], 0

    for rec in feeds:
        if rec.get("pip:anchor_domain") == anchor:
            out.append(rec)
            skipped += 1
            continue

        signed = signing_payload(rec)                     # what was signed last time
        signed["pip:anchor_domain"] = anchor              # the one intended change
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

    # ── verify every feed before writing anything ───────────────────────────
    pk = Ed25519PublicKey.from_public_bytes(pub_raw)
    ok_pid = ok_sig = ok_hash = ok_anchor = 0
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
        if sp.get("pip:anchor_domain") == anchor:
            ok_anchor += 1
        else:
            problems.append(f"{pid}: anchor_domain not signed")

    n = len(out)
    print(f"anchor domain      : {anchor}")
    print(f"feeds              : {n}   (already migrated: {skipped})")
    print(f"PID derivation     : {ok_pid}/{n}")
    print(f"Ed25519 signature  : {ok_sig}/{n}")
    print(f"feed_hash          : {ok_hash}/{n}")
    print(f"anchor_domain SIGNED: {ok_anchor}/{n}")
    if problems:
        print(f"\nPROBLEMS ({len(problems)}):")
        for p in problems[:10]:
            print("   ", p)
        return 1

    if not args.write:
        print("\ndry run — nothing written. Re-run with --write.")
        return 0

    BUNDLE.write_text(json.dumps(bundle, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nwritten: {BUNDLE.relative_to(REPO)}  ({BUNDLE.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
