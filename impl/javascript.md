# PIP v2.2 — JavaScript / Node.js implementation guide

> **Self-contained.** Everything to implement PIP in JS is here. Cross-links to the **working reference**
> [`reference/javascript/pip-core.js`](../reference/javascript/pip-core.js) (mirror of the Python math; run
> `node reference/javascript/test_pip.mjs`).
>
> **Master:** [`spec/v2.2/PIP_Specification_v2_2.md`](../spec/v2.2/PIP_Specification_v2_2.md).
> **Rule #1:** never invent a PID/hash/signature — compute it here.

Deps: `npm install tweetnacl tweetnacl-util` (Ed25519 keygen/sign). Hash via `node:crypto`.

## 1. Constants

```javascript
import { createHash } from 'node:crypto';
const PIP_CONSTANT = "3.14159265358979323846264338327950288";
const PROTOCOL_ID  = "pip/1.0/db8dc559";
const GENESIS_HASH = "sha256:" + "0".repeat(64);
const BASE58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz";
// Excluded from the signature (transport + presentation); everything else IS signed.
const SIGNING_EXCLUDED = new Set(["pip:signature","pip:signed_at","pip:feed_hash","pip:feed_url",
                                  "pip:transfer_from","pip:roles","offers"]);
```

## 2. Encoding + canonical JSON (RFC 8785)

```javascript
const bytesToHex  = b => Buffer.from(b).toString('hex');
const bytesToB64u = b => Buffer.from(b).toString('base64url');
const b64uToBytes = s => Buffer.from(s.replace(/^base64url:/,'').replace(/-/g,'+').replace(/_/g,'/'), 'base64');

function base58Encode(bytes) {
  let n = BigInt('0x' + (bytesToHex(bytes) || '0')), r = '';
  while (n > 0n) { r = BASE58[Number(n % 58n)] + r; n /= 58n; }
  for (const b of bytes) { if (b !== 0) break; r = BASE58[0] + r; }
  return r;
}

function canonicalJSON(obj) {                       // keys sorted, no whitespace, unicode preserved
  if (obj === null || typeof obj !== 'object') return JSON.stringify(obj);
  if (Array.isArray(obj)) return '[' + obj.map(canonicalJSON).join(',') + ']';
  return '{' + Object.keys(obj).sort().map(k => JSON.stringify(k) + ':' + canonicalJSON(obj[k])).join(',') + '}';
}
const sha256hex = str => createHash('sha256').update(str, 'utf8').digest('hex');
```

## 3. PID derivation — 16 Base58 chars

```javascript
function derivePID(pubkeyHex, nonce) {
  const hashBuf = createHash('sha256').update(PIP_CONSTANT + pubkeyHex + nonce, 'utf8').digest();
  return base58Encode(hashBuf).slice(0, 16);        // 16 — NOT 10
}
```
> ⚠ `pubkeyHex` is lowercase 64-char hex; convert base64url keys first (`bytesToHex(b64uToBytes(...))`).

## 4. Keys + sign/verify (tweetnacl)

```javascript
import nacl from 'tweetnacl';
import naclUtil from 'tweetnacl-util';

function generateKeyPair() {
  const kp = nacl.sign.keyPair();
  return { seed: bytesToB64u(kp.secretKey.slice(0,32)), pubkey: bytesToB64u(kp.publicKey),
           pubkeyHex: bytesToHex(kp.publicKey), _secretKey: kp.secretKey };
}
function keyPairFromSeed(seedB64u) {
  const seed = b64uToBytes(seedB64u);
  if (seed.length !== 32) throw new Error(`seed must be 32B, got ${seed.length}B`);
  const kp = nacl.sign.keyPair.fromSeed(seed);
  return { pubkey: bytesToB64u(kp.publicKey), pubkeyHex: bytesToHex(kp.publicKey), _secretKey: kp.secretKey };
}
const sign   = (secretKey, canonical) => nacl.sign.detached(naclUtil.decodeUTF8(canonical), secretKey);
const verify = (pubBytes, sigBytes, canonical) =>
  nacl.sign.detached.verify(naclUtil.decodeUTF8(canonical), sigBytes, pubBytes);
```

## 5. Build a feed (signed payload = invariant + localized + commerce + pip: core)

```javascript
// §8.2 normative test: ':' → registry code/URL/IPv6; no '.' → handle.
const isDomain = boi => !boi.includes(':') && boi.includes('.');

// brand_owner_id is a §9.1 MUST. When it IS a domain it is also the anchor for the DNS
// check (§18.3), so anchorDomain MUST NOT be sent as well (I-054) — pass it only when
// brandOwnerId is not a domain, e.g. "EDRPOU:12345678". Both fields are signed.
export function buildFeed({ products, seedB64u, brandOwnerId, feedUrl, roles = ['creator'], anchorDomain }) {
  const kp = keyPairFromSeed(seedB64u);
  let prevHash = GENESIS_HASH, seq = 1; const records = [];

  for (const prod of products) {
    const pid = derivePID(kp.pubkeyHex, prod.nonce);
    const signedPayload = {
      "brand_owner_id":    brandOwnerId,                            // §9.1 MUST — signed
      ...(anchorDomain && !isDomain(brandOwnerId)
            ? { "pip:anchor_domain": anchorDomain } : {}),          // I-054
      "invariant":         prod.invariant || {},
      ...(prod.localized ? { "localized": prod.localized } : {}),
      ...(prod.commerce  ? { "commerce":  prod.commerce  } : {}),   // signed MSRP §6.4
      "pip:pid": pid, "pip:prev_hash": prevHash, "pip:product_nonce": prod.nonce,
      "pip:protocol_id": PROTOCOL_ID, "pip:pubkey": "base64url:" + kp.pubkey,
      "pip:seq": seq, "pip:status": "active", "pip:vid": 1
    };
    const canonical = canonicalJSON(signedPayload);
    const sigBytes  = nacl.sign.detached(naclUtil.decodeUTF8(canonical), kp._secretKey);
    prevHash = "sha256:" + sha256hex(canonical);
    const record = { ...signedPayload, "pip:roles": roles,
      "pip:signature": "base64url:" + bytesToB64u(sigBytes), "pip:signed_at": new Date().toISOString() };
    if (feedUrl)     record["pip:feed_url"] = feedUrl;
    if (prod.offers) record["offers"]       = prod.offers;          // dealer offer — UNSIGNED §6.3/§10
    records.push(record); seq++;
  }

  const indexJson = { "pip:feed_version": "2.2", "pip:feed_type": "bundle",
    "pip:owner_pubkey": "base64url:" + kp.pubkey, "pip:protocol_id": PROTOCOL_ID,
    "pip:roles": roles, "pip:generated_at": new Date().toISOString(),
    "pip:feeds": records };                                         // §33 Variant C: "pip:feeds", NOT "products"
  return indexJson;   // header is advisory only (I-058) — every fact is inside each signed feed
}
```

## 6. Verify a feed

```javascript
export function verifyFeed(indexJson) {
  const errors = [];
  if (indexJson['pip:protocol_id'] !== PROTOCOL_ID) errors.push('wrong protocol_id');
  let prevHash = GENESIS_HASH;
  for (const [i, p] of (indexJson['pip:feeds'] || indexJson.products).entries()) {
    if (p['pip:prev_hash'] !== prevHash) errors.push(`[${i}] hash chain broken`);
    const sp = {}; for (const k of Object.keys(p)) if (!SIGNING_EXCLUDED.has(k)) sp[k] = p[k];
    const canonical = canonicalJSON(sp);
    const pub = b64uToBytes(p['pip:pubkey']), sig = b64uToBytes(p['pip:signature']);
    if (!nacl.sign.detached.verify(naclUtil.decodeUTF8(canonical), sig, pub)) errors.push(`[${i}] invalid signature`);
    if (derivePID(bytesToHex(pub), p['pip:product_nonce']) !== p['pip:pid'])  errors.push(`[${i}] PID mismatch`);
    prevHash = "sha256:" + sha256hex(canonical);
  }
  return { valid: errors.length === 0, errors };
}
```

## 7. Self-check (must reproduce the canonical vectors)

```javascript
console.assert(derivePID("3b6a27bcceb6a42d62a3a8d02a6f0d73653215771de243a63ac048a18b59da29",
                         "product:001") === "5xcJLpHK3zUgNkT6");        // D.2.1 (16 chars)
console.assert(canonicalJSON({ name: "Дрон" }) === '{"name":"Дрон"}');  // D.3.cj.5
```
Full suite: `node reference/javascript/test_pip.mjs`. Vectors:
[`test-vectors/pip-test-vectors.json`](../test-vectors/pip-test-vectors.json).
