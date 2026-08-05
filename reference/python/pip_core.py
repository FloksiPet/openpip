"""
PIP Protocol v2.2 — Python Reference Implementation
pip_core.py

Canonical implementation of PIP core functions.
Every compliant implementation MUST produce identical output for the same inputs.

Usage:
    from pip_core import derive_pid, verify, canonical_json

Run tests:
    python test_pip.py

Specification: spec/v2.2/PIP_Specification_v2_2.md
Test vectors:  test-vectors/pip-test-vectors.json
"""

import hashlib
import json
import base64
import re
from typing import Any


# ─── Protocol Constants ────────────────────────────────────────────────────────

PIP_CONSTANT = "3.14159265358979323846264338327950288"

# SHA256("3.14159265358979323846264338327950288")[:8] = "db8dc559"
PROTOCOL_ID = "pip/1.0/" + hashlib.sha256(
    "3.14159265358979323846264338327950288".encode("utf-8")
).hexdigest()[:8]

BASE58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"

GENESIS_PREV_HASH = "sha256:" + "0" * 64

# Excluded from signing payload — transport + presentation fields (spec §23.3).
# Single source of truth for the UNSIGNED set: transport + presentation fields.
# Everything else in a product record IS signed (invariant, localized, commerce,
# sku_variants, pip: core fields). A producer MUST add only keys from this set
# outside the signature, so that  record \ SIGNING_EXCLUDED  reconstructs the exact
# signed payload.
SIGNING_EXCLUDED = frozenset({
    "pip:signature",      # the signature itself
    "pip:signed_at",      # publication timestamp
    "pip:feed_hash",      # derived from the payload (§23.5)
    "pip:feed_url",       # hosting location, not data
    "pip:transfer_from",  # archival ownership-transfer marker
    "pip:roles",          # publisher role claim (creator/manufacturer/dealer) — transport
    "offers",             # Schema.org dealer offer (actual price/availability) — §6.3/§10
})


# ─── Pubkey Conversion ─────────────────────────────────────────────────────────

def pubkey_to_hex(pubkey: str) -> str:
    """
    Convert any supported pubkey format to lowercase 64-char hex.

    Accepted formats (autodetected, ref: D.4b):
      - "base64url:O2onvM62..."   explicit prefix
      - "O2onvM62..."             raw base64url (43 chars, no padding)
      - "O2onvM62...="            raw base64url (44 chars, padded)
      - "3b6a27bcc..."            raw lowercase hex (64 chars)

    Raises ValueError for any other format.
    """
    pubkey = pubkey.strip()

    # Strip explicit prefix
    if pubkey.startswith("base64url:"):
        pubkey = pubkey[len("base64url:"):]

    # 64-char hex
    if re.match(r"^[0-9a-fA-F]{64}$", pubkey):
        return pubkey.lower()

    # base64url (43 or 44 chars)
    if re.match(r"^[A-Za-z0-9_\-]{43,44}={0,2}$", pubkey):
        # Add padding if missing
        missing = (4 - len(pubkey) % 4) % 4
        padded = pubkey + "=" * missing
        raw = base64.urlsafe_b64decode(padded)
        if len(raw) != 32:
            raise ValueError(
                f"pubkey decoded to {len(raw)} bytes; Ed25519 key must be 32 bytes"
            )
        return raw.hex()

    raise ValueError(
        f"Invalid pubkey format. "
        f"Expected 64-char hex or base64url Ed25519 public key. "
        f"Got (first 30 chars): {pubkey[:30]!r}"
    )


DNS_TXT_ALGORITHMS = {"ed25519"}


def parse_dns_txt(record: str) -> dict | None:
    """
    Parse a `_pip.<domain>` TXT record. §18.1 is the single normative source for
    this format and this function implements it literally; it must not be
    extended from any other section (see AGENTS.md §9, "DNS TXT record").

    Returns ``{"alg": ..., "pubkey": ..., "extra": {...}}`` for a well-formed PIP
    record, or ``None`` when the record is not a PIP record or does not satisfy
    §18.1. Vectors: D.8.

    Rules, all from §18.1:
      - the first token MUST be ``pip1``; any other first token belongs to some
        other system and MUST be ignored rather than treated as an error
      - ``k=``       key algorithm; ``ed25519`` is currently the only value
      - ``pubkey=``  base64url, no padding, and **without** the ``base64url:``
                     prefix — for ed25519 exactly 43 characters. The prefix is
                     accepted in a ``?pubkey=`` query parameter (§22) and
                     forbidden here, because in DNS the encoding is fixed by ``k=``
      - unknown tokens MUST be ignored, for forward compatibility
      - token order is undefined; any order MUST be accepted

    One record per KEY, never per product (§18.1). The superseded per-product and
    wildcard forms carry no ``k=`` and are therefore rejected by the rules above
    rather than by a special case.
    """
    tokens = record.strip().split()
    if not tokens or tokens[0] != "pip1":
        return None

    fields: dict[str, str] = {}
    for token in tokens[1:]:
        if "=" not in token:
            continue                       # not a key=value token — ignore
        key, _, value = token.partition("=")
        fields.setdefault(key, value)      # first occurrence wins

    alg = fields.pop("k", None)
    if alg not in DNS_TXT_ALGORITHMS:
        return None                        # missing or unsupported algorithm

    pubkey = fields.pop("pubkey", None)
    if pubkey is None or pubkey.startswith("base64url:"):
        return None                        # prefix is forbidden in DNS (§18.1)
    if not re.fullmatch(r"[A-Za-z0-9_\-]{43}", pubkey):
        return None                        # ed25519: raw base64url, exactly 43

    return {"alg": alg, "pubkey": pubkey, "extra": fields}


# ─── PID Derivation ────────────────────────────────────────────────────────────

def _base58_encode(data: bytes) -> str:
    """Encode bytes to Base58 string using PIP alphabet."""
    n = int.from_bytes(data, "big")
    result = []
    while n:
        n, remainder = divmod(n, 58)
        result.append(BASE58_ALPHABET[remainder])
    # Handle leading zero bytes
    for byte in data:
        if byte == 0:
            result.append(BASE58_ALPHABET[0])
        else:
            break
    return "".join(reversed(result))


def derive_pid(pubkey: str, nonce: str) -> str:
    """
    Derive a 16-character PID.

    Algorithm (Section 2, Appendix D test D.2):
      1. pubkey → hex (64 chars) via pubkey_to_hex()
      2. message = PIP_CONSTANT + pubkey_hex + nonce  (UTF-8)
      3. digest  = SHA256(message)                    (32 bytes)
      4. b58     = Base58(digest)
      5. pid     = b58[:16]

    Args:
        pubkey: Ed25519 public key (hex or base64url, with or without prefix)
        nonce:  Brand-owner chosen nonce, unique per product

    Returns:
        16-character Base58 string

    Test vectors: D.2.1, D.2.2, D.2.3
    """
    pubkey_hex = pubkey_to_hex(pubkey)
    message = (PIP_CONSTANT + pubkey_hex + nonce).encode("utf-8")
    digest = hashlib.sha256(message).digest()
    return _base58_encode(digest)[:16]


def verify(pid: str, pubkey: str, nonce: str) -> bool:
    """
    Verify that pid was derived from the given pubkey and nonce.

    Returns True  if pid == derive_pid(pubkey, nonce)
    Returns False for any input that doesn't match, including invalid pubkey format.
    Never raises.

    Test vectors: D.3.1 (True), D.3.2 (True), D.3.3 (True),
                  D.3.4 (False — wrong nonce), D.3.5 (False — wrong pubkey)
    """
    try:
        return derive_pid(pubkey, nonce) == pid
    except Exception:
        return False


# ─── Canonical JSON (RFC 8785) ────────────────────────────────────────────────

def canonical_json(obj: Any) -> str:
    """
    Serialize value to Canonical JSON per RFC 8785 / JCS.

    Rules:
      - Object keys sorted by Unicode code point (lexicographic)
      - No extra whitespace anywhere
      - Unicode characters NOT escaped (Дрон stays Дрон, not \\u0414...)
      - Numbers: trailing decimal zeros stripped (1.50 → "1.5", 1.0 → "1")
      - Arrays: order preserved, NOT sorted
      - Recursive: all nested objects sorted

    Critical: call this before computing pip:signature or pip:feed_hash.

    Test vectors: D.3.cj.1 through D.3.cj.5
    """
    if obj is None:
        return "null"
    if isinstance(obj, bool):
        return "true" if obj else "false"
    if isinstance(obj, int):
        return str(obj)
    if isinstance(obj, float):
        # Strip trailing zeros after decimal point
        s = repr(obj)
        if "." in s:
            s = s.rstrip("0")
            if s.endswith("."):
                s = s[:-1]
        return s
    if isinstance(obj, str):
        # json.dumps with ensure_ascii=False preserves Unicode
        return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    if isinstance(obj, list):
        return "[" + ",".join(canonical_json(item) for item in obj) + "]"
    if isinstance(obj, dict):
        # Sort keys lexicographically by Unicode code point
        pairs = sorted(obj.items(), key=lambda kv: kv[0])
        inner = ",".join(
            f"{canonical_json(k)}:{canonical_json(v)}" for k, v in pairs
        )
        return "{" + inner + "}"
    raise TypeError(f"Cannot serialize type {type(obj).__name__} to canonical JSON")


# ─── Feed Utilities ────────────────────────────────────────────────────────────

def signing_payload(feed: dict) -> dict:
    """
    Extract the subset of feed fields that enter the Ed25519 signature:
    every key EXCEPT SIGNING_EXCLUDED (unsigned transport + presentation).
    Signed: invariant, localized, commerce, sku_variants, pip: core fields.
    Unsigned: pip:signature, pip:signed_at, pip:feed_hash, pip:feed_url,
              pip:transfer_from, pip:roles, offers  (Section 12, I-037, §23.3)
    """
    return {k: v for k, v in feed.items() if k not in SIGNING_EXCLUDED}


def compute_feed_hash(feed: dict) -> str:
    """
    Compute pip:feed_hash = "sha256:" + SHA256(canonical_json(signing_payload(feed)))

    feed_hash is taken over the SAME bytes that are signed — i.e. signing_payload,
    which excludes pip:signature, pip:signed_at, pip:feed_hash, pip:feed_url,
    pip:transfer_from. This guarantees that the hash chain (the next feed's
    pip:prev_hash) covers exactly the signed data: deterministic, and independent
    of the signature bytes or any timestamp.

    Accepts either a full feed (signature fields are stripped) or a bare
    signing payload (nothing to strip) — the result is identical.

    Spec: §23.3, §23.5, Appendix D.4.
    """
    raw = canonical_json(signing_payload(feed)).encode("utf-8")
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def validate_genesis(feed: dict) -> list[str]:
    """
    Validate a genesis feed (pip:seq == 1).
    Returns list of error strings. Empty list = valid.
    """
    errors = []
    if feed.get("pip:seq") != 1:
        errors.append(f"Genesis feed must have pip:seq=1, got {feed.get('pip:seq')}")
    if feed.get("pip:prev_hash") != GENESIS_PREV_HASH:
        errors.append(
            f"Genesis feed pip:prev_hash must be {GENESIS_PREV_HASH!r}, "
            f"got {feed.get('pip:prev_hash')!r}"
        )
    if feed.get("pip:protocol_id") != PROTOCOL_ID:
        errors.append(
            f"pip:protocol_id must be {PROTOCOL_ID!r}, "
            f"got {feed.get('pip:protocol_id')!r}"
        )
    if not verify(
        feed.get("pip:pid", ""),
        feed.get("pip:pubkey", ""),
        feed.get("pip:product_nonce", ""),
    ):
        errors.append("PID does not match derive_pid(pubkey, nonce)")
    return errors


# ─── Lifecycle ────────────────────────────────────────────────────────────────

_VALID_TRANSITIONS: dict[str, set[str]] = {
    "draft":            {"active"},
    "active":           {"deprecated", "archived", "pending_transfer"},
    "pending_transfer": {"active"},
    "deprecated":       {"archived"},
    "archived":         set(),   # Terminal — I-048
}

ALL_STATUSES = frozenset(_VALID_TRANSITIONS.keys())


def validate_lifecycle_transition(from_status: str, to_status: str) -> bool:
    """
    Return True if the from→to transition is valid (Section 32, I-047, I-048).

    archived is terminal: archived→anything always returns False.

    Test vectors: E.1.1 through E.1.10
    """
    if from_status not in _VALID_TRANSITIONS:
        raise ValueError(f"Unknown pip:status: {from_status!r}. Valid: {sorted(ALL_STATUSES)}")
    if to_status not in _VALID_TRANSITIONS:
        raise ValueError(f"Unknown pip:status: {to_status!r}. Valid: {sorted(ALL_STATUSES)}")
    return to_status in _VALID_TRANSITIONS[from_status]


# ─── Formatting Helpers ───────────────────────────────────────────────────────

def auto_sku(product_id: int) -> str:
    """
    Generate auto-SKU. Format: "A" + zero-padded to 6 digits.
    Test vectors: D.6.1 – D.6.4
    """
    return f"A{product_id:06d}"


def format_lpn(carrier_code: str, waybill: str) -> str:
    """
    Format a Logistics Package Number.
    LPN = {CARRIER_CODE_UPPERCASE}-{WAYBILL}
    Test vectors: D.7.1 – D.7.3
    """
    return f"{carrier_code.upper()}-{waybill}"


def format_qr(pid: str, lpn: str) -> str:
    """
    Format QR code payload.
    QR = {PID}:{LPN}
    Test vector: D.7.4
    """
    return f"{pid}:{lpn}"


# ─── Protocol ID verification ─────────────────────────────────────────────────

def compute_protocol_id() -> str:
    """
    Recompute PROTOCOL_ID from scratch. Must equal "pip/1.0/db8dc559".
    Test vector: D.1.1
    """
    pi_string = "3.14159265358979323846264338327950288"
    full_hash = hashlib.sha256(pi_string.encode("utf-8")).hexdigest()
    return f"pip/1.0/{full_hash[:8]}"


# ─── Self-check ───────────────────────────────────────────────────────────────

def _self_check():
    """Quick sanity check on import. Raises AssertionError if constants are wrong."""
    assert PROTOCOL_ID == "pip/1.0/db8dc559", (
        f"PROTOCOL_ID mismatch: {PROTOCOL_ID!r}"
    )
    assert len(BASE58_ALPHABET) == 58, "BASE58_ALPHABET must have 58 chars"
    assert GENESIS_PREV_HASH == "sha256:" + "0" * 64

_self_check()


if __name__ == "__main__":
    # Quick demo
    DEMO_PUBKEY = "3b6a27bcceb6a42d62a3a8d02a6f0d73653215771de243a63ac048a18b59da29"
    DEMO_NONCE  = "handmade-zucchini-red-2026"

    pid = derive_pid(DEMO_PUBKEY, DEMO_NONCE)
    print(f"derive_pid({DEMO_NONCE!r}) = {pid!r}")
    assert pid == "2QMbLiwWmfnoLDHB", f"Expected 2QMbLiwWmfnoLDHB, got {pid}"

    ok = verify(pid, DEMO_PUBKEY, DEMO_NONCE)
    print(f"verify({pid!r}, ...) = {ok}")
    assert ok is True

    bad = verify(pid, DEMO_PUBKEY, "wrong-nonce")
    print(f"verify({pid!r}, wrong-nonce) = {bad}")
    assert bad is False

    cj = canonical_json({"z": "Дрон", "a": {"c": 3, "b": 2}})
    print(f"canonical_json = {cj!r}")
    assert cj == '{"a":{"b":2,"c":3},"z":"Дрон"}'

    print("\n✅ pip_core self-check passed")
