#!/usr/bin/env python3
"""
test_reference_integrity.py — every pointer in the documentation must resolve.

A specification drifts one copied claim at a time. Someone writes "§18.1", "I-054",
"PRC-0003", "D.8" or a file path, the target is later renamed or never existed, and
the pointer keeps being copied forward because a written reference looks verified.
Nothing noticed, because nothing was asking.

This check asks. It extracts EVERY reference of five kinds from every documentation
file and resolves each one against the artefact that decides it:

  1. §N / §N.M        -> a heading in spec/v2.2/PIP_Specification_v2_2.md
     AGENTS.md §N     -> a heading in AGENTS.md itself
  2. I-0xx            -> an invariant defined in the master, or one proposed by a
                         PRC that the citing line names (a Draft PRC legitimately
                         references invariants it is itself introducing)
  3. PRC-NNNN         -> a file in prc/
  4. D.x / E.x        -> a suite or case id in test-vectors/pip-test-vectors.json
  5. path.ext         -> a file that exists, for markdown link targets and for
                         backticked paths containing a directory separator

Defects this was written for, all found on 2026-08-05 and all invisible until then:
  - three rows of AGENTS.md pointed at "Step 3" / "Step 4"; no such document has
    ever existed in this repository
  - the topic index cited E.2 as the lifecycle vectors and E.1 as the transfer
    vectors — they are the other way round, and E.2 has no executable cases at all
  - AGENTS.md §7 still described a directory move by paths that no longer exist
  - `§7` was unreadable: this file numbers its own sections 0-9 and the master
    numbers its own 1-34, and both were written the same way

Two documents are exempt by design, not by oversight: a historical record states
what was true when it was written, and rewriting it to match the present would
destroy the only account of how the project got here. They are listed in
HISTORICAL below, each with its reason.

Usage:
  python3 tests/test_reference_integrity.py            # exit 1 on any dangling reference
  python3 tests/test_reference_integrity.py --list     # also print what resolved
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# ── documents exempt from "must resolve today", each with the reason ─────────
HISTORICAL = {
    "CHANGELOG.md":
        "a changelog records what a past release contained; correcting it to match "
        "the present would falsify the record",
}

SKIP_DIRS = ("spec/", "archive/", ".git")


def published_docs() -> list[Path]:
    """Every .md file git would publish: tracked, or untracked and not ignored.

    Scanning the working tree instead would flag working notes that are
    deliberately gitignored (AUDIT_*.md, the pilot handover briefs) — they
    reference the private PForm codebase on purpose and never reach a clone.
    Anything a `git clone` would hand someone else is in scope; nothing else is.
    """
    out = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z", "*.md"],
        cwd=REPO, capture_output=True, text=True, check=True).stdout
    seen = {n for n in out.split("\0") if n}
    return [REPO / n for n in sorted(seen)
            if not n.startswith(SKIP_DIRS) and (REPO / n).exists()]

failures: list[str] = []
resolved = defaultdict(int)


def fail(kind: str, where: str, what: str, hint: str = "") -> None:
    failures.append(f"{kind}\n      {where}\n      {what}" + (f"\n      → {hint}" if hint else ""))


# ── ground truth ────────────────────────────────────────────────────────────
def headings(text: str) -> set[str]:
    return {m.group(1).rstrip(".") for m in
            re.finditer(r"^#{2,4}\s+((?:\d+|[A-Z])(?:\.\d+)*)\.?\s", text, re.M)}


spec_text = (REPO / "spec/v2.2/PIP_Specification_v2_2.md").read_text(encoding="utf-8")
SPEC_SECTIONS = headings(spec_text)
SPEC_TOPS = {s.split(".")[0] for s in SPEC_SECTIONS}
SPEC_INVARIANTS = set(re.findall(r"\b(I-\d{3})\b", spec_text))

AGENTS_SECTIONS = headings((REPO / "AGENTS.md").read_text(encoding="utf-8"))
AGENTS_TOPS = {s.split(".")[0] for s in AGENTS_SECTIONS}

PRC_NUMS = {p.stem.split("-")[1] for p in (REPO / "prc").glob("PRC-*.md")
            if "TEMPLATE" not in p.stem}
# invariants a PRC introduces itself, e.g. a line starting "I-070  ..."
PRC_INTRODUCES: dict[str, set[str]] = {}
for p in (REPO / "prc").glob("PRC-*.md"):
    if "TEMPLATE" in p.stem:
        continue
    PRC_INTRODUCES[p.stem.split("-")[1]] = set(
        re.findall(r"^I-(\d{3})\s", p.read_text(encoding="utf-8"), re.M))

vectors = json.loads((REPO / "test-vectors/pip-test-vectors.json").read_text(encoding="utf-8"))
SUITE_IDS = {s["id"] for s in vectors["suites"]}
CASE_IDS = {c["id"] for s in vectors["suites"] for c in s.get("cases", []) if "id" in c}
VECTOR_IDS = SUITE_IDS | CASE_IDS


# ── checks, one reference kind each ─────────────────────────────────────────
def check_sections(rel: str, lineno: int, line: str) -> None:
    for m in re.finditer(r"(AGENTS\.md\s)?§\s?([A-Z]?\d+(?:\.\d+)*)", line):
        qualified, ref = m.group(1), m.group(2).rstrip(".")
        where = f"{rel}:{lineno}"
        if qualified:
            resolved["AGENTS.md §N"] += 1
            if ref not in AGENTS_SECTIONS and ref.split(".")[0] not in AGENTS_TOPS:
                fail("§ reference to a section of AGENTS.md that does not exist",
                     where, f"AGENTS.md §{ref}",
                     f"AGENTS.md has sections {', '.join(sorted(AGENTS_TOPS))}")
        else:
            resolved["§N (master)"] += 1
            if ref not in SPEC_SECTIONS and ref.split(".")[0] not in SPEC_TOPS:
                fail("§ reference resolves to no heading in the master",
                     where, f"§{ref}",
                     "bare § always means the master (AGENTS.md §8 rule 7); write "
                     "'AGENTS.md §N' when you mean this file")


def check_invariants(rel: str, lineno: int, line: str) -> None:
    for inv in re.findall(r"\b(I-\d{3})\b", line):
        resolved["I-0xx"] += 1
        if inv in SPEC_INVARIANTS:
            continue
        num = inv.split("-")[1]
        # a PRC introducing an invariant may cite it freely inside its own text
        if rel.startswith("prc/") and num in PRC_INTRODUCES.get(rel.split("-")[1], set()):
            continue
        # elsewhere, the line must name the PRC that proposes it, so that a reader
        # can tell the invariant is not yet normative
        named = set(re.findall(r"\bPRC-(\d{4})\b", line))
        if any(num in PRC_INTRODUCES.get(n, set()) for n in named):
            continue
        owners = sorted(n for n, s in PRC_INTRODUCES.items() if num in s)
        hint = (f"proposed by PRC-{owners[0]} — name that PRC on this line, "
                "since a reader cannot otherwise tell it is not yet normative"
                if owners else "defined nowhere: neither the master nor any PRC")
        fail("invariant cited but not defined in the master", f"{rel}:{lineno}", inv, hint)


def check_prcs(rel: str, lineno: int, line: str) -> None:
    for num in re.findall(r"\bPRC-(\d{4})\b", line):
        resolved["PRC-NNNN"] += 1
        if num not in PRC_NUMS:
            fail("PRC cited but no such file in prc/", f"{rel}:{lineno}", f"PRC-{num}",
                 f"existing: {', '.join('PRC-' + n for n in sorted(PRC_NUMS))}")


def check_vectors(rel: str, lineno: int, line: str) -> None:
    for sid in re.findall(r"(?<![\w.`])([DE]\.[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*)(?![\w.])", line):
        resolved["vector id"] += 1
        if sid in VECTOR_IDS or any(k.startswith(sid + ".") for k in VECTOR_IDS):
            continue
        fail("test-vector id does not exist in the vectors file", f"{rel}:{lineno}", sid,
             "a coverage claim backed by a suite that is not there is worse than "
             "an admitted gap")


# The one sanctioned way to name a file that is not in this repository. It has to
# be written in the prose, not hidden in a config list, so that a reader who just
# cloned the repo is told the path is not theirs to look for.
EXTERNAL_MARKER = "outside this repository"


def check_paths(path_obj: Path, rel: str, lineno: int, line: str) -> None:
    if EXTERNAL_MARKER in line:
        return
    cands = re.findall(r"\]\(([^)#\s]+)\)", line)
    cands += re.findall(r"`([\w][\w./-]*/[\w./-]*\.(?:py|json|md|html|yaml|yml|js|mjs|php))`", line)
    for path in cands:
        if path.startswith(("http", "mailto:", "#")) or "://" in path:
            continue
        if any(c in path for c in "*{}<>"):
            continue                                   # glob or placeholder
        resolved["file path"] += 1
        if (REPO / path).exists() or (path_obj.parent / path).exists():
            continue
        fail("file path does not exist", f"{rel}:{lineno}", path)


# ── run ─────────────────────────────────────────────────────────────────────
def main() -> int:
    docs = published_docs()

    print("─" * 62)
    print("  Reference integrity — every pointer must resolve")
    print("─" * 62)

    scanned = 0
    for p in docs:
        rel = p.relative_to(REPO).as_posix()
        if rel in HISTORICAL:
            continue
        scanned += 1
        fenced = False
        for lineno, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if line.lstrip().startswith("```"):
                fenced = not fenced
                continue
            check_sections(rel, lineno, line)
            check_invariants(rel, lineno, line)
            check_prcs(rel, lineno, line)
            check_vectors(rel, lineno, line)
            if not fenced:
                check_paths(p, rel, lineno, line)

    total = sum(resolved.values())
    print(f"  {scanned} documents · {total} references extracted and resolved")
    for k in sorted(resolved):
        print(f"      {resolved[k]:5}  {k}")
    if HISTORICAL:
        print(f"  {len(HISTORICAL)} historical record(s) exempt by design:")
        for name, why in HISTORICAL.items():
            print(f"      {name} — {why}")

    print("─" * 62)
    if failures:
        for f in failures:
            print(f"  ✗ {f}")
        print("─" * 62)
        print(f"  ❌  {len(failures)} reference(s) resolve to nothing")
        print("─" * 62)
        return 1
    print(f"  ✅  all {total} references resolve")
    print("─" * 62)
    return 0


if __name__ == "__main__":
    sys.exit(main())
