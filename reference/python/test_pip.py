"""
test_pip.py — PIP Protocol v2.2 Test Suite
Loads test-vectors/pip-test-vectors.json and runs every must_pass case.

Usage:
    python test_pip.py                        # all suites
    python test_pip.py D.2                    # specific suite
    python test_pip.py --compliance CORE      # only CORE compliance suites

Exit code: 0 = all passed, 1 = failures found
"""

import json
import sys
import os
import argparse

# Allow running from any directory
sys.path.insert(0, os.path.dirname(__file__))
from pip_core import (
    derive_pid, verify, canonical_json,
    validate_lifecycle_transition, auto_sku,
    format_lpn, format_qr, pubkey_to_hex,
    compute_protocol_id, compute_feed_hash, signing_payload,
    GENESIS_PREV_HASH, PROTOCOL_ID, PIP_CONSTANT, BASE58_ALPHABET,
)


# ─── Vector file location ─────────────────────────────────────────────────────

SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))
VECTORS_PATH = os.path.normpath(
    os.path.join(SCRIPT_DIR, "..", "..", "test-vectors", "pip-test-vectors.json")
)


# ─── Suite runners ─────────────────────────────────────────────────────────────

def run_D1(case: dict) -> tuple[bool, str]:
    result = compute_protocol_id()
    expected = case["expected_protocol_id"]
    return result == expected, f"got {result!r}, want {expected!r}"


def run_D2(case: dict) -> tuple[bool, str]:
    result = derive_pid(case["pubkey_hex"], case["nonce"])
    expected = case["expected_pid"]
    if len(result) != 16:
        return False, f"PID length {len(result)} != 16: {result!r}"
    return result == expected, f"got {result!r}, want {expected!r}"


def run_D3(case: dict) -> tuple[bool, str]:
    result = verify(case["pid"], case["pubkey_hex"], case["nonce"])
    expected = case["expected"]
    return result == expected, f"got {result!r}, want {expected!r}"


def run_D4(case: dict) -> tuple[bool, str]:
    cp = case["canonical_payload"]
    # A genesis payload MUST carry a valid, 16-char PID that verifies against pubkey+nonce
    if len(cp["pip:pid"]) != 16:
        return False, f"pid is not 16 chars: {cp['pip:pid']!r}"
    if not verify(cp["pip:pid"], cp["pip:pubkey"], cp["pip:product_nonce"]):
        return False, f"pid does not verify against pubkey+nonce: {cp['pip:pid']!r}"
    result = compute_feed_hash(cp)
    expected = case["expected_feed_hash"]
    if len(expected.removeprefix("sha256:")) != 64:
        return False, f"expected_feed_hash is not 64 hex chars: {expected!r}"
    return result == expected, f"got {result!r}, want {expected!r}"


def run_bundle(case: dict) -> tuple[bool, str]:
    """Verify the golden bundle fixture: per-PID genesis (C1) + offers/roles excluded from feed_hash (C2)."""
    path = os.path.normpath(os.path.join(SCRIPT_DIR, "..", "..", "test-vectors", case["fixture"]))
    with open(path, encoding="utf-8") as f:
        bundle = json.load(f)
    if bundle.get("pip:protocol_id") != PROTOCOL_ID:
        return False, f"bundle protocol_id {bundle.get('pip:protocol_id')!r} != {PROTOCOL_ID!r}"
    feeds = bundle.get("pip:feeds", [])
    exp_records = case["records"]
    if len(feeds) != len(exp_records):
        return False, f"expected {len(exp_records)} records, got {len(feeds)}"
    for exp, rec in zip(exp_records, feeds):
        n = exp["nonce"]
        # C1: every bundle member is its OWN genesis (chain is per-PID over time, not per-bundle)
        if rec.get("pip:seq") != 1 or rec.get("pip:prev_hash") != GENESIS_PREV_HASH:
            return False, f"{n}: not an independent genesis record (C1)"
        if derive_pid(rec["pip:pubkey"], rec["pip:product_nonce"]) != exp["pid"] or rec.get("pip:pid") != exp["pid"]:
            return False, f"{n}: PID mismatch (want {exp['pid']!r})"
        # C2: record carries offers + pip:roles, yet feed_hash MUST exclude them
        if "offers" not in rec or "pip:roles" not in rec:
            return False, f"{n}: fixture must carry offers+pip:roles to exercise exclusion"
        fh = compute_feed_hash(rec)
        if fh != exp["feed_hash"] or rec.get("pip:feed_hash") != exp["feed_hash"]:
            return False, f"{n}: feed_hash mismatch — offers/roles not excluded? got {fh!r}"
    return True, ""


def run_versioning(case: dict) -> tuple[bool, str]:
    """Verify a per-PID version chain: same pid, seq 1→2, same vid, v2.prev_hash == v1.feed_hash."""
    path = os.path.normpath(os.path.join(SCRIPT_DIR, "..", "..", "test-vectors", case["fixture"]))
    with open(path, encoding="utf-8") as f:
        fx = json.load(f)
    vs = fx.get("versions", [])
    if len(vs) != 2:
        return False, f"expected 2 versions, got {len(vs)}"
    v1, v2 = vs
    # Same PID both versions (derivation must hold)
    for v in (v1, v2):
        if derive_pid(v["pip:pubkey"], v["pip:product_nonce"]) != case["pid"] or v["pip:pid"] != case["pid"]:
            return False, "PID mismatch across versions"
    # v1 is genesis
    if v1["pip:seq"] != 1 or v1["pip:prev_hash"] != GENESIS_PREV_HASH:
        return False, "v1 is not a genesis feed"
    if compute_feed_hash(v1) != case["v1"]["feed_hash"]:
        return False, "v1 feed_hash mismatch"
    # v2: seq incremented, SAME vid (commerce-only update), chain links to v1
    if v2["pip:seq"] != 2:
        return False, f"v2 pip:seq != 2 (got {v2['pip:seq']})"
    if v2["pip:vid"] != v1["pip:vid"]:
        return False, "pip:vid changed on a commerce-only update — must stay the same (§6.4/I-052)"
    if v2["pip:prev_hash"] != compute_feed_hash(v1):
        return False, "v2.pip:prev_hash != v1 feed_hash — broken per-PID chain"
    if compute_feed_hash(v2) != case["v2"]["feed_hash"]:
        return False, "v2 feed_hash mismatch"
    # The change is real and detectable
    if v1.get("commerce", {}).get("suggested_price") == v2.get("commerce", {}).get("suggested_price"):
        return False, "versions identical — nothing to detect"
    return True, ""


def run_D4b(case: dict) -> tuple[bool, str]:
    if "expected_hex" in case:
        result = pubkey_to_hex(case["input_base64url"])
        expected = case["expected_hex"]
        if result != expected:
            return False, f"hex mismatch: {result!r}"
        if len(result) != case["expected_hex_length"]:
            return False, f"hex length {len(result)}, want {case['expected_hex_length']}"
        return True, ""
    # D.4b.2: both paths produce same PID
    hex_pid  = derive_pid(
        "3b6a27bcceb6a42d62a3a8d02a6f0d73653215771de243a63ac048a18b59da29",
        "product:001"
    )
    b64_pid  = derive_pid(
        "base64url:O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik",
        "product:001"
    )
    ok = hex_pid == b64_pid == "5xcJLpHK3zUgNkT6"
    return ok, f"hex={hex_pid!r} b64={b64_pid!r}"


def run_D5(case: dict) -> tuple[bool, str]:
    expected = case["expected_prev_hash"]
    return GENESIS_PREV_HASH == expected, f"got {GENESIS_PREV_HASH!r}"


def run_D6(case: dict) -> tuple[bool, str]:
    result = auto_sku(case["input_id"])
    expected = case["expected_sku"]
    return result == expected, f"got {result!r}, want {expected!r}"


def run_D7(case: dict) -> tuple[bool, str]:
    if "expected_lpn" in case:
        result = format_lpn(case["carrier_prefix"], case["waybill"])
        expected = case["expected_lpn"]
    else:
        result = format_qr(case["pid"], case["lpn"])
        expected = case["expected_qr"]
    return result == expected, f"got {result!r}, want {expected!r}"


def run_canonical(case: dict) -> tuple[bool, str]:
    result = canonical_json(case["input"])
    expected = case["expected"]
    return result == expected, f"got {result!r}, want {expected!r}"


def run_E1(case: dict) -> tuple[bool, str]:
    result = validate_lifecycle_transition(case["from"], case["to"])
    expected = case["expected"] == "ALLOW"
    return result == expected, (
        f"transition {case['from']}→{case['to']}: "
        f"got {'ALLOW' if result else 'DENY'}, want {case['expected']}"
    )


RUNNERS = {
    "D.1":               run_D1,
    "D.2":               run_D2,
    "D.3":               run_D3,
    "D.4.payload":       run_D4,
    "D.bundle":          run_bundle,
    "D.versioning":      run_versioning,
    "D.4b":              run_D4b,
    "D.5":               run_D5,
    "D.6":               run_D6,
    "D.7":               run_D7,
    "D.3.canonical_json": run_canonical,
    "E.1":               run_E1,
}


# ─── Main runner ──────────────────────────────────────────────────────────────

def load_vectors(path: str) -> dict:
    if not os.path.exists(path):
        print(f"❌ Test vectors file not found: {path}")
        print("   Expected location relative to this script: ../../test-vectors/pip-test-vectors.json")
        sys.exit(1)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def run_all(vectors: dict, filter_suite: str | None = None,
            compliance: str | None = None) -> tuple[int, int]:

    # Determine which suites to run
    allowed_suites = None
    if compliance:
        levels = vectors.get("compliance", {}).get("levels", {})
        if compliance not in levels:
            print(f"Unknown compliance level: {compliance!r}. Available: {list(levels)}")
            sys.exit(1)
        allowed_suites = set(levels[compliance]["required_suites"])

    passed = failed = 0
    uncovered: list[tuple[str, int, str]] = []

    for suite in vectors["suites"]:
        sid = suite["id"]

        if filter_suite and sid != filter_suite:
            continue
        if allowed_suites and sid not in allowed_suites:
            continue

        cases = [c for c in suite.get("cases", []) if c.get("must_pass")]

        runner = RUNNERS.get(sid)
        if not runner:
            # A suite with must_pass cases and no runner is NOT "metadata-only":
            # it is a claim the harness never checks. Reporting the total as if
            # it were complete is how D.8 and D.4b.autodetect stayed green while
            # the mechanisms they cover diverged in three directions.
            if cases:
                uncovered.append((sid, len(cases), suite.get("name", "")))
            continue

        if not cases:
            continue

        print(f"\n{'─' * 56}")
        print(f"  Suite {sid}: {suite['name']}")
        print(f"{'─' * 56}")

        for case in cases:
            cid = case["id"]
            note = case.get("note", "")
            try:
                ok, detail = runner(case)
            except Exception as exc:
                ok, detail = False, f"EXCEPTION: {exc}"

            if ok:
                passed += 1
                print(f"  ✓  {cid}")
            else:
                failed += 1
                extra = f" [{note}]" if note else ""
                print(f"  ✗  {cid}  →  {detail}{extra}")

    return passed, failed, uncovered


# Suites whose vectors assert a mechanism that is under active revision. A runner
# here would not test the implementation — it would DECIDE the open question by
# way of the vectors file, bypassing the specification. That is precisely how the
# DNS format came to have three incompatible forms. Each entry must name the PRC
# that will resolve it, and disappear once it does.
KNOWN_UNCOVERED = {
    "D.8": "DNS TXT record format — vectors assert the pre-PRC-0003 form "
           "(pid=/nonce=). Writing a runner would settle the canonical form in "
           "the vectors file instead of in §18. Blocked on PRC-0003.",
    "D.4b.autodetect": "?pubkey= autodetect — §22 accepts a 'base64url:' prefix, "
                       "I-036 and D.4b list lengths only. The spec contradicts "
                       "itself; a runner would pick a winner. Blocked on PRC-0003.",
}

def print_summary(passed: int, failed: int, uncovered: list) -> int:
    """Print results. Returns the process exit code."""
    total = passed + failed
    skipped = sum(n for _, n, _ in uncovered)
    unexpected = [(sid, n, nm) for sid, n, nm in uncovered if sid not in KNOWN_UNCOVERED]

    print(f"\n{'═' * 56}")
    print(f"  Executed: {passed}/{total} passed")
    if skipped:
        print(f"  NOT RUN:  {skipped} must_pass case(s) in {len(uncovered)} suite(s) — no runner")
    print(f"{'═' * 56}")

    for sid, n, name in uncovered:
        reason = KNOWN_UNCOVERED.get(sid)
        mark = "⚠ " if reason else "❌"
        print(f"\n  {mark} {sid} — {n} must_pass case(s) NOT executed  ({name})")
        print(f"       {reason if reason else 'NO RUNNER AND NO RECORDED REASON — add one or write the runner.'}")

    if failed:
        print(f"\n  ❌  {failed} FAILURE(S) — implementation is NOT PIP-compliant\n")
        return 1
    if unexpected:
        print("\n  ❌  Uncovered suites with no recorded reason — the total above is not a\n"
              "      statement about the protocol. Add them to KNOWN_UNCOVERED with a\n"
              "      reason, or write their runners.\n")
        return 1
    if skipped:
        print(f"\n  ✅  {passed}/{total} executed cases passed — but {skipped} must_pass case(s)\n"
              f"      were NOT run (reasons above). This is NOT full coverage.\n")
        return 0
    print("\n  ✅  ALL TESTS PASSED — implementation is PIP-compliant\n")
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="PIP Protocol v2.2 test suite"
    )
    parser.add_argument(
        "suite", nargs="?",
        help="Run only this suite (e.g. D.2, E.1)"
    )
    parser.add_argument(
        "--compliance", choices=["CORE", "FULL"],
        help="Run only suites required for CORE or FULL compliance"
    )
    parser.add_argument(
        "--vectors", default=VECTORS_PATH,
        help=f"Path to pip-test-vectors.json (default: {VECTORS_PATH})"
    )
    args = parser.parse_args()

    vectors = load_vectors(args.vectors)
    spec = vectors.get("_meta", {}).get("spec_version", "?")
    print(f"\nPIP Test Suite — Spec v{spec}")
    print(f"Vectors: {args.vectors}")
    if args.compliance:
        print(f"Mode: {args.compliance} compliance")

    passed, failed, uncovered = run_all(vectors, args.suite, args.compliance)
    sys.exit(print_summary(passed, failed, uncovered))


if __name__ == "__main__":
    main()
