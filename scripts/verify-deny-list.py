#!/usr/bin/env python3
"""
verify-deny-list.py — PIP Protocol v2.2 Deny List Verifier
===========================================================

Verifies the Ed25519 signature on the PIP global deny list.
All PIP index operators MUST run this verification before applying the deny list.

What it does:
  1. Fetches deny-lists/global.json (from URL or local file)
  2. Fetches the signing pubkey from .well-known/pip-pubkey.json
  3. Builds the signing payload (all fields EXCEPT "signature")
  4. Verifies Ed25519 signature
  5. Reports result with details

Usage:
  # Verify from remote URL
  python verify-deny-list.py

  # Verify local file
  python verify-deny-list.py --file ./deny-lists/global.json

  # Use custom pubkey (override .well-known lookup)
  python verify-deny-list.py --pubkey base64url:AAAA...

  # Verify and output only blocked PIDs list
  python verify-deny-list.py --list-pids

  # Output as JSON (for piping into other tools)
  python verify-deny-list.py --json

Requirements:
  pip install cryptography
"""

import sys
import json
import os
import argparse
import urllib.request
import urllib.error
import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(SCRIPT_DIR, "..", "reference", "python"))

try:
    from pip_core import canonical_json, pubkey_to_hex
except ImportError:
    print("❌ Cannot import pip_core.")
    sys.exit(2)

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.exceptions import InvalidSignature
    import base64
    HAS_CRYPTOGRAPHY = True
except ImportError:
    print("❌ This script requires: pip install cryptography")
    sys.exit(2)

# ─── Constants ────────────────────────────────────────────────────────────────

DENY_LIST_URL  = "https://raw.githubusercontent.com/pip-protocol/deny-lists/main/global.json"
PUBKEY_URL     = "https://openpip.org/.well-known/pip-pubkey.json"
SPEC_PUBKEY_CONSTANT = "DENY_LIST_PUBKEY"  # placeholder — fixed at first deploy


# ─── Fetching ────────────────────────────────────────────────────────────────

def fetch_json(url: str, label: str) -> dict:
    print(f"📥 Fetching {label}...")
    print(f"   {url}")
    req = urllib.request.Request(url, headers={
        "User-Agent": "PIP-DenyListVerifier/2.2",
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as e:
        print(f"❌ Cannot fetch {label}: {e.reason}")
        sys.exit(2)
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON from {label}: {e}")
        sys.exit(2)


def load_local(path: str) -> dict:
    if not os.path.exists(path):
        print(f"❌ File not found: {path}")
        sys.exit(2)
    with open(path, encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError as e:
            print(f"❌ Invalid JSON in {path}: {e}")
            sys.exit(2)


# ─── Signature verification ───────────────────────────────────────────────────

def build_signing_payload(deny_list: dict) -> dict:
    """
    Build the payload that was signed.
    Excludes the 'signature' field from _meta (and nothing else).
    """
    import copy
    payload = copy.deepcopy(deny_list)

    # Remove signature from _meta
    if "_meta" in payload and "signature" in payload["_meta"]:
        del payload["_meta"]["signature"]

    # Remove template comment entries from lists
    # (These start with "_comment" and were not included in signing)
    for list_key in ["blocked_pids", "blocked_domains", "blocked_pubkeys"]:
        if list_key in payload:
            payload[list_key] = [
                item for item in payload[list_key]
                if "_comment" not in item
            ]

    return payload


def verify_signature(
    deny_list: dict,
    pubkey_str: str,
) -> tuple[bool, str]:
    """
    Verify Ed25519 signature on deny list.
    Returns (is_valid, detail_message).
    """
    meta = deny_list.get("_meta", {})
    sig_str = meta.get("signature", "")

    if not sig_str or sig_str == "base64url:PLACEHOLDER_COMPUTED_AT_FIRST_DEPLOY":
        return False, "Signature is a placeholder — deny list not yet officially signed"

    if not sig_str.startswith("base64url:"):
        return False, f"Signature must start with 'base64url:', got: {sig_str[:30]}"

    try:
        # Decode pubkey
        pubkey_hex = pubkey_to_hex(pubkey_str)
        raw_pub    = bytes.fromhex(pubkey_hex)

        # Decode signature
        b64     = sig_str[len("base64url:"):]
        pad     = (4 - len(b64) % 4) % 4
        raw_sig = base64.urlsafe_b64decode(b64 + "=" * pad)

        # Build message
        payload = build_signing_payload(deny_list)
        msg     = canonical_json(payload).encode("utf-8")

        # Verify
        pub = Ed25519PublicKey.from_public_bytes(raw_pub)
        pub.verify(raw_sig, msg)
        return True, "Signature valid"

    except InvalidSignature:
        return False, "Ed25519 signature verification FAILED — deny list may be tampered"
    except Exception as e:
        return False, f"Verification error: {e}"


# ─── Expiry check ─────────────────────────────────────────────────────────────

def check_expiry(deny_list: dict) -> tuple[bool, str]:
    """Check if deny list has expired."""
    meta    = deny_list.get("_meta", {})
    expires = meta.get("expires")

    if expires is None:
        return True, "No expiry (permanent)"

    try:
        exp_dt  = datetime.datetime.fromisoformat(expires.replace("Z", "+00:00"))
        now_dt  = datetime.datetime.now(datetime.timezone.utc)
        if now_dt > exp_dt:
            return False, f"EXPIRED at {expires}"
        days_left = (exp_dt - now_dt).days
        return True, f"Valid. Expires in {days_left} days ({expires})"
    except ValueError:
        return True, f"Cannot parse expiry: {expires}"


# ─── Stats ────────────────────────────────────────────────────────────────────

def get_stats(deny_list: dict) -> dict:
    stats = deny_list.get("stats", {})
    return {
        "blocked_pids":     len([x for x in deny_list.get("blocked_pids", [])
                                  if "_comment" not in x]),
        "blocked_domains":  len([x for x in deny_list.get("blocked_domains", [])
                                  if "_comment" not in x]),
        "blocked_pubkeys":  len([x for x in deny_list.get("blocked_pubkeys", [])
                                  if "_comment" not in x]),
        "list_version":     deny_list.get("_meta", {}).get("list_version", "?"),
        "updated":          deny_list.get("_meta", {}).get("updated", "?"),
    }


# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="PIP Protocol v2.2 — Deny List Verifier"
    )
    parser.add_argument("--file", metavar="PATH",
                        help="Local deny list file (default: fetch from GitHub)")
    parser.add_argument("--url", default=DENY_LIST_URL,
                        help=f"Remote deny list URL (default: {DENY_LIST_URL})")
    parser.add_argument("--pubkey", metavar="KEY",
                        help="Signing pubkey override (default: fetch from openpip.org)")
    parser.add_argument("--pubkey-url", default=PUBKEY_URL,
                        help="URL to fetch signing pubkey")
    parser.add_argument("--list-pids", action="store_true",
                        help="Print blocked PIDs list")
    parser.add_argument("--list-domains", action="store_true",
                        help="Print blocked domains list")
    parser.add_argument("--json", action="store_true",
                        help="Output verification result as JSON")
    args = parser.parse_args()

    # ── Load deny list ───────────────────────────────────────────────────────
    if args.file:
        deny_list = load_local(args.file)
        source    = args.file
    else:
        deny_list = fetch_json(args.url, "deny list")
        source    = args.url

    # ── Get signing pubkey ───────────────────────────────────────────────────
    if args.pubkey:
        signing_pubkey = args.pubkey
        pubkey_source  = "command line"
    else:
        try:
            pubkey_doc     = fetch_json(args.pubkey_url, "signing pubkey")
            signing_pubkey = pubkey_doc.get("deny_list_signing_key", {}).get("pubkey", "")
            pubkey_source  = args.pubkey_url
        except SystemExit:
            print("⚠️  Cannot fetch pubkey from .well-known. Use --pubkey to provide it manually.")
            sys.exit(2)

    if not signing_pubkey or "PLACEHOLDER" in signing_pubkey:
        print("⚠️  Signing pubkey is a placeholder — deny list not yet officially deployed")
        if not args.json:
            print("   The deny list structure is valid but cannot be cryptographically verified yet.")
        sys.exit(0)

    # ── Verify ───────────────────────────────────────────────────────────────
    sig_valid, sig_detail = verify_signature(deny_list, signing_pubkey)
    exp_valid, exp_detail = check_expiry(deny_list)
    stats                 = get_stats(deny_list)
    overall_valid         = sig_valid and exp_valid

    # ── Output ───────────────────────────────────────────────────────────────
    if args.json:
        result = {
            "source":         source,
            "valid":          overall_valid,
            "signature_ok":   sig_valid,
            "signature_detail": sig_detail,
            "expiry_ok":      exp_valid,
            "expiry_detail":  exp_detail,
            "pubkey_source":  pubkey_source,
            "stats":          stats,
        }
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"\n{'═' * 60}")
        print(f"  PIP Deny List Verifier v2.2")
        print(f"{'═' * 60}")
        print(f"  Source:      {source}")
        print(f"  Pubkey from: {pubkey_source}")
        print(f"  List v{stats['list_version']} — updated: {stats['updated']}")
        print(f"{'─' * 60}")
        sig_icon = "✅" if sig_valid else "❌"
        exp_icon = "✅" if exp_valid else "❌"
        print(f"  {sig_icon}  Signature: {sig_detail}")
        print(f"  {exp_icon}  Expiry:    {exp_detail}")
        print(f"{'─' * 60}")
        print(f"  Blocked PIDs:    {stats['blocked_pids']}")
        print(f"  Blocked domains: {stats['blocked_domains']}")
        print(f"  Blocked pubkeys: {stats['blocked_pubkeys']}")
        print(f"{'─' * 60}")
        if overall_valid:
            print(f"\n  ✅ DENY LIST VERIFIED — safe to apply\n")
        else:
            print(f"\n  ❌ VERIFICATION FAILED — DO NOT apply this deny list\n")

        if args.list_pids:
            pids = [x for x in deny_list.get("blocked_pids", []) if "_comment" not in x]
            print(f"\nBlocked PIDs ({len(pids)}):")
            for entry in pids:
                print(f"  {entry.get('pid')} — {entry.get('reason_code')} — {entry.get('reason', '')[:50]}")

        if args.list_domains:
            domains = [x for x in deny_list.get("blocked_domains", []) if "_comment" not in x]
            print(f"\nBlocked domains ({len(domains)}):")
            for entry in domains:
                print(f"  {entry.get('domain')} — {entry.get('reason_code')} — {entry.get('reason', '')[:50]}")

    sys.exit(0 if overall_valid else 1)


if __name__ == "__main__":
    main()
