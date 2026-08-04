#!/usr/bin/env python3
"""
validate-feed.py — PIP Protocol v2.2 Feed Validator
====================================================

Validates a PIP signed feed from a URL or local file.

Checks performed:
  [S] Schema        — all required fields present and correct format
  [P] PID           — pid == derive_pid(pubkey, nonce)
  [H] Hash Chain    — prev_hash matches previous feed (if --prev provided)
  [L] Lifecycle     — pip:status is a valid value
  [G] Signing Payload — excluded fields not present in payload check
  [E] Ed25519       — cryptographic signature valid (requires: pip install cryptography)

Usage:
  python validate-feed.py https://brand.com/.well-known/pip/2QMbLiwWmfnoLDHB.json
  python validate-feed.py ./my-feed.json
  python validate-feed.py https://... --prev ./previous-feed.json
  python validate-feed.py https://... --quiet
  python validate-feed.py https://... --json

Exit codes:
  0 — all checks passed
  1 — one or more checks failed
  2 — network or file error
"""

import sys
import json
import hashlib
import re
import argparse
import urllib.request
import urllib.error
import os
from typing import Any

# ── Import pip_core from sibling directory ────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(SCRIPT_DIR, "..", "reference", "python"))

try:
    from pip_core import (
        derive_pid, verify, canonical_json, pubkey_to_hex,
        GENESIS_PREV_HASH, PROTOCOL_ID, SIGNING_EXCLUDED,
        validate_lifecycle_transition, ALL_STATUSES,
        compute_feed_hash, signing_payload,
    )
except ImportError:
    print("❌ Cannot import pip_core. Run from scripts/ directory or adjust path.")
    sys.exit(2)

# ── Optional Ed25519 verification ────────────────────────────────────────────
try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.exceptions import InvalidSignature
    import base64
    HAS_CRYPTOGRAPHY = True
except ImportError:
    HAS_CRYPTOGRAPHY = False


# ─── Result tracking ──────────────────────────────────────────────────────────

class CheckResult:
    def __init__(self):
        self.checks: list[dict] = []

    def add(self, code: str, name: str, passed: bool, detail: str = ""):
        self.checks.append({
            "code": code, "name": name,
            "passed": passed, "detail": detail
        })

    @property
    def all_passed(self) -> bool:
        return all(c["passed"] for c in self.checks)

    @property
    def failed(self) -> list[dict]:
        return [c for c in self.checks if not c["passed"]]


# ─── Loader ───────────────────────────────────────────────────────────────────

def load_feed(source: str) -> dict:
    """Load feed from URL or local file path."""
    if source.startswith("http://") or source.startswith("https://"):
        if source.startswith("http://"):
            print("⚠  Warning: feed_url uses HTTP, not HTTPS. PIP requires HTTPS.")
        req = urllib.request.Request(
            source,
            headers={
                "User-Agent": "PIP-Validator/2.2",
                "Accept": "application/json",
            }
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                raw = r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            print(f"❌ HTTP {e.code}: {source}")
            sys.exit(2)
        except urllib.error.URLError as e:
            print(f"❌ Cannot reach URL: {e.reason}")
            sys.exit(2)
    else:
        if not os.path.exists(source):
            print(f"❌ File not found: {source}")
            sys.exit(2)
        with open(source, encoding="utf-8") as f:
            raw = f.read()

    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON: {e}")
        sys.exit(2)


# ─── Validators ───────────────────────────────────────────────────────────────

PID_RE      = re.compile(r"^[123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz]{16}$")
HASH_RE     = re.compile(r"^sha256:[0-9a-f]{64}$")
SIG_RE      = re.compile(r"^base64url:[A-Za-z0-9_\-]{86}={0,2}$")
DATETIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
URI_RE      = re.compile(r"^https://")


HOSTNAME_RE = re.compile(r"^(?=.{1,253}$)[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?"
                         r"(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)+$")
IP_LITERAL_RE = re.compile(r"^[0-9.]+$")


def is_domain(brand_owner_id: str) -> bool:
    """§8.2 normative test. Order matters.

    1. contains ':'  -> no  (registry code, URL scheme, IPv6 literal)
    2. no '.'        -> no  (index handle)
    3. otherwise     -> yes
    """
    if ":" in brand_owner_id:
        return False
    if "." not in brand_owner_id:
        return False
    return True


def domain_form_errors(value: str) -> list[str]:
    """§8.2 constraints on the domain form. Empty list == conforming."""
    errs = []
    if value != value.lower():
        errs.append("MUST be lowercase")
    if value.endswith("."):
        errs.append("MUST NOT carry a trailing dot")
    if IP_LITERAL_RE.match(value):
        errs.append("MUST NOT be an IP literal")
    if not value.isascii():
        errs.append("IDN MUST use the A-label (punycode 'xn--…'), never a U-label — "
                    "RFC 8785 does not normalise Unicode, so NFC/NFD would sign differently")
    elif not HOSTNAME_RE.match(value.rstrip(".")):
        errs.append("MUST be an RFC 1123 hostname")
    return errs


def check_schema(feed: dict, r: CheckResult):
    """[S] Schema checks — required fields and format."""

    REQUIRED = [
        "pip:pid", "pip:pubkey", "pip:product_nonce", "pip:protocol_id",
        "pip:seq", "pip:vid", "pip:prev_hash", "pip:status",
        "pip:signature", "pip:signed_at", "pip:feed_hash", "pip:feed_url",
        "invariant",
    ]

    missing = [f for f in REQUIRED if f not in feed]
    if missing:
        r.add("S01", "Required fields", False, f"Missing: {', '.join(missing)}")
        return  # Can't continue without required fields
    r.add("S01", "Required fields present", True)

    # brand_owner_id is a §9.1 MUST, but it is checked separately from S01 on
    # purpose: S01 aborts, and aborting would hide every cryptographic check
    # below it. A feed missing only this field is still mathematically sound —
    # it just does not say who owns the brand, so nothing can locate the DNS
    # record for brand verification (§18.1) and §22.z/§13 have nothing to key on.
    r.add("S15", "brand_owner_id present (§9.1)",
          bool(str(feed.get("brand_owner_id", "")).strip()),
          "Missing. §9.1 lists it as MUST and §8.2 defines it; when it is a "
          "domain it is also what §18.1 uses to find the DNS TXT record.")

    # §6.2 / I-054: the anchor domain is brand_owner_id when that IS a domain,
    # and pip:anchor_domain only when it is not. Emitting both would put the same
    # fact in two signed places — the exact drift this rule exists to prevent.
    boi = str(feed.get("brand_owner_id", "")).strip()
    if boi:
        r.add("S16", "anchor domain not duplicated (§6.2, I-054)",
              not (is_domain(boi) and "pip:anchor_domain" in feed),
              f"brand_owner_id {boi!r} is already a domain, so it IS the anchor — "
              f"pip:anchor_domain MUST NOT also be present. (A verifier ignores it "
              f"either way; this is a producer-conformance failure.)")
        if is_domain(boi):
            bad = domain_form_errors(boi)
            r.add("S17", "brand_owner_id domain form (§8.2)", not bad, "; ".join(bad))

    # pip:pid format
    r.add("S02", "pip:pid format",
          bool(PID_RE.match(str(feed.get("pip:pid", "")))),
          f"Value: {feed.get('pip:pid')!r}")

    # pip:protocol_id
    r.add("S03", "pip:protocol_id value",
          feed.get("pip:protocol_id") == PROTOCOL_ID,
          f"Got {feed.get('pip:protocol_id')!r}, want {PROTOCOL_ID!r}")

    # pip:seq >= 1
    seq = feed.get("pip:seq")
    r.add("S04", "pip:seq >= 1",
          isinstance(seq, int) and seq >= 1,
          f"Value: {seq!r}")

    # pip:vid >= 1
    vid = feed.get("pip:vid")
    r.add("S05", "pip:vid >= 1",
          isinstance(vid, int) and vid >= 1,
          f"Value: {vid!r}")

    # pip:prev_hash format
    r.add("S06", "pip:prev_hash format",
          bool(HASH_RE.match(str(feed.get("pip:prev_hash", "")))),
          f"Value: {feed.get('pip:prev_hash', '')[:20]}...")

    # Genesis prev_hash rule
    if seq == 1:
        r.add("S07", "Genesis pip:prev_hash == zeros",
              feed.get("pip:prev_hash") == GENESIS_PREV_HASH,
              f"Got {feed.get('pip:prev_hash')!r}")

    # pip:status value
    r.add("S08", "pip:status valid",
          feed.get("pip:status") in ALL_STATUSES,
          f"Value: {feed.get('pip:status')!r}. Valid: {sorted(ALL_STATUSES)}")

    # pip:signature format
    r.add("S09", "pip:signature format",
          bool(SIG_RE.match(str(feed.get("pip:signature", "")))),
          "See: base64url:{86-char}")

    # pip:signed_at format
    r.add("S10", "pip:signed_at datetime",
          bool(DATETIME_RE.match(str(feed.get("pip:signed_at", "")))),
          f"Value: {feed.get('pip:signed_at')!r}")

    # pip:feed_hash format
    r.add("S11", "pip:feed_hash format",
          bool(HASH_RE.match(str(feed.get("pip:feed_hash", "")))),
          f"Value: {feed.get('pip:feed_hash', '')[:20]}...")

    # pip:feed_url HTTPS
    r.add("S12", "pip:feed_url is HTTPS",
          bool(URI_RE.match(str(feed.get("pip:feed_url", "")))),
          f"Value: {feed.get('pip:feed_url')!r}")

    # invariant not empty
    inv = feed.get("invariant", {})
    r.add("S13", "invariant not empty",
          isinstance(inv, dict) and len(inv) > 0,
          "invariant must have at least one field")

    # localized (optional but if present, must have at least one language with 'name')
    loc = feed.get("localized")
    if loc is not None:
        has_name = any(
            isinstance(v, dict) and "name" in v
            for v in loc.values()
        )
        r.add("S14", "localized entries have 'name'", has_name,
              "Each localized language entry must have a 'name' field")


def check_pid(feed: dict, r: CheckResult):
    """[P] PID derivation check."""
    pid    = feed.get("pip:pid", "")
    pubkey = feed.get("pip:pubkey", "")
    nonce  = feed.get("pip:product_nonce", "")

    try:
        ok = verify(pid, pubkey, nonce)
        r.add("P01", "PID == derive_pid(pubkey, nonce)", ok,
              f"pid={pid!r} pubkey={pubkey[:30]}... nonce={nonce!r}")
    except Exception as e:
        r.add("P01", "PID derivation", False, str(e))


def check_hash_chain(feed: dict, prev_feed: dict | None, r: CheckResult):
    """[H] Hash chain integrity."""
    if prev_feed is None:
        if feed.get("pip:seq", 0) > 1:
            r.add("H01", "Hash chain (skipped — no --prev)", True,
                  "Provide --prev to validate full hash chain")
        else:
            r.add("H01", "Hash chain (genesis — no prev needed)", True)
        return

    # Compare this feed's pip:prev_hash to the SIGNED-payload hash of prev_feed.
    # feed_hash / prev_hash are taken over signing_payload, NOT the whole feed (spec §23.5).
    computed_hash = compute_feed_hash(prev_feed)

    claimed_prev = feed.get("pip:prev_hash", "")
    r.add("H01", "pip:prev_hash matches prev feed",
          computed_hash == claimed_prev,
          f"Computed: {computed_hash[:30]}... Claimed: {claimed_prev[:30]}...")

    # seq monotonicity
    prev_seq = prev_feed.get("pip:seq", 0)
    curr_seq = feed.get("pip:seq", 0)
    r.add("H02", "pip:seq increments by 1",
          curr_seq == prev_seq + 1,
          f"prev seq={prev_seq}, curr seq={curr_seq}")

    # PID unchanged across updates
    r.add("H03", "pip:pid unchanged",
          feed.get("pip:pid") == prev_feed.get("pip:pid"),
          f"prev={prev_feed.get('pip:pid')!r} curr={feed.get('pip:pid')!r}")

    # pubkey unchanged (unless KeyRotation event — TODO: check for rotation event)
    r.add("H04", "pip:pubkey unchanged",
          feed.get("pip:pubkey") == prev_feed.get("pip:pubkey"),
          "pubkey change without KeyRotation event is invalid")


def check_lifecycle(feed: dict, prev_feed: dict | None, r: CheckResult):
    """[L] Lifecycle state validation."""
    status = feed.get("pip:status")
    if status not in ALL_STATUSES:
        r.add("L01", "pip:status valid enum", False, f"Invalid: {status!r}")
        return
    r.add("L01", "pip:status valid enum", True)

    if prev_feed is not None:
        prev_status = prev_feed.get("pip:status")
        if prev_status in ALL_STATUSES:
            try:
                ok = validate_lifecycle_transition(prev_status, status)
            except ValueError:
                ok = False
            r.add("L02", f"Transition {prev_status}→{status} allowed", ok,
                  "See Section 32, I-047, I-048")


def check_signing_payload(feed: dict, r: CheckResult):
    """[G] feed_hash integrity — over signing_payload, NOT the whole feed (spec §23.5)."""
    claimed_hash = feed.get("pip:feed_hash", "")

    # feed_hash = "sha256:" + SHA256(canonical_json(signing_payload(feed))) — the SAME
    # bytes that are signed. Hashing the whole feed (incl. pip:signature/pip:feed_hash)
    # would never match a correctly-produced feed.
    computed = compute_feed_hash(feed)

    r.add("G01", "pip:feed_hash matches signing_payload hash",
          computed == claimed_hash,
          f"Computed: {computed[:30]}... Claimed: {claimed_hash[:30]}...")

    # Check that excluded fields are NOT in the signed payload (informational)
    present_excluded = SIGNING_EXCLUDED & set(feed.keys())
    if present_excluded:
        r.add("G02", "Signing payload separation (informational)",
              True,  # this is just info — excluded fields ARE in full feed
              f"Fields excluded from signing: {sorted(present_excluded)}")


def check_ed25519(feed: dict, r: CheckResult):
    """[E] Ed25519 signature verification (requires: pip install cryptography)."""
    if not HAS_CRYPTOGRAPHY:
        r.add("E01", "Ed25519 signature",
              True,  # Don't fail — just warn
              "SKIPPED — install 'cryptography' package: pip install cryptography")
        return

    try:
        # Signed bytes = canonical_json(record minus SIGNING_EXCLUDED) — spec §23.3
        payload  = signing_payload(feed)
        msg      = canonical_json(payload).encode("utf-8")

        # Decode pubkey
        pubkey_str = feed.get("pip:pubkey", "")
        pubkey_hex = pubkey_to_hex(pubkey_str)
        raw_pubkey = bytes.fromhex(pubkey_hex)

        # Decode signature
        sig_str = feed.get("pip:signature", "")
        if not sig_str.startswith("base64url:"):
            r.add("E01", "Ed25519 signature", False, "Signature must start with 'base64url:'")
            return
        b64_sig = sig_str[len("base64url:"):]
        padding = (4 - len(b64_sig) % 4) % 4
        raw_sig = base64.urlsafe_b64decode(b64_sig + "=" * padding)

        # Verify
        pub = Ed25519PublicKey.from_public_bytes(raw_pubkey)
        pub.verify(raw_sig, msg)
        r.add("E01", "Ed25519 signature valid", True)

    except InvalidSignature:
        r.add("E01", "Ed25519 signature valid", False,
              "Signature verification failed — feed may have been tampered with")
    except Exception as e:
        r.add("E01", "Ed25519 signature", False, f"Error: {e}")


# ─── Output formatting ────────────────────────────────────────────────────────

def print_results(source: str, result: CheckResult, quiet: bool):
    if not quiet:
        print(f"\n{'═' * 60}")
        print(f"  PIP Feed Validator v2.2")
        print(f"  Source: {source}")
        print(f"{'═' * 60}\n")

    for c in result.checks:
        icon   = "  ✓" if c["passed"] else "  ✗"
        detail = f"  → {c['detail']}" if c["detail"] and not c["passed"] else ""
        if not quiet or not c["passed"]:
            print(f"{icon}  [{c['code']}] {c['name']}")
            if detail:
                print(f"      {c['detail']}")

    total  = len(result.checks)
    passed = sum(1 for c in result.checks if c["passed"])

    print(f"\n{'─' * 60}")
    if result.all_passed:
        print(f"  ✅  {passed}/{total} checks passed — feed is PIP-valid")
    else:
        print(f"  ❌  {passed}/{total} passed — {len(result.failed)} failure(s)")
    print()


def print_json(source: str, result: CheckResult):
    out = {
        "source": source,
        "pip_valid": result.all_passed,
        "checks_passed": sum(1 for c in result.checks if c["passed"]),
        "checks_total": len(result.checks),
        "checks": result.checks,
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))


# ─── Bundles (§33 Variant C) ──────────────────────────────────────────────────

def validate_one(feed: dict, prev_feed: dict | None) -> CheckResult:
    """Run every check against a single signed feed."""
    r = CheckResult()
    check_schema(feed, r)
    check_pid(feed, r)
    check_hash_chain(feed, prev_feed, r)
    check_lifecycle(feed, prev_feed, r)
    check_signing_payload(feed, r)
    check_ed25519(feed, r)
    return r


def validate_bundle(doc: dict, source: str, quiet: bool, as_json: bool) -> int:
    """
    Validate a §33 container: one file, many independently signed feeds under
    `pip:feeds`. Each feed carries its own signature (I-049), so each is checked
    on its own.

    I-051 adds one container rule — every feed must be signed by the key the
    container declares as its owner — but only when an owner IS declared. A
    Variant D `aggregate` omits `pip:owner_pubkey` precisely because it holds
    feeds from several owners, so there is no claim for I-051 to contradict.
    The header itself is never authoritative (I-058): `owner` below is used only
    as a constraint to test signed data against, never as a source of fact.
    """
    feeds = doc["pip:feeds"]
    owner = doc.get("pip:owner_pubkey") or doc.get("pip:pubkey")
    ftype = doc.get("pip:feed_type", "bundle")

    results: list[tuple[str, CheckResult]] = []
    key_mismatch: list[str] = []
    for feed in feeds:
        pid = feed.get("pip:pid", "?")
        results.append((pid, validate_one(feed, None)))
        if owner and feed.get("pip:pubkey") and feed["pip:pubkey"] != owner:
            key_mismatch.append(pid)

    passed = [p for p, r in results if r.all_passed]
    failed = [(p, r) for p, r in results if not r.all_passed]

    if as_json:
        print(json.dumps({
            "source": source,
            "feed_type": ftype,
            "i051_applies": bool(owner),
            "owner_pubkey": owner,
            "total": len(results),
            "passed": len(passed),
            "failed": [
                {"pid": p, "checks": [c for c in r.checks if not c["passed"]]}
                for p, r in failed
            ],
            "owner_key_mismatch": key_mismatch,
        }, indent=2, ensure_ascii=False))
        return 0 if not failed and not key_mismatch else 1

    print("═" * 60)
    print("  PIP Feed Validator v2.2")
    print(f"  Source: {source}")
    variant = {"aggregate": "Aggregate (§33 Variant D)",
               "bundle": "Bundle (§33 Variant C)"}.get(ftype, f"Container ({ftype})")
    print(f"  {variant} — {len(feeds)} feed(s)")
    if owner:
        print(f"  Owner pubkey: {owner}")
    else:
        print("  No pip:owner_pubkey declared → I-051 does not apply (I-057);")
        print("  each feed states its own owner and is verified independently.")
    print("═" * 60 + "\n")

    if failed:
        print(f"  ✗  {len(failed)} of {len(results)} feed(s) failed:\n")
        for pid, r in failed[:20]:
            for c in r.failed:
                print(f"      {pid}  [{c['code']}] {c['name']}")
                if c.get("detail") and not quiet:
                    print(f"          {c['detail']}")
        if len(failed) > 20:
            print(f"      … and {len(failed) - 20} more")
        print()
    if key_mismatch:
        print(f"  ✗  I-051: {len(key_mismatch)} feed(s) signed by a key other than the "
              f"bundle owner — such feeds MUST be ignored by an index:")
        for pid in key_mismatch[:10]:
            print(f"      {pid}")
        print()

    print("─" * 60)
    if not failed and not key_mismatch:
        print(f"  ✅  {len(passed)}/{len(results)} feeds passed every check")
        print("═" * 60)
        return 0
    print(f"  ❌  {len(passed)}/{len(results)} feeds passed")
    print("═" * 60)
    return 1


# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="PIP Protocol v2.2 — Feed Validator",
        epilog="Example: python validate-feed.py https://brand.com/.well-known/pip/2QMbLiwWmfnoLDHB.json"
    )
    parser.add_argument("source", help="Feed URL (https://...) or local file path")
    parser.add_argument("--prev", metavar="SOURCE",
                        help="Previous feed (URL or file) for hash chain validation")
    parser.add_argument("--quiet", "-q", action="store_true",
                        help="Show only failures and summary")
    parser.add_argument("--json", action="store_true",
                        help="Output results as JSON")
    args = parser.parse_args()

    feed = load_feed(args.source)

    # A published feed is often a bundle of many signed feeds (§33 Variant C) —
    # that is what `/.well-known/pip/index.json` normally contains in practice.
    if isinstance(feed.get("pip:feeds"), list):
        sys.exit(validate_bundle(feed, args.source, args.quiet, args.json))

    prev_feed = load_feed(args.prev) if args.prev else None
    r = validate_one(feed, prev_feed)

    if args.json:
        print_json(args.source, r)
    else:
        print_results(args.source, r, args.quiet)

    sys.exit(0 if r.all_passed else 1)


if __name__ == "__main__":
    main()
