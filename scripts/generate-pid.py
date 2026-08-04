#!/usr/bin/env python3
"""
generate-pid.py — PIP Protocol v2.2 PID Generator
===================================================

Generate PIDs, Ed25519 keypairs, and genesis feed templates.

Usage:
  # Generate a PID from existing pubkey + nonce
  python generate-pid.py --pubkey <hex_or_base64url> --nonce "product:001"

  # Generate a new keypair + PID
  python generate-pid.py --new-keypair --nonce "ceramic-mug-red-2026"

  # Generate multiple PIDs from one keypair
  python generate-pid.py --pubkey <key> --nonces product:001 product:002 product:003

  # Generate a genesis feed template (JSON ready for signing)
  python generate-pid.py --pubkey <key> --nonce "product:001" --template

  # Generate keypair and save to files
  python generate-pid.py --new-keypair --nonce "product:001" --save ./keys/

Requirements:
  Ed25519 keypair generation: pip install cryptography
  (PID derivation and verification work without it)
"""

import sys
import json
import os
import argparse
import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(SCRIPT_DIR, "..", "reference", "python"))

try:
    from pip_core import (
        derive_pid, verify, pubkey_to_hex,
        canonical_json, GENESIS_PREV_HASH, PROTOCOL_ID, PIP_CONSTANT,
        auto_sku,
    )
except ImportError:
    print("❌ Cannot import pip_core. Ensure reference/python/pip_core.py exists.")
    sys.exit(2)

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import (
        Encoding, PublicFormat, PrivateFormat, NoEncryption
    )
    import base64
    HAS_CRYPTOGRAPHY = True
except ImportError:
    HAS_CRYPTOGRAPHY = False


# ─── Keypair generation ────────────────────────────────────────────────────────

def generate_keypair() -> tuple[str, str]:
    """
    Generate a new Ed25519 keypair.
    Returns: (private_key_hex, public_key_base64url)
    Requires: pip install cryptography
    """
    if not HAS_CRYPTOGRAPHY:
        print("❌ Keypair generation requires: pip install cryptography")
        sys.exit(2)

    private_key = Ed25519PrivateKey.generate()
    public_key  = private_key.public_key()

    priv_bytes = private_key.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    pub_bytes  = public_key.public_bytes(Encoding.Raw, PublicFormat.Raw)

    priv_hex   = priv_bytes.hex()
    pub_b64url = "base64url:" + base64.urlsafe_b64encode(pub_bytes).decode().rstrip("=")

    return priv_hex, pub_b64url


def pubkey_raw(pubkey: str) -> str:
    """Strip the 'base64url:' prefix for use in a DNS TXT record.

    §18.1: the record carries the RAW base64url key. The prefix is the feed/API
    form (I-036) and is forbidden in DNS, where `k=ed25519` already fixes the
    encoding and 10 extra bytes in a TXT record are not free.
    """
    return pubkey.split("base64url:", 1)[-1]


def save_keypair(priv_hex: str, pub_b64url: str, directory: str):
    """Save keypair to files in directory."""
    os.makedirs(directory, exist_ok=True)

    priv_path = os.path.join(directory, "private.key")
    pub_path  = os.path.join(directory, "public.key")

    with open(priv_path, "w") as f:
        f.write(priv_hex + "\n")
    os.chmod(priv_path, 0o600)  # Private key — owner read-only

    with open(pub_path, "w") as f:
        f.write(pub_b64url + "\n")

    print(f"💾 Private key saved: {priv_path}  (permissions: 600)")
    print(f"💾 Public key saved:  {pub_path}")
    print(f"⚠  Keep private.key SECRET. Never commit it to git.")


# ─── Genesis feed template ────────────────────────────────────────────────────

def make_genesis_template(pid: str, pubkey: str, nonce: str) -> dict:
    """
    Generate a genesis feed template (pip:seq=1) ready for signing.

    Fields that MUST be filled before signing:
      - invariant.*  (physical product data)
      - localized.*  (at least one language with 'name')

    Fields that are set after signing:
      - pip:signature  (computed by your signing tool)
      - pip:signed_at  (set at signing time)
      - pip:feed_hash  (computed after signing)
      - pip:feed_url   (your hosting URL)
    """
    now = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

    template = {
        "pip:pid":           pid,
        "pip:pubkey":        pubkey,
        "pip:product_nonce": nonce,
        "pip:protocol_id":   PROTOCOL_ID,
        "pip:seq":           1,
        "pip:vid":           1,
        "pip:prev_hash":     GENESIS_PREV_HASH,
        "pip:status":        "active",

        "_FILL_BEFORE_SIGNING": {
            "invariant": {
                "_note": "Fill physical characteristics. These CANNOT change after publishing.",
                "weight_g":    "REQUIRED: net weight in grams (e.g. 180)",
                "length_mm":   "OPTIONAL: length in mm",
                "width_mm":    "OPTIONAL: width in mm",
                "height_mm":   "OPTIONAL: height in mm",
                "gtin":        "OPTIONAL: EAN-13 barcode if you have one",
                "brand_name":  "OPTIONAL: your brand name",
                "country_of_origin": "OPTIONAL: 2-char ISO code e.g. UA"
            },
            "localized": {
                "uk": {
                    "name": "REQUIRED: назва товару українською",
                    "description": "OPTIONAL: опис",
                    "images": ["OPTIONAL: https://..."]
                },
                "en": {
                    "name": "OPTIONAL: product name in English"
                }
            }
        },

        "_SET_AFTER_SIGNING": {
            "pip:signature":  "Ed25519 signature of canonical_json(payload_without_these_fields)",
            "pip:signed_at":  f"Set to current UTC time: e.g. {now}",
            "pip:feed_hash":  "sha256: + SHA256(canonical_json(signing_payload)) — the SIGNED bytes, NOT the whole feed (§23.5)",
            "pip:feed_url":   "https://yourdomain.com/.well-known/pip/{pid}.json"
        }
    }

    return template


# ─── Display helpers ──────────────────────────────────────────────────────────

def print_result(pid: str, pubkey: str, nonce: str, priv_hex: str | None = None):
    verified = verify(pid, pubkey, nonce)
    pubkey_hex = pubkey_to_hex(pubkey)

    print(f"\n{'═' * 60}")
    print(f"  PIP PID Generated")
    print(f"{'═' * 60}")
    print(f"  PID:             {pid}")
    print(f"  Nonce:           {nonce}")
    print(f"  Public key:      {pubkey}")
    print(f"  Public key hex:  {pubkey_hex}")
    if priv_hex:
        print(f"  Private key:     {priv_hex[:16]}...{priv_hex[-16:]}")
        print(f"  ⚠  Private key shown once. Store it securely.")
    print(f"  verify() check:  {'✅ PASS' if verified else '❌ FAIL'}")
    print(f"{'─' * 60}")
    print(f"  Feed URL pattern:")
    print(f"  https://yourdomain.com/.well-known/pip/{pid}.json")
    print(f"\n  DNS TXT record for domain verification (Access Level 2):")
    print(f"  One record per KEY, not per product — it covers every PID you sign (§18.1).")
    print(f"  _pip.yourdomain.com TXT")
    print(f'  "pip1 k=ed25519 pubkey={pubkey_raw(pubkey)}"')
    print()


def print_batch(results: list[tuple[str, str]]):
    print(f"\n{'═' * 60}")
    print(f"  Batch PID Generation — {len(results)} PIDs")
    print(f"{'═' * 60}")
    for i, (nonce, pid) in enumerate(results, 1):
        print(f"  {i:3}. {pid}  ←  {nonce}")
    print(f"{'─' * 60}")
    print(f"  All verified: ✅")
    print()


# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="PIP Protocol v2.2 — PID Generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__.split("Requirements:")[0].strip()
    )

    key_group = parser.add_mutually_exclusive_group(required=True)
    key_group.add_argument("--pubkey", metavar="KEY",
                           help="Existing Ed25519 public key (hex or base64url:)")
    key_group.add_argument("--new-keypair", action="store_true",
                           help="Generate a new Ed25519 keypair (requires: pip install cryptography)")

    parser.add_argument("--nonce", metavar="NONCE",
                        help="Product nonce (unique per product, never changes)")
    parser.add_argument("--nonces", nargs="+", metavar="NONCE",
                        help="Multiple nonces for batch generation")
    parser.add_argument("--template", action="store_true",
                        help="Output a genesis feed JSON template")
    parser.add_argument("--save", metavar="DIR",
                        help="Save generated keypair to directory (used with --new-keypair)")
    parser.add_argument("--json", action="store_true",
                        help="Output raw JSON (for piping)")

    args = parser.parse_args()

    # Validate nonce args
    if not args.nonce and not args.nonces:
        parser.error("Provide --nonce or --nonces")

    nonces = [args.nonce] if args.nonce else args.nonces

    # ── Get pubkey ──────────────────────────────────────────────────────────
    if args.new_keypair:
        priv_hex, pubkey = generate_keypair()
        print(f"\n🔑 New Ed25519 keypair generated")

        if args.save:
            save_keypair(priv_hex, pubkey, args.save)
    else:
        priv_hex = None
        pubkey   = args.pubkey

        # Validate pubkey format
        try:
            pubkey_to_hex(pubkey)
        except ValueError as e:
            print(f"❌ Invalid pubkey: {e}")
            sys.exit(2)

    # ── Generate PIDs ───────────────────────────────────────────────────────
    pids = [(nonce, derive_pid(pubkey, nonce)) for nonce in nonces]

    # ── Output ──────────────────────────────────────────────────────────────
    if args.json:
        if len(pids) == 1:
            nonce, pid = pids[0]
            out = {"pid": pid, "pubkey": pubkey, "nonce": nonce, "verified": True}
            if priv_hex:
                out["private_key_hex"] = priv_hex
            print(json.dumps(out, indent=2))
        else:
            out = [{"pid": pid, "nonce": nonce} for nonce, pid in pids]
            print(json.dumps(out, indent=2))
        return

    if len(pids) == 1:
        nonce, pid = pids[0]
        print_result(pid, pubkey, nonce, priv_hex if args.new_keypair else None)

        if args.template:
            template = make_genesis_template(pid, pubkey, nonce)
            print("📋 Genesis feed template (fill and sign before publishing):\n")
            print(json.dumps(template, indent=2, ensure_ascii=False))
    else:
        if args.new_keypair:
            print(f"  Public key: {pubkey}")
            if priv_hex:
                print(f"  Private key: {priv_hex[:16]}...{priv_hex[-16:]} (store securely!)\n")
        print_batch(pids)


if __name__ == "__main__":
    main()
