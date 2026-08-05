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
    compute_protocol_id, compute_feed_hash, signing_payload, parse_dns_txt,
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


def run_D8(case: dict) -> tuple[bool, str]:
    """
    Parse a `_pip.<domain>` TXT record against §18.1, the single normative source.

    `expected_parsed` is null when §18.1 says the record is not a usable PIP
    record — a foreign first token, a forbidden `base64url:` prefix, a missing or
    unsupported `k=`, or either of the superseded per-product forms. Otherwise it
    names the fields the parser must extract.
    """
    got = parse_dns_txt(case["raw_txt_record"])
    want = case.get("expected_parsed")

    if want is None:
        return got is None, f"expected the record to be rejected, parser returned {got!r}"
    if got is None:
        return False, "parser rejected a record that §18.1 declares valid"
    for field, value in want.items():
        if got.get(field) != value:
            return False, f"{field}: got {got.get(field)!r}, want {value!r}"
    return True, ""


def run_D4b_autodetect(case: dict) -> tuple[bool, str]:
    """
    Autodetect the encoding of a `?pubkey=` query parameter (§22).

    A case either names the hex it must decode to, or declares that the input is
    unusable and MUST be rejected outright. Rejecting is the point: guessing at an
    unrecognised length is how a verifier ends up checking a signature against a
    key nobody published. The `base64url:` prefix is accepted here and refused in
    a DNS record (D.8.3) — see this suite's description for why.
    """
    raw = case["input_pubkey"]
    if "expected_hex" in case:
        try:
            got = pubkey_to_hex(raw)
        except ValueError as exc:
            return False, f"rejected a valid {case['detected_format']} key: {exc}"
        want = case["expected_hex"]
        return got == want, f"got {got!r}, want {want!r}"
    try:
        got = pubkey_to_hex(raw)
    except ValueError:
        return True, ""
    return False, f"accepted an invalid pubkey ({len(raw)} chars) and returned {got!r}"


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
    "D.8":               run_D8,
    "D.4b.autodetect":   run_D4b_autodetect,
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
            compliance: str | None = None) -> tuple[int, int, list, dict]:

    all_suites = vectors["suites"]
    levels = vectors.get("compliance", {}).get("levels", {})

    # Determine which suites to run
    allowed_suites = None
    if compliance:
        if compliance not in levels:
            print(f"Unknown compliance level: {compliance!r}. Available: {list(levels)}")
            sys.exit(1)
        allowed_suites = set(levels[compliance]["required_suites"])
    if filter_suite and filter_suite not in {s["id"] for s in all_suites}:
        print(f"Unknown suite: {filter_suite!r}")
        sys.exit(1)

    # R1 — a filtered run must be able to say what it left out, so the scope of
    # every number below is recorded here rather than inferred by the reader.
    scope = {
        "mode": (f"--compliance {compliance}" if compliance
                 else f"suite {filter_suite}" if filter_suite else "full"),
        "total_suites": len(all_suites),
        "selected_suites": 0,
        "full_level": len(levels.get("FULL", {}).get("required_suites", [])) or len(all_suites),
        "data_only": [],        # R2 — required, but carries no executable cases
        "untracked": [],        # R3 — cases present that no count would ever mention
    }

    passed = failed = 0
    uncovered: list[tuple[str, int, str]] = []

    for suite in all_suites:
        sid = suite["id"]

        if filter_suite and sid != filter_suite:
            continue
        if allowed_suites and sid not in allowed_suites:
            continue
        scope["selected_suites"] += 1

        raw_cases = suite.get("cases", [])
        cases = [c for c in raw_cases if c.get("must_pass")]

        # R3 — a case with no must_pass field is in neither total. Silence here
        # means the file can grow cases that are never run and never missed.
        untracked = len(raw_cases) - len(cases)
        if untracked:
            scope["untracked"].append((sid, untracked, len(raw_cases)))

        # R2 — a suite that verifies nothing must say so rather than vanish. Two
        # shapes qualify: an explicit "data_only": true (a parameter table copied
        # from the spec, which a vectors run cannot check at all), and a suite with
        # no `cases` array whatsoever. E.2 was the second kind and disappeared from
        # every report while the topic index cited it as transfer coverage.
        if suite.get("data_only") or not raw_cases:
            required_in = [lv for lv, d in levels.items()
                           if sid in d.get("required_suites", [])]
            scope["data_only"].append((sid, suite.get("name", ""), required_in,
                                       suite.get("data_only_reason", "")))
            scope["untracked"] = [u for u in scope["untracked"] if u[0] != sid]
            continue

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

    return passed, failed, uncovered, scope


# Suites whose vectors assert a mechanism that is under active revision. A runner
# here would not test the implementation — it would DECIDE the open question by
# way of the vectors file, bypassing the specification. That is precisely how the
# DNS format came to have three incompatible forms. Each entry must name the PRC
# that will resolve it, and disappear once it does.
KNOWN_UNCOVERED = {
}

def _wrap(text: str, width: int) -> list[str]:
    """Wrap a reason so a long explanation stays readable in a terminal."""
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width:
            lines.append(cur); cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines


def print_summary(passed: int, failed: int, uncovered: list, scope: dict) -> int:
    """Print results. Returns the process exit code.

    Every line here states the scope of the number it prints. A count without its
    denominator is the defect this harness has already shipped twice: 38 of 38
    passed while the file held 41 must_pass cases, and "ALL TESTS PASSED —
    implementation is PIP-compliant" after running 6 suites of 20.
    """
    total = passed + failed
    skipped = sum(n for _, n, _ in uncovered)
    unexpected = [(sid, n, nm) for sid, n, nm in uncovered if sid not in KNOWN_UNCOVERED]
    sel, tot = scope["selected_suites"], scope["total_suites"]
    partial = sel < tot

    print(f"\n{'═' * 56}")
    print(f"  Scope:    {scope['mode']} — {sel} of {tot} suite(s)")
    print(f"  Executed: {passed}/{total} passed")
    if skipped:
        print(f"  NOT RUN:  {skipped} must_pass case(s) in {len(uncovered)} suite(s) — no runner")
    if scope["data_only"]:
        print(f"  DATA ONLY: {len(scope['data_only'])} selected suite(s) verify nothing "
              f"— reference tables, listed below")
    if scope["untracked"]:
        n = sum(u for _, u, _ in scope["untracked"])
        print(f"  UNTRACKED: {n} case(s) have no must_pass field — in neither total")
    print(f"{'═' * 56}")

    for sid, n, name in uncovered:
        reason = KNOWN_UNCOVERED.get(sid)
        mark = "⚠ " if reason else "❌"
        print(f"\n  {mark} {sid} — {n} must_pass case(s) NOT executed  ({name})")
        print(f"       {reason if reason else 'NO RUNNER AND NO RECORDED REASON — add one or write the runner.'}")

    for sid, name, required_in, reason in scope["data_only"]:
        where = f"required by {', '.join(required_in)}" if required_in else "not required by any level"
        print(f"\n  ℹ  {sid} — reference data, not coverage  ({name})")
        print(f"       {where}. Contributes 0 to both totals above.")
        if reason:
            for line in _wrap(reason, 68):
                print(f"       {line}")

    for sid, n, raw in scope["untracked"]:
        print(f"\n  ⚠  {sid} — {n} of {raw} case(s) carry no `must_pass` field")
        print("       They are neither executed nor reported as missing. Give each one an "
              "explicit must_pass, true or false.")

    if failed:
        print(f"\n  ❌  {failed} FAILURE(S) — implementation is NOT PIP-compliant\n")
        return 1
    if unexpected:
        print("\n  ❌  Uncovered suites with no recorded reason — the total above is not a\n"
              "      statement about the protocol. Add them to KNOWN_UNCOVERED with a\n"
              "      reason, or write their runners.\n")
        return 1

    # R1 — a compliance claim is only ever made for what was actually run.
    gaps = skipped or scope["untracked"]
    if partial:
        print(f"\n  ✅  {passed}/{total} passed for {scope['mode']} — {sel} of {tot} suites.")
        print("      This is NOT a statement about the protocol: "
              f"{tot - sel} suite(s) were not run.\n")
        return 0
    if gaps:
        print(f"\n  ✅  {passed}/{total} executed cases passed — but coverage is incomplete\n"
              "      (see the entries above). This is NOT full coverage.\n")
        return 0
    data_only = len(scope["data_only"])
    qualifier = (f" ({data_only} of them reference tables that verify nothing)"
                 if data_only else "")
    print(f"\n  ✅  ALL TESTS PASSED across all {tot} suites{qualifier} — "
          "implementation is PIP-compliant\n")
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

    passed, failed, uncovered, scope = run_all(vectors, args.suite, args.compliance)
    sys.exit(print_summary(passed, failed, uncovered, scope))


if __name__ == "__main__":
    main()
