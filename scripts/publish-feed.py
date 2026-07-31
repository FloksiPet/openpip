#!/usr/bin/env python3
"""
publish-feed.py — PIP Protocol v2.2 Feed Publisher
====================================================

Registers a new PID or notifies the index of a feed update.

Workflow after sign-feed.py:
  1. Upload signed feed JSON to your feed_url (manual or via --upload)
  2. Run this script to register/update in the PIP index

Usage:
  # Register a new PID (genesis feed, seq=1)
  python publish-feed.py --feed ./signed-feed.json --api-key YOUR_KEY

  # Notify index of a feed update (seq>1)
  python publish-feed.py --ping ./signed-feed.json --api-key YOUR_KEY

  # Register and ping in one step (auto-detects seq)
  python publish-feed.py --feed ./signed-feed.json --api-key YOUR_KEY --auto

  # Use sandbox for testing
  python publish-feed.py --feed ./signed-feed.json --api-key YOUR_KEY --sandbox

  # Read API key from environment variable
  export PIP_API_KEY=your_key_here
  python publish-feed.py --feed ./signed-feed.json

  # Verify the index accepted the feed
  python publish-feed.py --status 2QMbLiwWmfnoLDHB

Environment variables:
  PIP_API_KEY    API key (alternative to --api-key)
  PIP_INDEX_URL  Custom index URL (default: https://openpip.org/api/v1)
"""

import sys
import json
import os
import argparse
import urllib.request
import urllib.error
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(SCRIPT_DIR, "..", "reference", "python"))

try:
    from pip_core import derive_pid, verify, pubkey_to_hex
except ImportError:
    print("❌ Cannot import pip_core.")
    sys.exit(2)


# ─── Config ───────────────────────────────────────────────────────────────────

DEFAULT_INDEX  = "https://openpip.org/api/v1"
SANDBOX_INDEX  = "https://sandbox.openpip.org/api/v1"
USER_AGENT     = "PIP-Publisher/2.2 (python publish-feed.py)"


# ─── HTTP helpers ─────────────────────────────────────────────────────────────

def api_request(
    method: str,
    url: str,
    body: dict | None = None,
    api_key: str | None = None,
    timeout: int = 15,
) -> tuple[int, dict]:
    """
    Make an API request. Returns (status_code, response_json).
    Raises SystemExit on network errors.
    """
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body else None

    headers = {
        "User-Agent":   USER_AGENT,
        "Accept":       "application/json",
        "Content-Type": "application/json",
    }
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw  = r.read().decode("utf-8")
            code = r.status
    except urllib.error.HTTPError as e:
        raw  = e.read().decode("utf-8")
        code = e.code
    except urllib.error.URLError as e:
        print(f"❌ Network error: {e.reason}")
        sys.exit(2)
    except TimeoutError:
        print(f"❌ Request timed out after {timeout}s")
        sys.exit(2)

    try:
        return code, json.loads(raw)
    except json.JSONDecodeError:
        return code, {"raw": raw}


# ─── Feed loading ─────────────────────────────────────────────────────────────

def load_feed(path: str) -> dict:
    if not os.path.exists(path):
        print(f"❌ Feed file not found: {path}")
        sys.exit(2)
    with open(path, encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError as e:
            print(f"❌ Invalid JSON in {path}: {e}")
            sys.exit(2)


def quick_validate(feed: dict) -> list[str]:
    """Quick pre-flight checks before sending to API."""
    errors = []

    pid    = feed.get("pip:pid", "")
    pubkey = feed.get("pip:pubkey", "")
    nonce  = feed.get("pip:product_nonce", "")

    if not pid:
        errors.append("Missing pip:pid")
    if not feed.get("pip:signature"):
        errors.append("Missing pip:signature — did you run sign-feed.py?")
    if not feed.get("pip:feed_url", "").startswith("https://"):
        errors.append("pip:feed_url must be HTTPS — update your feed and re-sign")
    if pid and pubkey and nonce:
        if not verify(pid, pubkey, nonce):
            errors.append(f"pip:pid {pid!r} doesn't match derive_pid(pubkey, nonce)")

    return errors


# ─── Actions ──────────────────────────────────────────────────────────────────

def register_pid(feed: dict, index_url: str, api_key: str) -> bool:
    """POST /register — register a new PID (genesis feed)."""
    pid = feed.get("pip:pid")
    print(f"📤 Registering PID {pid} ...")

    url          = f"{index_url}/register"
    code, resp   = api_request("POST", url, body=feed, api_key=api_key)

    if code == 201:
        print(f"✅ PID {pid} registered successfully")
        print(f"   Access level: {resp.get('access_level', '?')}")
        print(f"   Created at:   {resp.get('created_at', '?')}")
        return True
    elif code == 400 and resp.get("code") == "pid_exists":
        print(f"ℹ️  PID {pid} already registered — use --ping to update")
        return True
    else:
        print(f"❌ Registration failed (HTTP {code})")
        print(f"   Error: {resp.get('error', 'unknown')}")
        print(f"   Code:  {resp.get('code', 'unknown')}")
        if resp.get("details"):
            print(f"   Details: {json.dumps(resp['details'], indent=4)}")
        return False


def ping_feed(feed: dict, index_url: str, api_key: str) -> bool:
    """POST /register/ping — notify index of feed update."""
    pid      = feed.get("pip:pid")
    feed_url = feed.get("pip:feed_url")
    seq      = feed.get("pip:seq")

    print(f"🔔 Pinging index for PID {pid} (seq={seq}) ...")
    print(f"   Feed URL: {feed_url}")

    url        = f"{index_url}/register/ping"
    body       = {"pid": pid, "feed_url": feed_url}
    code, resp = api_request("POST", url, body=body, api_key=api_key)

    if code == 202:
        eta = resp.get("crawl_eta_secs", "?")
        print(f"✅ Ping accepted — crawl scheduled in ~{eta}s")
        return True
    elif code == 429:
        print(f"⚠️  Rate limited — wait before pinging again")
        print(f"   Retry-After: {resp.get('retry_after', '?')}s")
        return False
    else:
        print(f"❌ Ping failed (HTTP {code})")
        print(f"   Error: {resp.get('error', 'unknown')}")
        return False


def check_status(pid: str, index_url: str, api_key: str | None) -> bool:
    """GET /p/{pid} — check if PID is indexed."""
    print(f"🔍 Checking index status for PID {pid} ...")

    url        = f"{index_url}/p/{pid}"
    code, resp = api_request("GET", url, api_key=api_key)

    if code == 200:
        seq      = resp.get("pip:seq", "?")
        status   = resp.get("pip:status", "?")
        signed   = resp.get("pip:signed_at", "?")
        feed_url = resp.get("pip:feed_url", "?")

        print(f"✅ PID {pid} is in the index")
        print(f"   seq:          {seq}")
        print(f"   status:       {status}")
        print(f"   signed_at:    {signed}")
        print(f"   feed_url:     {feed_url}")
        return True
    elif code == 404:
        print(f"⚠️  PID {pid} not found in index yet")
        print(f"   If you just registered, crawl may take up to 60 seconds")
        return False
    else:
        print(f"❌ Status check failed (HTTP {code})")
        return False


def wait_for_index(pid: str, index_url: str, api_key: str | None,
                   max_wait: int = 120, interval: int = 10) -> bool:
    """Poll until PID appears in index or timeout."""
    print(f"⏳ Waiting for {pid} to appear in index (max {max_wait}s) ...")
    elapsed = 0
    while elapsed < max_wait:
        time.sleep(interval)
        elapsed += interval

        url        = f"{index_url}/p/{pid}"
        code, resp = api_request("GET", url, api_key=api_key)
        if code == 200:
            print(f"✅ PID {pid} indexed after ~{elapsed}s")
            return True
        print(f"   Still waiting... ({elapsed}s / {max_wait}s)")

    print(f"⚠️  Timed out after {max_wait}s — check again with --status {pid}")
    return False


# ─── Main ─────────────────────────────────────────────────────────────────────

def get_api_key(args_key: str | None) -> str | None:
    key = args_key or os.environ.get("PIP_API_KEY")
    if not key:
        print("⚠️  No API key provided. Set --api-key or PIP_API_KEY env var.")
        print("   Get your key at: https://openpip.org/account/api-keys")
        print("   Proceeding without authentication (rate limits apply)")
    return key


def main():
    parser = argparse.ArgumentParser(
        description="PIP Protocol v2.2 — Feed Publisher",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Example: python publish-feed.py --feed ./signed.json --api-key YOUR_KEY"
    )

    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--feed", metavar="FILE",
                        help="Signed feed JSON to register (seq=1) or auto-detect action")
    action.add_argument("--ping", metavar="FILE",
                        help="Signed feed JSON to ping (update notification)")
    action.add_argument("--status", metavar="PID",
                        help="Check index status for a PID")

    parser.add_argument("--api-key", metavar="KEY",
                        help="API key (or set PIP_API_KEY env var)")
    parser.add_argument("--sandbox", action="store_true",
                        help=f"Use sandbox index: {SANDBOX_INDEX}")
    parser.add_argument("--index-url", metavar="URL",
                        help=f"Custom index URL (default: {DEFAULT_INDEX})")
    parser.add_argument("--auto", action="store_true",
                        help="With --feed: auto-detect register vs ping based on seq")
    parser.add_argument("--wait", action="store_true",
                        help="Wait until PID appears in index after registering")

    args     = parser.parse_args()
    api_key  = get_api_key(args.api_key)
    index_url = (
        args.index_url or
        (SANDBOX_INDEX if args.sandbox else DEFAULT_INDEX)
    ).rstrip("/")

    if args.sandbox:
        print(f"⚠️  SANDBOX MODE — {index_url}")

    print(f"📡 Index: {index_url}\n")

    # ── Status check ──────────────────────────────────────────────────────────
    if args.status:
        sys.exit(0 if check_status(args.status, index_url, api_key) else 1)

    # ── Load and validate feed ────────────────────────────────────────────────
    feed_path = args.feed or args.ping
    feed      = load_feed(feed_path)
    pid       = feed.get("pip:pid", "?")
    seq       = feed.get("pip:seq", 0)

    print(f"📋 Feed loaded: PID={pid} seq={seq} status={feed.get('pip:status')}")

    errors = quick_validate(feed)
    if errors:
        print(f"\n❌ Pre-flight validation failed:")
        for e in errors:
            print(f"   • {e}")
        sys.exit(1)
    print("✓  Pre-flight checks passed\n")

    # ── Execute action ────────────────────────────────────────────────────────
    success = False

    if args.ping:
        success = ping_feed(feed, index_url, api_key)

    elif args.feed:
        if args.auto:
            if seq == 1:
                success = register_pid(feed, index_url, api_key)
            else:
                print(f"ℹ️  seq={seq} → using ping (not register)")
                success = ping_feed(feed, index_url, api_key)
        else:
            if seq == 1:
                success = register_pid(feed, index_url, api_key)
            else:
                print(f"ℹ️  seq={seq} > 1 → this looks like an update, not a genesis feed")
                print(f"   Use --ping for updates, or --auto to auto-detect")
                print(f"   Proceeding with register (will fail if PID exists)")
                success = register_pid(feed, index_url, api_key)

    # ── Wait for index if requested ───────────────────────────────────────────
    if success and args.wait and pid != "?":
        print()
        wait_for_index(pid, index_url, api_key)

    # ── Summary ───────────────────────────────────────────────────────────────
    print(f"\n{'─' * 50}")
    if success:
        print(f"  ✅ Done. Verify: python publish-feed.py --status {pid}")
        print(f"  🌐 Public URL: {index_url.replace('/api/v1', '')}/p/{pid}")
    else:
        print(f"  ❌ Failed. Check errors above.")
    print()

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
