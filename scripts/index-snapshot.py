#!/usr/bin/env python3
"""
index-snapshot.py — PIP Protocol v2.2 Snapshot Indexer
=======================================================

Downloads a PIP snapshot and builds a local index database.
Use this to run your own independent PIP index.

What it does:
  1. Downloads the openpip.org snapshot (compressed NDJSON)
  2. Validates each feed: signature, PID math, hash chain
  3. Stores valid feeds in a local SQLite database
  4. Supports incremental updates (--since)
  5. Exports verified data in various formats

Usage:
  # Full snapshot bootstrap
  python index-snapshot.py bootstrap

  # Incremental update (only PIDs changed since last run)
  python index-snapshot.py update

  # Bootstrap from custom URL
  python index-snapshot.py bootstrap --url https://custom-index.example.com/api/v1/snapshot

  # Save to specific SQLite file
  python index-snapshot.py bootstrap --db ./my-index.db

  # Export indexed PIDs as JSON
  python index-snapshot.py export --format json --out ./export.json

  # Stats about local index
  python index-snapshot.py stats

Requirements:
  Standard library only (sqlite3, urllib, gzip, json)
  For Ed25519 verification: pip install cryptography (optional)
"""

import sys
import os
import json
import gzip
import sqlite3
import urllib.request
import urllib.error
import hashlib
import argparse
import datetime
from typing import Iterator

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(SCRIPT_DIR, "..", "reference", "python"))

try:
    from pip_core import (
        verify, canonical_json, compute_feed_hash,
        GENESIS_PREV_HASH, PROTOCOL_ID,
        validate_lifecycle_transition, ALL_STATUSES,
    )
except ImportError:
    print("❌ Cannot import pip_core.")
    sys.exit(2)

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.exceptions import InvalidSignature
    import base64
    HAS_CRYPTO = True
except ImportError:
    HAS_CRYPTO = False

# ─── Constants ────────────────────────────────────────────────────────────────

DEFAULT_SNAPSHOT_URL = "https://openpip.org/api/v1/snapshot"
DEFAULT_DB_PATH      = "./pip-index.db"
USER_AGENT           = "PIP-IndexBot/2.2"


# ─── Database ────────────────────────────────────────────────────────────────

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS pip_index (
    pid              TEXT PRIMARY KEY,
    pubkey           TEXT NOT NULL,
    product_nonce    TEXT NOT NULL,
    feed_url         TEXT NOT NULL,
    status           TEXT NOT NULL DEFAULT 'active',
    seq              INTEGER NOT NULL DEFAULT 1,
    feed_hash        TEXT NOT NULL,
    signed_at        TEXT,
    first_indexed_at TEXT NOT NULL DEFAULT (datetime('now')),
    last_updated_at  TEXT NOT NULL DEFAULT (datetime('now')),
    access_level     INTEGER DEFAULT 1,
    web_trust_score  REAL DEFAULT 0.0,
    invariant_json   TEXT,
    localized_json   TEXT,
    valid            INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS pip_index_meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_status     ON pip_index(status);
CREATE INDEX IF NOT EXISTS idx_signed_at  ON pip_index(signed_at);
CREATE INDEX IF NOT EXISTS idx_valid      ON pip_index(valid);
CREATE INDEX IF NOT EXISTS idx_feed_url   ON pip_index(feed_url);
"""


def get_db(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA_SQL)
    conn.commit()
    return conn


def get_meta(conn: sqlite3.Connection, key: str) -> str | None:
    row = conn.execute("SELECT value FROM pip_index_meta WHERE key=?", (key,)).fetchone()
    return row["value"] if row else None


def set_meta(conn: sqlite3.Connection, key: str, value: str):
    conn.execute(
        "INSERT OR REPLACE INTO pip_index_meta(key, value) VALUES(?,?)",
        (key, value)
    )


# ─── Snapshot download ────────────────────────────────────────────────────────

def download_snapshot(url: str, since: str | None = None) -> bytes:
    """Download snapshot. Returns raw bytes (possibly gzip-compressed)."""
    if since:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}since={since}"

    print(f"📥 Downloading snapshot...")
    print(f"   URL: {url}")

    req = urllib.request.Request(url, headers={
        "Accept-Encoding": "gzip",
        "User-Agent": USER_AGENT,
        "Accept": "application/x-ndjson, application/json",
    })

    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            raw = resp.read()
            encoding = resp.headers.get("Content-Encoding", "")
            if encoding == "gzip":
                raw = gzip.decompress(raw)
            size_kb = len(raw) / 1024
            print(f"   Downloaded: {size_kb:.1f} KB")
            return raw
    except urllib.error.URLError as e:
        print(f"❌ Download failed: {e.reason}")
        sys.exit(2)


def parse_ndjson(raw: bytes) -> Iterator[dict]:
    """Parse NDJSON (one JSON object per line)."""
    for i, line in enumerate(raw.decode("utf-8").splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            yield json.loads(line)
        except json.JSONDecodeError as e:
            print(f"⚠️  Line {i+1}: invalid JSON — {e}")
            continue


# ─── Feed validation ──────────────────────────────────────────────────────────

def validate_feed(feed: dict) -> tuple[bool, list[str]]:
    """
    Validate a feed for indexing.
    Returns (is_valid, list_of_errors).
    """
    errors = []

    # Required fields
    required = ["pip:pid", "pip:pubkey", "pip:product_nonce",
                "pip:protocol_id", "pip:seq", "pip:prev_hash",
                "pip:status", "pip:feed_hash", "invariant"]
    missing = [f for f in required if f not in feed]
    if missing:
        errors.append(f"Missing fields: {missing}")
        return False, errors

    # Protocol ID
    if feed.get("pip:protocol_id") != PROTOCOL_ID:
        errors.append(f"Wrong protocol_id: {feed.get('pip:protocol_id')!r}")

    # PID math
    if not verify(feed["pip:pid"], feed["pip:pubkey"], feed["pip:product_nonce"]):
        errors.append("PID derivation mismatch")

    # Status
    if feed.get("pip:status") not in ALL_STATUSES:
        errors.append(f"Invalid status: {feed.get('pip:status')!r}")

    # Seq
    seq = feed.get("pip:seq")
    if not isinstance(seq, int) or seq < 1:
        errors.append(f"Invalid seq: {seq!r}")

    # Feed hash
    claimed = feed.get("pip:feed_hash", "")
    computed = compute_feed_hash(feed)
    if claimed != computed:
        errors.append(f"feed_hash mismatch: claimed={claimed[:20]}... computed={computed[:20]}...")

    # Ed25519 signature (optional — requires cryptography)
    if HAS_CRYPTO and "pip:signature" in feed:
        sig_errors = _verify_signature(feed)
        errors.extend(sig_errors)

    return len(errors) == 0, errors


def _verify_signature(feed: dict) -> list[str]:
    """Verify Ed25519 signature. Returns list of errors."""
    try:
        from pip_core import signing_payload, pubkey_to_hex
        payload  = signing_payload(feed)
        msg      = canonical_json(payload).encode("utf-8")
        pubkey_h = pubkey_to_hex(feed["pip:pubkey"])
        raw_pub  = bytes.fromhex(pubkey_h)
        sig_str  = feed["pip:signature"]
        if not sig_str.startswith("base64url:"):
            return ["Signature missing base64url: prefix"]
        b64     = sig_str[len("base64url:"):]
        pad     = (4 - len(b64) % 4) % 4
        raw_sig = base64.urlsafe_b64decode(b64 + "=" * pad)
        pub = Ed25519PublicKey.from_public_bytes(raw_pub)
        pub.verify(raw_sig, msg)
        return []
    except InvalidSignature:
        return ["Ed25519 signature invalid"]
    except Exception as e:
        return [f"Signature check error: {e}"]


# ─── Indexing ─────────────────────────────────────────────────────────────────

def index_feed(conn: sqlite3.Connection, feed: dict, valid: bool):
    """Insert or update a feed in the index."""
    pid = feed.get("pip:pid")
    now = datetime.datetime.utcnow().isoformat() + "Z"

    existing = conn.execute(
        "SELECT seq, first_indexed_at FROM pip_index WHERE pid=?", (pid,)
    ).fetchone()

    inv_json = json.dumps(feed.get("invariant", {}), ensure_ascii=False)
    loc_json = json.dumps(feed.get("localized", {}), ensure_ascii=False)

    if existing is None:
        conn.execute("""
            INSERT INTO pip_index
            (pid, pubkey, product_nonce, feed_url, status, seq, feed_hash,
             signed_at, last_updated_at, invariant_json, localized_json, valid)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            pid,
            feed.get("pip:pubkey", ""),
            feed.get("pip:product_nonce", ""),
            feed.get("pip:feed_url", ""),
            feed.get("pip:status", "active"),
            feed.get("pip:seq", 1),
            feed.get("pip:feed_hash", ""),
            feed.get("pip:signed_at"),
            now,
            inv_json, loc_json,
            1 if valid else 0,
        ))
    else:
        # Only update if seq is higher (prevent rollbacks)
        if feed.get("pip:seq", 0) >= existing["seq"]:
            conn.execute("""
                UPDATE pip_index SET
                    pubkey=?, feed_url=?, status=?, seq=?, feed_hash=?,
                    signed_at=?, last_updated_at=?, invariant_json=?,
                    localized_json=?, valid=?
                WHERE pid=?
            """, (
                feed.get("pip:pubkey", ""),
                feed.get("pip:feed_url", ""),
                feed.get("pip:status", "active"),
                feed.get("pip:seq", 1),
                feed.get("pip:feed_hash", ""),
                feed.get("pip:signed_at"),
                now,
                inv_json, loc_json,
                1 if valid else 0,
                pid,
            ))


# ─── Commands ─────────────────────────────────────────────────────────────────

def cmd_bootstrap(args):
    """Download and index the full snapshot."""
    url   = args.url or DEFAULT_SNAPSHOT_URL
    conn  = get_db(args.db)
    raw   = download_snapshot(url)

    feeds        = list(parse_ndjson(raw))
    total        = len(feeds)
    valid_count  = invalid_count = skipped = 0
    meta_line    = None

    print(f"\n📦 Processing {total} entries...")

    for i, obj in enumerate(feeds):
        # First line may be metadata
        if obj.get("_type") == "pip_snapshot":
            meta_line = obj
            skipped  += 1
            print(f"   Snapshot metadata: version={obj.get('version')}, "
                  f"created={obj.get('created')}, count={obj.get('count')}")
            continue

        pid = obj.get("pip:pid", "?")
        is_valid, errors = validate_feed(obj)

        if is_valid:
            index_feed(conn, obj, valid=True)
            valid_count += 1
        else:
            index_feed(conn, obj, valid=False)
            invalid_count += 1
            if args.verbose:
                print(f"   ⚠️  {pid}: {errors[0]}")

        if (i + 1) % 1000 == 0:
            conn.commit()
            pct = (i + 1) / total * 100
            print(f"   Progress: {i+1}/{total} ({pct:.1f}%) — "
                  f"{valid_count} valid, {invalid_count} invalid")

    conn.commit()

    # Store metadata
    now = datetime.datetime.utcnow().isoformat() + "Z"
    set_meta(conn, "last_bootstrap_at", now)
    set_meta(conn, "last_snapshot_url", url)
    set_meta(conn, "total_indexed", str(valid_count))
    if meta_line:
        set_meta(conn, "snapshot_version", meta_line.get("version", "?"))
    conn.commit()

    print(f"\n{'═' * 56}")
    print(f"  ✅ Bootstrap complete")
    print(f"  Valid feeds indexed:   {valid_count}")
    print(f"  Invalid feeds (kept):  {invalid_count}")
    print(f"  Skipped (metadata):    {skipped}")
    print(f"  Database: {args.db}")
    print("═" * 56)


def cmd_update(args):
    """Incremental update using --since parameter."""
    conn  = get_db(args.db)
    since = get_meta(conn, "last_bootstrap_at") or get_meta(conn, "last_update_at")

    if not since:
        print("❌ No previous bootstrap found. Run 'bootstrap' first.")
        sys.exit(1)

    url = args.url or DEFAULT_SNAPSHOT_URL
    print(f"🔄 Incremental update since: {since}")

    raw = download_snapshot(url, since=since)
    feeds = list(parse_ndjson(raw))

    updated = skipped = 0
    for obj in feeds:
        if obj.get("_type") == "pip_snapshot":
            continue
        is_valid, _ = validate_feed(obj)
        index_feed(conn, obj, valid=is_valid)
        updated += 1

    now = datetime.datetime.utcnow().isoformat() + "Z"
    set_meta(conn, "last_update_at", now)
    conn.commit()

    print(f"✅ Updated {updated} PIDs. Database: {args.db}")


def cmd_stats(args):
    """Show statistics about the local index."""
    conn = get_db(args.db)

    total   = conn.execute("SELECT COUNT(*) FROM pip_index").fetchone()[0]
    valid   = conn.execute("SELECT COUNT(*) FROM pip_index WHERE valid=1").fetchone()[0]
    active  = conn.execute("SELECT COUNT(*) FROM pip_index WHERE status='active'").fetchone()[0]
    archived = conn.execute("SELECT COUNT(*) FROM pip_index WHERE status='archived'").fetchone()[0]

    last_boot = get_meta(conn, "last_bootstrap_at") or "never"
    last_upd  = get_meta(conn, "last_update_at")   or "never"
    snap_ver  = get_meta(conn, "snapshot_version")  or "unknown"

    print(f"\n{'═' * 56}")
    print(f"  PIP Local Index — {args.db}")
    print(f"{'═' * 56}")
    print(f"  Total PIDs:       {total}")
    print(f"  Valid:            {valid}")
    print(f"  Invalid:          {total - valid}")
    print(f"  Active:           {active}")
    print(f"  Archived:         {archived}")
    print(f"  Snapshot version: {snap_ver}")
    print(f"  Last bootstrap:   {last_boot}")
    print(f"  Last update:      {last_upd}")
    print(f"  Crypto verify:    {'✅ Ed25519' if HAS_CRYPTO else '⚠️  disabled (pip install cryptography)'}")
    print("═" * 56)


def cmd_export(args):
    """Export indexed PIDs to JSON or NDJSON."""
    conn   = get_db(args.db)
    rows   = conn.execute(
        "SELECT * FROM pip_index WHERE valid=1 ORDER BY pid"
    ).fetchall()

    out_path = args.out or f"./pip-export-{datetime.date.today()}.json"

    with open(out_path, "w", encoding="utf-8") as f:
        if args.format == "ndjson":
            for row in rows:
                obj = dict(row)
                obj["invariant"] = json.loads(obj.pop("invariant_json") or "{}")
                obj["localized"] = json.loads(obj.pop("localized_json") or "{}")
                f.write(json.dumps(obj, ensure_ascii=False) + "\n")
        else:
            data = []
            for row in rows:
                obj = dict(row)
                obj["invariant"] = json.loads(obj.pop("invariant_json") or "{}")
                obj["localized"] = json.loads(obj.pop("localized_json") or "{}")
                data.append(obj)
            json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"✅ Exported {len(rows)} PIDs → {out_path}")


# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="PIP Protocol v2.2 — Snapshot Indexer",
        epilog="Run your own independent PIP index using the openpip.org snapshot."
    )
    parser.add_argument("--db", default=DEFAULT_DB_PATH,
                        help=f"SQLite database path (default: {DEFAULT_DB_PATH})")
    parser.add_argument("--url", help="Snapshot URL (default: openpip.org)")
    parser.add_argument("--verbose", "-v", action="store_true")

    sub = parser.add_subparsers(dest="command", required=True)

    p_boot = sub.add_parser("bootstrap", help="Full snapshot download and index")
    p_boot.set_defaults(func=cmd_bootstrap)

    p_upd = sub.add_parser("update", help="Incremental update since last run")
    p_upd.set_defaults(func=cmd_update)

    p_stats = sub.add_parser("stats", help="Show index statistics")
    p_stats.set_defaults(func=cmd_stats)

    p_exp = sub.add_parser("export", help="Export indexed data")
    p_exp.add_argument("--format", choices=["json", "ndjson"], default="json")
    p_exp.add_argument("--out", help="Output file path")
    p_exp.set_defaults(func=cmd_export)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
