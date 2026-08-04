#!/usr/bin/env python3
"""
test_docs_consistency.py — keeps prose in agreement with the artefacts it describes.

Documentation drifts away from the thing it documents silently: a number is
copied by hand, the source changes, and the two disagree for months. Every check
here compares a claim written in prose against the file that actually decides it.

Each check corresponds to a real defect found in the audit of 2026-08-04:

  1. Four different test-vector counts were quoted across three documents
     (36 / 41 / 42) while the vectors file said something else again.
  2. The pilot README claimed 401 products; the published bundle held 661.
  3. Docs said a PID is "10 characters"; the spec says 16.
  4. The FAQ instructed readers to register a NEW PID when a physical
     characteristic changes. The spec says the PID never changes (I-001) and a
     new VID is issued (§12). This is the single most damaging error possible,
     because a stable identifier is the entire value proposition.
  5. User-facing docs presented an unlaunched index as a working service.

Usage:
  python3 tests/test_docs_consistency.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

failures: list[str] = []
checks = 0


def fail(msg: str) -> None:
    failures.append(msg)


def ok(label: str) -> None:
    global checks
    checks += 1
    print(f"  ✓ {label}")


def read(rel: str) -> str:
    p = REPO / rel
    return p.read_text(encoding="utf-8") if p.exists() else ""


# ── 1. Quoted test-vector counts match the vectors file ──────────────────────
def test_vector_counts() -> None:
    data = json.loads((REPO / "test-vectors" / "pip-test-vectors.json").read_text())
    suites = data["suites"]
    total = sum(len(s.get("cases", [])) for s in suites)
    must = sum(1 for s in suites for c in s.get("cases", []) if c.get("must_pass"))

    # Any "<N> test vectors / test cases / must_pass" claim must use a real number.
    claim_re = re.compile(r"(\d{2,3})\s*(?:must_pass|test[- ]?(?:vector|case|кейс)|тест-кейс)", re.I)
    allowed = {total, must, len(suites)}
    bad: list[str] = []
    for rel in ["AGENTS.md", "ROADMAP.md", "IMPLEMENTATIONS.md", "README_UA.md",
                "README_EN.md", "DEVELOPER_GUIDE.md", "CONTRIBUTING.md"]:
        for n in claim_re.findall(read(rel)):
            if int(n) not in allowed:
                bad.append(f"{rel}: claims {n}, file has {total} cases / {must} must_pass")
    if bad:
        for b in bad:
            fail(b)
    else:
        ok(f"test-vector counts agree with the vectors file ({total} cases, {must} must_pass)")


# ── 2. Quoted pilot size matches the published bundle ────────────────────────
def test_pilot_product_count() -> None:
    # index.json is the pointer index (§34); the full catalogue lives in
    # bundle.json (§33 Variant C). Older layouts put the bundle at index.json,
    # so accept either rather than fail on a historical checkout.
    wk = REPO / "pilot" / "floksipet" / ".well-known" / "pip"
    real = None
    for name in ("bundle.json", "index.json"):
        p = wk / name
        if not p.exists():
            continue
        data = json.loads(p.read_text())
        if "pip:feeds" in data:
            real = len(data["pip:feeds"])
            break
        if "pip:pids" in data:
            real = len(data["pip:pids"])
            break
    if real is None:
        ok("pilot catalogue absent — skipped")
        return
    claim_re = re.compile(r"(\d{3,5})\s*(?:products?|товар)", re.I)
    bad: list[str] = []
    for p in (REPO / "pilot").rglob("*.md"):
        for n in claim_re.findall(p.read_text(encoding="utf-8", errors="ignore")):
            if int(n) != real:
                bad.append(f"{p.relative_to(REPO)}: claims {n} products, bundle holds {real}")
    if bad:
        for b in bad:
            fail(b)
    else:
        ok(f"pilot product counts agree with the published bundle ({real})")


# ── 3. PID length is stated consistently as 16 ───────────────────────────────
def test_pid_length_claims() -> None:
    bad: list[str] = []
    pat = re.compile(r"(\d{1,3})[- ](?:символьн|character|char\b)", re.I)
    # A doc may legitimately mention "10" while warning *against* it — the sweep
    # in AGENTS.md does exactly that ("PID is 16 Base58 chars, not 10").
    negated = re.compile(r"\b(?:not|bug|wrong|expect empty|не)\b", re.I)
    for p in REPO.rglob("*.md"):
        if ".git" in p.parts or "archive" in p.parts:
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        for m in pat.finditer(text):
            n = int(m.group(1))
            window = text[max(0, m.start() - 120):m.end() + 120]
            if n in (10, 12) and "PID" in window and not negated.search(window):
                bad.append(f"{p.relative_to(REPO)}: says PID is {n} characters — spec §4.3 says 16")
    if bad:
        for b in bad:
            fail(b)
    else:
        ok("PID length stated as 16 everywhere (§4.3)")


# ── 4. Nobody tells the reader a physical change mints a NEW PID ─────────────
def test_pid_immutability_claim() -> None:
    """
    Regression guard for the worst error found: the FAQ said a weight change
    requires registering a new PID. Spec I-001: the PID is immutable; §12: the
    VID increments. Getting this backwards destroys the core promise.
    """
    patterns = [
        re.compile(r"змінились фізичні характеристики[^.]{0,60}новий PID", re.I),
        re.compile(r"physical (?:specifications?|characteristics)[^.]{0,60}new PID", re.I),
        re.compile(r"треба реєструвати новий PID", re.I),
    ]
    bad: list[str] = []
    for p in REPO.rglob("*.md"):
        if ".git" in p.parts or "archive" in p.parts or p.name == Path(__file__).name:
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        for pat in patterns:
            if m := pat.search(text):
                bad.append(f"{p.relative_to(REPO)}: “{m.group(0)[:70]}…” — "
                           f"contradicts I-001 (PID immutable) and §12 (new VID)")
    if bad:
        for b in bad:
            fail(b)
    else:
        ok("no document claims a physical change mints a new PID (I-001, §12)")


# ── 5. User-facing docs flag the index as not yet running ────────────────────
def test_unlaunched_service_is_flagged() -> None:
    """
    FAQ and both READMEs describe openpip.org endpoints. That is fine — they are
    Phase 2 — but each document must say so, or a reader will try to use them.
    """
    bad: list[str] = []
    for rel in ["FAQ.md", "README_UA.md", "README_EN.md", "IMPLEMENTATIONS.md", "ROADMAP.md"]:
        text = read(rel)
        if not text or "openpip.org" not in text:
            continue
        flagged = any(k in text for k in
                      ("Фаза 2", "Phase 2", "ще не запущено", "not launched",
                       "не існує", "does not exist", "not registered", "не зареєстровано"))
        if not flagged:
            bad.append(f"{rel}: mentions openpip.org without saying it is not running yet")
    if bad:
        for b in bad:
            fail(b)
    else:
        ok("every doc mentioning openpip.org marks it as Phase 2 / not launched")


# ── 6. The FAQ answers the same questions in both languages ──────────────────
def test_faq_language_parity() -> None:
    """
    The FAQ is bilingual, and the two halves drift: a topic gets added to one
    language and quietly missing from the other. Three topics were absent from
    both entirely until the 2026-08-04 audit — recurring maintenance, who holds
    the key in a company, and what a public feed discloses — so they are pinned
    here by name.
    """
    text = read("FAQ.md")
    if not text or "🇬🇧" not in text:
        ok("FAQ absent or not bilingual — skipped")
        return
    ua, en = text.split("🇬🇧", 1)

    q = re.compile(r"^\*\*([^*]+\?)\*\*", re.M)
    n_ua, n_en = len(q.findall(ua)), len(q.findall(en))
    if n_ua != n_en:
        fail(f"FAQ.md: {n_ua} questions in Ukrainian vs {n_en} in English — the halves have drifted")

    required = {
        "recurring maintenance": ("регулярно", "regularly"),
        "key custody in a company": ("тримати приватний ключ", "hold the private key"),
        "what a public feed discloses": ("буде публічним", "be public"),
    }
    for topic, (uk_marker, en_marker) in required.items():
        if uk_marker not in ua:
            fail(f"FAQ.md: topic '{topic}' missing from the Ukrainian half")
        if en_marker not in en:
            fail(f"FAQ.md: topic '{topic}' missing from the English half")

    if not failures:
        ok(f"FAQ covers the same {n_ua} questions in both languages")


def main() -> int:
    print("─" * 60)
    print("  Documentation ↔ artefact consistency")
    print("─" * 60)

    test_vector_counts()
    test_pilot_product_count()
    test_pid_length_claims()
    test_pid_immutability_claim()
    test_unlaunched_service_is_flagged()
    test_faq_language_parity()

    print("─" * 60)
    if failures:
        print(f"  ❌ {len(failures)} problem(s):\n")
        for f in failures:
            print(f"    • {f}")
        return 1
    print(f"  ✅ {checks}/{checks} checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
