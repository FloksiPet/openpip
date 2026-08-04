#!/usr/bin/env python3
"""
test_links.py — guards the repository against broken and inconsistent links.

Three failure modes this catches, all of which were present before Step 1:

  1. Links pointing at a repository that does not exist (every "read the spec"
     button on the site was a 404).
  2. `canonical` / `og:url` / `sitemap.xml` / `robots.txt` disagreeing with the
     address the site is actually served from — which tells search engines to
     index a dead address, de-indexing the site.
  3. Relative links inside site/*.html pointing at files that are not there.

Offline by default (structural checks only) so it is deterministic in CI.
Pass --online to additionally resolve every external URL over the network.

Usage:
  python3 tests/test_links.py
  python3 tests/test_links.py --online
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

REPO = Path(__file__).resolve().parent.parent
STATE = REPO / "scripts" / "site-base.json"

TEXT_SUFFIXES = {".md", ".html", ".json", ".yaml", ".yml", ".toml", ".py", ".js", ".mjs", ".txt", ".xml"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", "archive"}
# Files that list *historical* addresses on purpose — scanning them for live
# URLs would flag the very history they exist to remember.
SKIP_FILES = {"scripts/set-site-base.py", "tests/test_links.py", "CHANGELOG.md"}

URL_RE = re.compile(r"https?://[^\s\"'<>)\]}`,\\]+")

# Hosts that are placeholders in examples and are never expected to resolve.
EXAMPLE_HOSTS = {
    "yourdomain.com", "yourdomain.ua", "maria-studio.ua", "keramika-nova.ua",
    "keramika.ua", "dronex.ua", "myshop.ua", "shop.ua", "example.com",
    "spam-feeds.example.com", "domain.com", "your-shop.myshopify.com",
    "майстриня.com",
}

failures: list[str] = []
checks = 0


def fail(msg: str) -> None:
    failures.append(msg)


def ok(label: str) -> None:
    global checks
    checks += 1
    print(f"  ✓ {label}")


def iter_files():
    for p in sorted(REPO.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in TEXT_SUFFIXES:
            continue
        rel = p.relative_to(REPO)
        if any(part in SKIP_DIRS for part in rel.parts) or rel.as_posix() in SKIP_FILES:
            continue
        yield p


def site_state() -> dict:
    if not STATE.exists():
        fail("scripts/site-base.json is missing — run scripts/set-site-base.py")
        return {"base": "", "canonical": False}
    return json.loads(STATE.read_text())


def site_base() -> str:
    return site_state().get("base", "").rstrip("/")


# ── 1. Every GitHub link belongs to the project's org ────────────────────────
# Owners that are deliberately fictional (copy-paste templates telling a
# contributor where to put *their own* repository).
PLACEHOLDER_OWNERS = {"you", "yourname", "your-org"}
ORG = "pip-protocol"

# Sibling repositories inside the org that the spec references but that are not
# this repository. They must exist — checked for real by --online.
sibling_repos: dict[str, list[str]] = {}


def test_repo_slug_owner() -> None:
    """Every github.com/<owner>/<repo> link must be owned by the project org."""
    pattern = re.compile(r"github(?:usercontent)?\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)")
    bad: dict[str, list[str]] = {}
    for p in iter_files():
        where = str(p.relative_to(REPO))
        for owner, repo in pattern.findall(p.read_text(encoding="utf-8", errors="ignore")):
            repo = repo.removesuffix(".git")
            if owner in PLACEHOLDER_OWNERS:
                continue
            if owner != ORG:
                bad.setdefault(f"{owner}/{repo}", []).append(where)
            elif repo != ORG:
                sibling_repos.setdefault(f"{owner}/{repo}", []).append(where)
    if bad:
        for slug, files in sorted(bad.items()):
            fail(f"link to a repo outside the org: github.com/{slug} in {', '.join(sorted(set(files))[:4])}")
    else:
        ok(f"every GitHub link is owned by github.com/{ORG}")
    if sibling_repos:
        names = ", ".join(sorted(sibling_repos))
        print(f"    ℹ sibling repos referenced (existence verified with --online): {names}")


# ── 2. Canonical base agrees everywhere ──────────────────────────────────────
def test_canonical_base_consistent() -> None:
    base = site_base()
    if not base:
        return
    # canonical is optional: while the project lives only on GitHub Pages it is
    # deliberately absent (a canonical pointing at an unregistered domain tells
    # search engines to index nothing). When present it MUST match the base.
    want_canonical = site_state().get("canonical", False)
    n_canonical = sum(
        len(re.findall(r'<link rel="canonical"', p.read_text(encoding="utf-8", errors="ignore")))
        for p in (REPO / "site").glob("*.html")
    )
    if want_canonical and n_canonical == 0:
        fail("site-base.json says canonical is on, but no page emits it")
    elif not want_canonical and n_canonical:
        fail(f"site-base.json says canonical is off, but {n_canonical} page(s) still emit it")
    else:
        ok(f"canonical is {'present' if want_canonical else 'absent'} as configured "
           f"({n_canonical} tag(s)) — reserved for openpip.org")

    found: dict[str, str] = {}
    patterns = {
        "canonical": r'<link rel="canonical" href="([^"]+)"',
        "og:url": r'<meta property="og:url" content="([^"]+)"',
        "sitemap <loc>": r"<loc>([^<]+)</loc>",
        "robots Sitemap:": r"Sitemap: (\S+)",
    }
    for p in (REPO / "site").rglob("*"):
        if not p.is_file():
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        for label, pat in patterns.items():
            for url in re.findall(pat, text):
                if not url.startswith(base + "/") and url.rstrip("/") != base:
                    found[f"{p.relative_to(REPO)} [{label}]"] = url
    if found:
        for where, url in sorted(found.items()):
            fail(f"{where} = {url} — does not match deploy base {base}")
    else:
        ok(f"canonical / og:url / sitemap / robots all on {base}")


# ── 3. Relative links inside the site resolve to real files ──────────────────
def test_site_relative_links() -> None:
    missing: list[str] = []
    href_re = re.compile(r'(?:href|src)="(\./[^"#?]+|[a-zA-Z0-9_./-]+\.(?:html|css|js|json|xml|txt|png|jpg|svg))(?:[#?][^"]*)?"')
    site = REPO / "site"
    for p in site.glob("*.html"):
        for rel in href_re.findall(p.read_text(encoding="utf-8", errors="ignore")):
            if rel.startswith(("http", "//", "mailto:", "data:")):
                continue
            target = (p.parent / rel).resolve()
            if not target.exists():
                missing.append(f"{p.relative_to(REPO)} → {rel}")
    if missing:
        for m in missing:
            fail(f"dead relative link: {m}")
    else:
        ok("all relative links in site/*.html resolve")


# ── 4. No links to the domain we do not own yet ──────────────────────────────
def test_no_unowned_domain_as_site_base() -> None:
    """openpip.org may appear as a *protocol/API* example, never as the site base."""
    base = site_base()
    offenders: list[str] = []
    for p in (REPO / "site").rglob("*"):
        if not p.is_file():
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        for pat in (r'<link rel="canonical" href="([^"]+)"', r'<meta property="og:url" content="([^"]+)"', r"<loc>([^<]+)</loc>", r"Sitemap: (\S+)"):
            for url in re.findall(pat, text):
                if urlparse(url).netloc == "openpip.org":
                    offenders.append(f"{p.relative_to(REPO)} → {url}")
    if offenders:
        for o in offenders:
            fail(f"site base still points at an unregistered domain: {o}")
    else:
        ok("no SEO tag points at openpip.org while it is unregistered")


# ── 5. Optional: resolve external URLs over the network ──────────────────────
# Hosts whose availability is not this project's responsibility, or that do not
# exist yet by design. Unreachable ones are reported, never failed on.
#   openpip.org — the protocol index. Not deployed yet; tracked by the roadmap,
#                 not by a link checker. Its status is Step 2's subject.
NOT_OUR_UPTIME = {"openpip.org", "sandbox.openpip.org", "pform.org", "pform.example"}
THIRD_PARTY_SUFFIXES = (
    "novaposhta.ua", "ukrposhta.ua", "dhl.com", "ups.com", "meest.com",
    "justin.ua", "rozetka.com.ua", "gs1.org", "schema.org", "google.com",
)


# Transient conditions produced by rate-limiting or a flaky hop. Retrying these
# matters: a link checker that fails at random trains everyone to ignore it.
TRANSIENT = ("TimeoutError", "RemoteDisconnected", "ConnectionResetError",
             "IncompleteRead", "BadStatusLine", "URLError")


def _probe(url: str, attempts: int = 3) -> str | None:
    """Return an error label, or None when the URL resolves."""
    import time
    import urllib.error
    import urllib.request

    label: str | None = None
    for attempt in range(attempts):
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "pip-protocol-link-check"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return None if r.status < 400 else str(r.status)
        except urllib.error.HTTPError as e:
            if e.code in (403, 405, 429):  # bot-blocked / HEAD unsupported ≠ dead
                return None
            return str(e.code)  # a real HTTP status — no point retrying
        except Exception as e:  # noqa: BLE001 — DNS failure, timeout, TLS
            label = type(e).__name__
            if label not in TRANSIENT or attempt == attempts - 1:
                return label
            time.sleep(1.5 * (attempt + 1))  # back off, then retry
    return label


def test_online() -> None:
    ours: dict[str, str] = {}
    theirs: dict[str, str] = {}
    base_host = urlparse(site_base()).netloc

    for p in iter_files():
        where = str(p.relative_to(REPO))
        for url in URL_RE.findall(p.read_text(encoding="utf-8", errors="ignore")):
            url = url.rstrip(".,;:")
            host = urlparse(url).netloc
            if not host or "{" in url or "$" in url or "%s" in url or "<" in url:
                continue
            if host in EXAMPLE_HOSTS or host.endswith(".example.com") or "yourdomain" in host or "yourserver" in host or "your-" in host:
                continue
            is_ours = host in {"github.com", "raw.githubusercontent.com", base_host} and ORG in url
            (ours if is_ours else theirs).setdefault(url, where)

    print(f"  … resolving {len(ours)} project URLs + {len(theirs)} external URLs")

    dead_ours = [(u, w, e) for u, w in sorted(ours.items()) if (e := _probe(u))]
    if dead_ours:
        for u, w, e in dead_ours:
            fail(f"OUR link is dead [{e}]: {u}  ({w})")
    else:
        ok(f"all {len(ours)} project-owned URLs resolve")

    # Everything else: informational only.
    report: list[str] = []
    for u, w in sorted(theirs.items()):
        host = urlparse(u).netloc
        if host in NOT_OUR_UPTIME or host.endswith(tuple(THIRD_PARTY_SUFFIXES)):
            continue
        if e := _probe(u):
            report.append(f"{e} {u}  ({w})")
    if report:
        print(f"\n  ℹ {len(report)} third-party URL(s) did not respond (not a build failure):")
        for r in report:
            print(f"      {r}")
    else:
        ok("all third-party URLs resolve")

    pending = sum(1 for u in theirs if urlparse(u).netloc in NOT_OUR_UPTIME)
    print(f"\n  ℹ {pending} reference(s) to services that are not deployed yet "
          f"(openpip.org / pform.org) — see ROADMAP, addressed in Step 2")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--online", action="store_true", help="also resolve external URLs over the network")
    args = ap.parse_args()

    print("─" * 60)
    print("  Link and canonical-URL checks")
    print("─" * 60)

    test_repo_slug_owner()
    test_canonical_base_consistent()
    test_site_relative_links()
    test_no_unowned_domain_as_site_base()
    if args.online:
        test_online()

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
