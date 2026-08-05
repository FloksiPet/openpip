# PIP v2.2 — Python implementation guide

> **Self-contained.** Everything to implement PIP in Python is here. This guide **cross-links to the
> working reference** [`reference/python/pip_core.py`](../reference/python/pip_core.py) — that file is the
> canonical math, checked against `test-vectors/pip-test-vectors.json` (see AGENTS.md §5.1 for what
> a passing run must satisfy — the count belongs to the vectors file, not to this sentence).
> Prefer importing it over re-typing the primitives.
>
> **Master:** [`spec/v2.2/PIP_Specification_v2_2.md`](../spec/v2.2/PIP_Specification_v2_2.md).
> **Rule #1:** never invent a PID/hash/signature — compute it here.

Requires: `pip install cryptography` (Ed25519 + keygen). PID/canonical/verify work on stdlib alone.

## 1. Constants

```python
import hashlib
PIP_CONSTANT = "3.14159265358979323846264338327950288"
PROTOCOL_ID  = "pip/1.0/db8dc559"   # = "pip/1.0/" + sha256("3.14159265358979323846264338327950288")[:8]
GENESIS_HASH = "sha256:" + "0" * 64
BASE58       = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"

# Excluded from the signature (transport + presentation). Everything else IS signed.
SIGNING_EXCLUDED = {"pip:signature", "pip:signed_at", "pip:feed_hash", "pip:feed_url",
                    "pip:transfer_from", "pip:roles", "offers"}
```

## 2. Canonical JSON (RFC 8785) — sign/hash over THESE bytes

```python
import json
def canonical_json(obj) -> str:
    if isinstance(obj, dict):
        return '{' + ','.join(json.dumps(k) + ':' + canonical_json(v)
                              for k, v in sorted(obj.items())) + '}'
    if isinstance(obj, list):
        return '[' + ','.join(canonical_json(v) for v in obj) + ']'
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))  # "Дрон" stays "Дрон"
```
Keys sorted by code point, no whitespace, Unicode **not** escaped, arrays keep order.

## 3. PID derivation — `pid = Base58(SHA256(PIP_CONSTANT + pubkey_hex + nonce))[:16]`

```python
def base58_encode(data: bytes) -> str:
    n, r = int.from_bytes(data, 'big'), ''
    while n > 0:
        n, rem = divmod(n, 58); r = BASE58[rem] + r
    for b in data:
        if b != 0: break
        r = BASE58[0] + r
    return r

def derive_pid(pubkey_hex: str, nonce: str) -> str:
    payload = (PIP_CONSTANT + pubkey_hex + nonce).encode('utf-8')
    return base58_encode(hashlib.sha256(payload).digest())[:16]   # 16 chars — NOT 10
```
> ⚠ PID is **16** Base58 chars. `pubkey` must be lowercase 64-char **hex** here — convert
> base64url first (see `pubkey_to_hex` in the reference).

## 4. Keys, sign, verify (Ed25519)

```python
import base64
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat, PrivateFormat, NoEncryption
from cryptography.exceptions import InvalidSignature

def b64u_encode(b): return base64.urlsafe_b64encode(b).rstrip(b'=').decode()
def b64u_decode(s):
    s = s.removeprefix('base64url:'); pad = (4 - len(s) % 4) % 4
    return base64.urlsafe_b64decode(s + '=' * pad)

def generate_keypair() -> dict:
    priv = Ed25519PrivateKey.generate()
    seed = priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    pub  = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return {'seed': b64u_encode(seed), 'pubkey': b64u_encode(pub), 'pubkey_hex': pub.hex(), '_priv': priv}

def sign(priv: Ed25519PrivateKey, canonical: str) -> bytes:
    return priv.sign(canonical.encode('utf-8'))

def verify_sig(pub_bytes: bytes, sig: bytes, canonical: str) -> bool:
    try:
        Ed25519PublicKey.from_public_bytes(pub_bytes).verify(sig, canonical.encode('utf-8')); return True
    except InvalidSignature:
        return False
```

## 5. Build a feed (signed payload = invariant + localized + commerce + pip: core)

```python
from datetime import datetime, timezone

def is_domain(boi):                       # §8.2 normative test
    return ":" not in boi and "." in boi   # ':' → registry code/URL/IPv6; no '.' → handle

def build_feed(products, seed_b64u, brand_owner_id, feed_url=None, roles=None, anchor_domain=None):
    # brand_owner_id is a §9.1 MUST (§8.2 defines it). When it IS a domain it is also the
    # anchor for the DNS check (§18.3), so pip:anchor_domain MUST NOT be sent as well
    # (I-054). Pass anchor_domain only when brand_owner_id is not a domain, e.g.
    # "EDRPOU:12345678". Both fields are signed — neither is in SIGNING_EXCLUDED.
    roles = roles or ['creator']
    priv  = Ed25519PrivateKey.from_private_bytes(b64u_decode(seed_b64u))
    pub   = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    pub_hex, pub_b64u, prev_hash, seq, records = pub.hex(), b64u_encode(pub), GENESIS_HASH, 1, []

    for prod in products:
        pid = derive_pid(pub_hex, prod['nonce'])
        sp = {
            "brand_owner_id":    brand_owner_id,                       # §9.1 MUST — signed
            **({"pip:anchor_domain": anchor_domain}
               if anchor_domain and not is_domain(brand_owner_id) else {}),   # I-054
            "invariant":         prod.get('invariant', {}),
            **({"localized": prod['localized']} if prod.get('localized') else {}),
            **({"commerce":  prod['commerce']}  if prod.get('commerce')  else {}),  # signed MSRP §6.4
            "pip:pid": pid, "pip:prev_hash": prev_hash, "pip:product_nonce": prod['nonce'],
            "pip:protocol_id": PROTOCOL_ID, "pip:pubkey": "base64url:" + pub_b64u,
            "pip:seq": seq, "pip:status": "active", "pip:vid": 1,
        }
        canonical = canonical_json(sp)
        sig       = priv.sign(canonical.encode('utf-8'))
        prev_hash = "sha256:" + hashlib.sha256(canonical.encode('utf-8')).hexdigest()
        rec = {**sp, "pip:roles": roles, "pip:signature": "base64url:" + b64u_encode(sig),
               "pip:signed_at": datetime.now(timezone.utc).isoformat()}
        if feed_url:           rec["pip:feed_url"] = feed_url
        if prod.get('offers'): rec["offers"]       = prod['offers']   # dealer offer — UNSIGNED §6.3/§10
        records.append(rec); seq += 1

    index = {"pip:feed_version": "2.2", "pip:feed_type": "bundle",
             "pip:owner_pubkey": "base64url:" + pub_b64u, "pip:protocol_id": PROTOCOL_ID,
             "pip:roles": roles, "pip:generated_at": datetime.now(timezone.utc).isoformat(),
             "pip:feeds": records}                                    # §33 Variant C: "pip:feeds", NOT "products"
    return index      # header is advisory only (I-058) — every fact is inside each signed feed
```

`feed_hash` (for the hash chain / `pip:feed_hash`) is `"sha256:" + sha256(canonical_json(signed_payload))` —
the **same bytes** that were signed. Use [`compute_feed_hash`](../reference/python/pip_core.py) from the reference.

## 6. Verify a feed

```python
def verify_feed(index) -> dict:
    errors = []
    if index.get('pip:protocol_id') != PROTOCOL_ID: errors.append('wrong protocol_id')
    prev_hash = GENESIS_HASH
    for i, p in enumerate(index.get('pip:feeds') or index.get('products', [])):   # accept legacy "products"
        if p['pip:prev_hash'] != prev_hash: errors.append(f'[{i}] hash chain broken')
        sp = {k: v for k, v in p.items() if k not in SIGNING_EXCLUDED}
        canonical = canonical_json(sp)
        pub = b64u_decode(p['pip:pubkey'])
        if not verify_sig(pub, b64u_decode(p['pip:signature']), canonical): errors.append(f'[{i}] invalid signature')
        if derive_pid(pub.hex(), p['pip:product_nonce']) != p['pip:pid']:        errors.append(f'[{i}] PID mismatch')
        prev_hash = "sha256:" + hashlib.sha256(canonical.encode()).hexdigest()
    return {"valid": not errors, "errors": errors}
```

## 7. Self-check (must reproduce the canonical vectors)

```python
assert PROTOCOL_ID == "pip/1.0/db8dc559"                                              # D.1.1
assert derive_pid("3b6a27bcceb6a42d62a3a8d02a6f0d73653215771de243a63ac048a18b59da29",
                  "product:001") == "5xcJLpHK3zUgNkT6"                                # D.2.1 (16 chars)
assert canonical_json({"name": "Дрон"}) == '{"name":"Дрон"}'                          # D.3.cj.5
```
Full suite — run it unfiltered, and read the coverage line, not just the tick
(`test-vectors/pip-test-vectors.json` holds 20 suites / 66 cases / 50 `must_pass`;
see AGENTS.md §5.1): `python3 reference/python/test_pip.py`. CLI tools:
[`scripts/generate-pid.py`](../scripts/generate-pid.py), [`scripts/sign-feed.py`](../scripts/sign-feed.py),
[`scripts/validate-feed.py`](../scripts/validate-feed.py). Vectors:
[`test-vectors/pip-test-vectors.json`](../test-vectors/pip-test-vectors.json).
