#!/usr/bin/env python3
"""
setup-repo.py — PIP Protocol Repository Setup
==============================================
Розкладає всі файли з кореневої папки в правильну структуру репозиторію.
Запускати з папки де лежать всі завантажені файли.

Usage:
  python setup-repo.py           # інтерактивний режим
  python setup-repo.py --yes     # без підтвердження
  python setup-repo.py --dry-run # показати що буде зроблено без змін
"""

import os
import sys
import shutil
import argparse
from pathlib import Path

# ─── Mapping: filename → destination path ─────────────────────────────────────
FILE_MAP = {
    # Root files
    "README_UA.md":                    "README_UA.md",
    "README_EN.md":                    "README_EN.md",
    "CHANGELOG.md":                    "CHANGELOG.md",
    "GOVERNANCE.md":                   "GOVERNANCE.md",
    "COMPATIBILITY.md":                "COMPATIBILITY.md",
    "SECURITY.md":                     "SECURITY.md",
    "CONTRIBUTING.md":                 "CONTRIBUTING.md",
    "IMPLEMENTATIONS.md":              "IMPLEMENTATIONS.md",
    "FAQ.md":                          "FAQ.md",
    "GLOSSARY.md":                     "GLOSSARY.md",
    "PHILOSOPHY.md":                   "PHILOSOPHY.md",
    "ROADMAP.md":                      "ROADMAP.md",
    "LICENSE":                         "LICENSE",
    ".gitignore":                      ".gitignore",

    # Specification (user adds manually from their spec file)
    "PIP_Specification_v2_2.md":       "spec/v2.2/PIP_Specification_v2_2.md",

    # Test vectors
    "pip-test-vectors.json":           "test-vectors/pip-test-vectors.json",

    # Reference — Python
    "pip_core.py":                     "reference/python/pip_core.py",
    "test_pip.py":                     "reference/python/test_pip.py",
    "pyproject.toml":                  "reference/python/pyproject.toml",

    # Reference — JavaScript
    "pip-core.js":                     "reference/javascript/pip-core.js",
    "test_pip.mjs":                    "reference/javascript/test_pip.mjs",
    "package.json":                    "reference/javascript/package.json",

    # OpenAPI
    "pip-api-v2.2.yaml":               "openapi/pip-api-v2.2.yaml",

    # Schemas
    "signed-feed.schema.json":         "schemas/signed-feed.schema.json",
    "dealer-listing.schema.json":      "schemas/dealer-listing.schema.json",
    "transfer-offer.schema.json":      "schemas/transfer-offer.schema.json",
    "discovery-index.schema.json":     "schemas/discovery-index.schema.json",
    "key-rotation.schema.json":        "schemas/key-rotation.schema.json",

    # Registry
    "carriers.json":                   "registry/carriers.json",

    # Deny lists
    "global-deny-list.json":           "deny-lists/global.json",

    # .well-known
    "pip-pubkey.json":                 ".well-known/pip-pubkey.json",

    # JSON-LD Context
    "pip-context-v2.json":             "contexts/pip/v2.json",

    # PRCs
    "PRC-TEMPLATE.md":                 "prc/PRC-TEMPLATE.md",
    "PRC-0001-did-pip-method.md":      "prc/PRC-0001-did-pip-method.md",
    "PRC-0002-batch-register.md":      "prc/PRC-0002-batch-register.md",

    # Scripts
    "generate-pid.py":                 "scripts/generate-pid.py",
    "sign-feed.py":                    "scripts/sign-feed.py",
    "validate-feed.py":                "scripts/validate-feed.py",
    "publish-feed.py":                 "scripts/publish-feed.py",
    "index-snapshot.py":               "scripts/index-snapshot.py",
    "verify-deny-list.py":             "scripts/verify-deny-list.py",

    # GitHub — Issue Templates
    "github-issue-config.yml":         ".github/ISSUE_TEMPLATE/config.yml",
    "github-bug-report.md":            ".github/ISSUE_TEMPLATE/bug-report.md",
    "github-new-carrier.md":           ".github/ISSUE_TEMPLATE/new-carrier.md",
    "github-protocol-change.md":       ".github/ISSUE_TEMPLATE/protocol-change.md",
    "github-deny-list-report.md":      ".github/ISSUE_TEMPLATE/deny-list-report.md",

    # GitHub — PR template and CI
    "PULL_REQUEST_TEMPLATE.md":        ".github/PULL_REQUEST_TEMPLATE.md",
    "ci.yml":                          ".github/workflows/ci.yml",
}

# ─── Directories to create ────────────────────────────────────────────────────
DIRS = [
    "spec/v2.2",
    "test-vectors",
    "reference/python",
    "reference/javascript",
    "openapi",
    "schemas",
    "registry",
    "deny-lists",
    ".well-known",
    "contexts/pip",
    "prc",
    "scripts",
    ".github/ISSUE_TEMPLATE",
    ".github/workflows",
]


def main():
    parser = argparse.ArgumentParser(description="PIP repo setup")
    parser.add_argument("--yes", "-y",  action="store_true", help="Skip confirmation")
    parser.add_argument("--dry-run",    action="store_true", help="Show plan, no changes")
    parser.add_argument("--dir",        default=".",          help="Target directory (default: current)")
    args = parser.parse_args()

    root = Path(args.dir).resolve()
    print(f"\n{'═'*60}")
    print(f"  PIP Protocol — Repository Setup")
    print(f"{'═'*60}")
    print(f"  Working directory: {root}\n")

    # ── Scan what's present ────────────────────────────────────────────────
    present  = {f: FILE_MAP[f] for f in FILE_MAP if (root / f).exists()}
    missing  = [f for f in FILE_MAP if f not in present]
    to_move  = present

    print(f"  Files found:   {len(present)}/{len(FILE_MAP)}")
    if missing:
        print(f"  Files missing: {len(missing)}")
        for m in missing:
            print(f"    ✗  {m}  →  {FILE_MAP[m]}")

    if not to_move:
        print("\n❌ No files to move. Place downloaded files in the current directory first.")
        sys.exit(1)

    print(f"\n  Plan:")
    for src, dst in sorted(to_move.items()):
        print(f"    {src:<45} →  {dst}")

    # ── Confirmation ───────────────────────────────────────────────────────
    if args.dry_run:
        print(f"\n  [DRY RUN] No files changed.")
        return

    if not args.yes:
        answer = input(f"\n  Proceed? [y/N] ").strip().lower()
        if answer != "y":
            print("  Cancelled.")
            return

    # ── Create directories ─────────────────────────────────────────────────
    print(f"\n  Creating directories...")
    for d in DIRS:
        path = root / d
        path.mkdir(parents=True, exist_ok=True)
        print(f"    📁  {d}")

    # ── Move files ─────────────────────────────────────────────────────────
    print(f"\n  Moving files...")
    moved = errors = 0

    for src_name, dst_rel in sorted(to_move.items()):
        src  = root / src_name
        dst  = root / dst_rel
        dst.parent.mkdir(parents=True, exist_ok=True)

        # Don't overwrite if src == dst (already in place)
        if src == dst:
            print(f"    ✓  {src_name}  (already in place)")
            moved += 1
            continue

        try:
            if dst.exists():
                bak = dst.with_suffix(dst.suffix + ".bak")
                shutil.move(str(dst), str(bak))
                print(f"    ⚠️  Backed up existing: {dst_rel}.bak")
            shutil.move(str(src), str(dst))
            print(f"    ✅  {src_name}  →  {dst_rel}")
            moved += 1
        except Exception as e:
            print(f"    ❌  {src_name}: {e}")
            errors += 1

    # ── Summary ────────────────────────────────────────────────────────────
    print(f"\n{'═'*60}")
    print(f"  Done: {moved} moved, {errors} errors, {len(missing)} not found")
    if missing:
        print(f"\n  Still needed (add manually):")
        for m in missing:
            print(f"    {m}  →  {FILE_MAP[m]}")
    print(f"\n  Your spec file:")
    print(f"    Copy PIP_Specification_v2_2.md  →  spec/v2.2/")
    print(f"{'═'*60}\n")


if __name__ == "__main__":
    main()
