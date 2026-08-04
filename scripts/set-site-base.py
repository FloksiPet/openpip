#!/usr/bin/env python3
"""
set-site-base.py — switch the canonical site base URL in one command.

Why this exists
---------------
The site is currently served from GitHub Pages and will later move to
openpip.org (while GitHub Pages stays as a mirror). The *canonical* base URL
appears in a handful of SEO-critical places. If they disagree with where the
site is actually served, search engines are told to index an address that does
not answer — the site de-indexes itself.

This script rewrites exactly those places and nothing else.

What it does NOT touch
----------------------
API endpoint examples such as `https://openpip.org/p/{pid}` or
`https://openpip.org/verify/{pid}` inside documentation and code samples.
Those describe the *protocol index* (spec §22), not the website, and they are
governed by the roadmap — not by where the marketing site happens to live.

The canonical tag
-----------------
`<link rel="canonical">` is deliberately ABSENT while the project is served
only from GitHub Pages. Reasoning:

  canonical → a domain that does not resolve  = harmful (search engines are
      told the real page lives somewhere that answers nothing)
  no canonical                                = safe; the crawled URL is used
  canonical → the live address                = marginal gain today

It becomes genuinely important the day openpip.org and GitHub Pages serve the
same content from two addresses — that is real duplicate content, and canonical
is how you say which one wins. So it is reserved for openpip.org:

  python3 scripts/set-site-base.py https://openpip.org --canonical

`og:url` is different and is always kept pointing at a live address: it drives
link previews in Telegram, Facebook and X, which break on a dead URL.

Usage
-----
  python3 scripts/set-site-base.py --show
  python3 scripts/set-site-base.py https://openpip.org --canonical
  python3 scripts/set-site-base.py https://openpip.org --dry-run
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
STATE = REPO / "scripts" / "site-base.json"

# Every base the site has ever been served from. Any of these is recognised and
# replaced, which makes the script idempotent and safe to re-run.
KNOWN_BASES = [
    "https://openpip.org",
    "https://pip-protocol.github.io/pip-protocol",
    "https://floksipet.github.io/openpip",
]

# (path, regex) — group 1 and group 3 are preserved, group 2 is the URL rewritten.
TARGETS: list[tuple[str, str]] = [
    ("site/index.html", r'(<link rel="canonical" href=")([^"]+)(">)'),
    ("site/index.html", r'(<meta property="og:url" content=")([^"]+)(">)'),
    ("site/getting-started.html", r'(<link rel="canonical" href=")([^"]+)(">)'),
    ("site/getting-started.html", r'(<meta property="og:url" content=")([^"]+)(">)'),
    ("site/pip-studio.html", r'(<link rel="canonical" href=")([^"]+)(">)'),
    ("site/pip-studio.html", r'(<meta property="og:url" content=")([^"]+)(">)'),
    ("site/openpip-docs.html", r'(<link rel="canonical" href=")([^"]+)(">)'),
    ("site/openpip-docs.html", r'(<meta property="og:url" content=")([^"]+)(">)'),
    ("site/openpip-dealer.html", r'(<link rel="canonical" href=")([^"]+)(">)'),
    ("site/openpip-dealer.html", r'(<meta property="og:url" content=")([^"]+)(">)'),
    ("site/sitemap.xml", r"(<loc>)([^<]+)(</loc>)"),
    ("site/robots.txt", r"(Sitemap: )(\S+)()"),
    ("reference/javascript/package.json", r'("homepage": ")([^"]+)(")'),
    ("reference/python/pyproject.toml", r'(Homepage      = ")([^"]+)(")'),
    ("reference/python/pyproject.toml", r'(Documentation = ")([^"]+)(")'),
]


def strip_base(url: str) -> str | None:
    """Return the path part of `url` if it sits under a known base, else None."""
    for base in KNOWN_BASES:
        if url == base:
            return ""
        if url.startswith(base + "/"):
            return url[len(base) :]
    return None


SITE_PAGES = [
    "site/index.html",
    "site/getting-started.html",
    "site/pip-studio.html",
    "site/openpip-docs.html",
    "site/openpip-dealer.html",
]
CANONICAL_RE = re.compile(r'^[ \t]*<link rel="canonical" href="[^"]*">[ \t]*\r?\n', re.M)
# Every page places the canonical tag directly above this line — a stable anchor.
ANCHOR = '<meta name="robots" content="index, follow">'


def read_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"base": KNOWN_BASES[0], "canonical": True}


def apply_canonical(base: str, enabled: bool, dry_run: bool) -> int:
    """Insert or remove <link rel="canonical"> across the site pages."""
    changed = 0
    for rel in SITE_PAGES:
        path = REPO / rel
        if not path.exists():
            continue
        text = original = path.read_text(encoding="utf-8")
        text = CANONICAL_RE.sub("", text)  # always drop, then re-add if wanted

        if enabled:
            tail = "/" if rel.endswith("index.html") else "/" + Path(rel).name
            tag = f'<link rel="canonical" href="{base}{tail}">\n'
            if ANCHOR in text:
                text = text.replace(ANCHOR, tag + ANCHOR, 1)
            else:
                print(f"⚠  {rel}: anchor {ANCHOR!r} not found — canonical not inserted")
                continue

        if text != original:
            changed += 1
            action = "add" if enabled else "remove"
            print(f"  {rel}\n    {action} canonical")
            if not dry_run:
                path.write_text(text, encoding="utf-8")
    return changed


def main() -> int:
    ap = argparse.ArgumentParser(description="Switch the site base URL.")
    ap.add_argument("base", nargs="?", help="New base URL, e.g. https://openpip.org")
    ap.add_argument("--dry-run", action="store_true", help="Show changes, write nothing")
    ap.add_argument("--show", action="store_true", help="Print current settings and exit")
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--canonical", dest="canonical", action="store_true", default=None,
                       help="Emit <link rel=canonical> pointing at the base (use once the domain is live)")
    group.add_argument("--no-canonical", dest="canonical", action="store_false",
                       help="Remove <link rel=canonical> entirely (default while on GitHub Pages)")
    args = ap.parse_args()

    state = read_state()
    if args.show or not args.base:
        print(json.dumps(state, indent=2))
        return 0

    new_base = args.base.rstrip("/")
    if not new_base.startswith("https://"):
        print(f"error: base must start with https:// — got {new_base!r}", file=sys.stderr)
        return 2

    changed = 0
    touched: set[str] = set()

    for rel, pattern in TARGETS:
        path = REPO / rel
        if not path.exists():
            print(f"⚠  missing, skipped: {rel}")
            continue
        text = path.read_text(encoding="utf-8")

        def repl(m: re.Match[str]) -> str:
            nonlocal changed
            tail = strip_base(m.group(2))
            if tail is None:  # not a site URL (e.g. an API example) — leave alone
                return m.group(0)
            fresh = new_base + tail
            if fresh != m.group(2):
                changed += 1
                touched.add(rel)
                print(f"  {rel}\n    − {m.group(2)}\n    + {fresh}")
            return m.group(1) + fresh + m.group(3)

        updated = re.sub(pattern, repl, text)
        if updated != text and not args.dry_run:
            path.write_text(updated, encoding="utf-8")

    want_canonical = state.get("canonical", True) if args.canonical is None else args.canonical
    changed += apply_canonical(new_base, want_canonical, args.dry_run)

    if not args.dry_run:
        STATE.write_text(
            json.dumps({"base": new_base, "canonical": want_canonical}, indent=2) + "\n",
            encoding="utf-8",
        )

    verb = "would change" if args.dry_run else "changed"
    print(f"\n{verb} {changed} item(s) → base {new_base}, canonical {'on' if want_canonical else 'off'}")
    if not args.dry_run:
        print("Now run:  python3 tests/test_links.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
