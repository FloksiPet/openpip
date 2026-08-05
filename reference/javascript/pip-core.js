/**
 * PIP Protocol v2.2 — JavaScript Reference Implementation
 * pip-core.js  (ESM — works in Node.js 18+ and modern browsers)
 *
 * Usage (Node.js):
 *   import { derivePid, verify, canonicalJson } from "./pip-core.js";
 *
 * Usage (browser):
 *   <script type="module">
 *     import { derivePid, verify } from "https://openpip.org/js/pip-core.js";
 *   </script>
 *
 * Run tests:
 *   node test_pip.mjs
 *
 * Specification: spec/v2.2/PIP_Specification_v2_2.md
 * Test vectors:  test-vectors/pip-test-vectors.json
 */

// ─── Constants ────────────────────────────────────────────────────────────────

export const PIP_CONSTANT =
  "3.14159265358979323846264338327950288";

export const BASE58_ALPHABET =
  "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz";

export const GENESIS_PREV_HASH = "sha256:" + "0".repeat(64);

/**
 * Recompute PROTOCOL_ID from the bare π number. Must equal "pip/1.0/db8dc559".
 * The hashed value is the plain ASCII number — no "π=" label, no prefix (spec §4.1, §23.2).
 * Test vector: D.1.1
 * @returns {Promise<string>}
 */
export async function computeProtocolId() {
  const hex = await _sha256hex(PIP_CONSTANT);
  return `pip/1.0/${hex.slice(0, 8)}`;
}

// Computed at module load — must equal "pip/1.0/db8dc559"
export const PROTOCOL_ID = await computeProtocolId();

// Fields excluded from the signing payload — transport + presentation only (spec §23.3).
// Everything else IS signed: invariant, localized, commerce, sku_variants, pip: core fields.
const SIGNING_EXCLUDED = new Set([
  "pip:signature",
  "pip:signed_at",
  "pip:feed_hash",
  "pip:feed_url",
  "pip:transfer_from",
  "pip:roles",
  "offers",
]);

// Valid lifecycle transitions (Section 32, I-047, I-048)
const VALID_TRANSITIONS = {
  draft:            new Set(["active"]),
  active:           new Set(["deprecated", "archived", "pending_transfer"]),
  pending_transfer: new Set(["active"]),
  deprecated:       new Set(["archived"]),
  archived:         new Set(),   // terminal
};


// ─── Internal: SHA-256 ────────────────────────────────────────────────────────

/**
 * SHA-256 of a UTF-8 string. Returns lowercase hex string.
 * Works in Node.js 18+ (built-in crypto) and modern browsers (SubtleCrypto).
 * @param {string} str
 * @returns {Promise<string>}
 */
async function _sha256hex(str) {
  const data = new TextEncoder().encode(str);

  if (typeof globalThis.crypto?.subtle !== "undefined") {
    // Browser or Node.js 19+ with Web Crypto
    const buf = await globalThis.crypto.subtle.digest("SHA-256", data);
    return Array.from(new Uint8Array(buf))
      .map((b) => b.toString(16).padStart(2, "0"))
      .join("");
  }

  // Node.js 18 fallback
  const { createHash } = await import("node:crypto");
  return createHash("sha256").update(data).digest("hex");
}

async function _sha256bytes(str) {
  const hex = await _sha256hex(str);
  return Uint8Array.from({ length: 32 }, (_, i) =>
    parseInt(hex.slice(i * 2, i * 2 + 2), 16)
  );
}


// ─── Internal: Base58 ────────────────────────────────────────────────────────

function _base58Encode(bytes) {
  // Convert bytes to BigInt
  let n = bytes.reduce((acc, b) => acc * 256n + BigInt(b), 0n);

  const chars = [];
  while (n > 0n) {
    const r = Number(n % 58n);
    n = n / 58n;
    chars.unshift(BASE58_ALPHABET[r]);
  }

  // Leading zero bytes → "1" chars
  for (const b of bytes) {
    if (b === 0) chars.unshift(BASE58_ALPHABET[0]);
    else break;
  }

  return chars.join("");
}


// ─── Pubkey Conversion ────────────────────────────────────────────────────────

/**
 * Convert any supported pubkey format to lowercase 64-char hex.
 *
 * Accepted (autodetected, ref D.4b):
 *   "base64url:O2onvM62..."  — explicit prefix
 *   "O2onvM62..."            — raw base64url
 *   "3b6a27bc..."            — 64-char hex
 *
 * @param {string} pubkey
 * @returns {string} 64-char lowercase hex
 * @throws {Error} on unrecognized format
 */
export function pubkeyToHex(pubkey) {
  pubkey = pubkey.trim();

  if (pubkey.startsWith("base64url:")) {
    pubkey = pubkey.slice("base64url:".length);
  }

  // 64-char hex
  if (/^[0-9a-fA-F]{64}$/.test(pubkey)) {
    return pubkey.toLowerCase();
  }

  // base64url (43 or 44 chars)
  if (/^[A-Za-z0-9_\-]{43,44}={0,2}$/.test(pubkey)) {
    // Convert to standard base64
    let b64 = pubkey.replace(/-/g, "+").replace(/_/g, "/");
    const pad = (4 - (b64.length % 4)) % 4;
    b64 += "=".repeat(pad);

    // Decode
    const binary = atob(b64);
    if (binary.length !== 32) {
      throw new Error(`pubkey decoded to ${binary.length} bytes, expected 32`);
    }
    return Array.from(binary)
      .map((c) => c.charCodeAt(0).toString(16).padStart(2, "0"))
      .join("");
  }

  throw new Error(
    `Invalid pubkey format. Expected 64-char hex or base64url Ed25519 key. ` +
    `Got: ${pubkey.slice(0, 30)}`
  );
}


// ─── Core Functions ───────────────────────────────────────────────────────────

export const DNS_TXT_ALGORITHMS = new Set(["ed25519"]);

/**
 * Parse a `_pip.<domain>` TXT record. Section 18.1 is the single normative source
 * for this format and this function implements it literally; it must not be
 * extended from any other section (see AGENTS.md Section 9, "DNS TXT record").
 *
 * Rules, all from Section 18.1:
 *   - the first token MUST be `pip1`; any other first token belongs to some other
 *     system and MUST be ignored rather than treated as an error
 *   - `k=`       key algorithm; `ed25519` is currently the only value
 *   - `pubkey=`  base64url, no padding, and WITHOUT the `base64url:` prefix — for
 *                ed25519 exactly 43 characters. That prefix is accepted in a
 *                `?pubkey=` query parameter (Section 22) and forbidden here,
 *                because in DNS the encoding is already fixed by `k=`
 *   - unknown tokens MUST be ignored, for forward compatibility
 *   - token order is undefined; any order MUST be accepted
 *
 * One record per KEY, never per product. The superseded per-product and wildcard
 * forms carry no `k=` and are rejected by the rules above, not by a special case.
 *
 * @param {string} record  raw TXT record contents
 * @returns {{alg: string, pubkey: string, extra: Object}|null}  null when the
 *          record is not a PIP record or does not satisfy Section 18.1
 *
 * Test vectors: D.8
 */
export function parseDnsTxt(record) {
  const tokens = String(record).trim().split(/\s+/);
  if (!tokens.length || tokens[0] !== "pip1") return null;

  const fields = {};
  for (const token of tokens.slice(1)) {
    const eq = token.indexOf("=");
    if (eq === -1) continue;                                 // not key=value — ignore
    const key = token.slice(0, eq);
    if (!(key in fields)) fields[key] = token.slice(eq + 1); // first occurrence wins
  }

  const alg = fields.k;
  delete fields.k;
  if (!DNS_TXT_ALGORITHMS.has(alg)) return null;             // missing or unsupported

  const pubkey = fields.pubkey;
  delete fields.pubkey;
  if (pubkey === undefined || pubkey.startsWith("base64url:")) return null;
  if (!/^[A-Za-z0-9_-]{43}$/.test(pubkey)) return null;      // ed25519: raw, 43 chars

  return { alg, pubkey, extra: fields };
}


/**
 * Derive a 16-character PID from pubkey and nonce.
 *
 * Algorithm (Section 2):
 *   1. pubkey → hex (64 chars)
 *   2. SHA256(PIP_CONSTANT + pubkey_hex + nonce)  [UTF-8]
 *   3. Base58(digest)[:16]
 *
 * @param {string} pubkey  Ed25519 public key
 * @param {string} nonce   Brand-owner chosen nonce
 * @returns {Promise<string>}  16-char Base58 PID
 *
 * Test vectors: D.2.1, D.2.2, D.2.3
 */
export async function derivePid(pubkey, nonce) {
  const pubkeyHex = pubkeyToHex(pubkey);
  const message = PIP_CONSTANT + pubkeyHex + nonce;
  const digest = await _sha256bytes(message);
  return _base58Encode(digest).slice(0, 16);
}

/**
 * Verify that pid was derived from pubkey + nonce.
 *
 * Returns true  if pid === derivePid(pubkey, nonce)
 * Returns false on any mismatch or invalid input. Never throws.
 *
 * @param {string} pid
 * @param {string} pubkey
 * @param {string} nonce
 * @returns {Promise<boolean>}
 *
 * Test vectors: D.3.1–D.3.5
 */
export async function verify(pid, pubkey, nonce) {
  try {
    return (await derivePid(pubkey, nonce)) === pid;
  } catch {
    return false;
  }
}


// ─── Canonical JSON (RFC 8785) ───────────────────────────────────────────────

/**
 * Serialize a value to Canonical JSON per RFC 8785 / JCS.
 *
 * Rules:
 *   - Object keys sorted by Unicode code point
 *   - No extra whitespace
 *   - Unicode NOT escaped (Дрон stays Дрон)
 *   - Trailing decimal zeros stripped (1.50 → "1.5", 1.0 → "1")
 *   - Arrays: order preserved, NOT sorted
 *
 * @param {*} obj
 * @returns {string}
 *
 * Test vectors: D.3.cj.1–D.3.cj.5
 */
export function canonicalJson(obj) {
  if (obj === null)      return "null";
  if (obj === true)      return "true";
  if (obj === false)     return "false";

  if (typeof obj === "number") {
    if (Number.isInteger(obj)) return String(obj);
    // Strip trailing zeros
    let s = String(obj);
    if (s.includes(".")) {
      s = s.replace(/\.?0+$/, "");
    }
    return s;
  }

  if (typeof obj === "string") {
    // JSON.stringify preserves Unicode by default in JS (ensure_ascii=false equivalent)
    return JSON.stringify(obj);
  }

  if (Array.isArray(obj)) {
    return "[" + obj.map(canonicalJson).join(",") + "]";
  }

  if (typeof obj === "object") {
    const sorted = Object.keys(obj).sort();
    const pairs  = sorted.map((k) => `${canonicalJson(k)}:${canonicalJson(obj[k])}`);
    return "{" + pairs.join(",") + "}";
  }

  throw new TypeError(`Cannot canonicalize: ${typeof obj}`);
}


// ─── Feed Utilities ───────────────────────────────────────────────────────────

/**
 * Extract fields that enter the Ed25519 signature.
 * Excludes: pip:signature, pip:signed_at, pip:feed_hash, pip:feed_url, pip:transfer_from
 *
 * @param {Object} feed
 * @returns {Object}
 */
export function signingPayload(feed) {
  return Object.fromEntries(
    Object.entries(feed).filter(([k]) => !SIGNING_EXCLUDED.has(k))
  );
}

/**
 * Compute pip:feed_hash = "sha256:" + SHA256(canonicalJson(signingPayload(feed)))
 * — over the SAME bytes that are signed, NOT the whole feed (spec §23.5).
 *
 * @param {Object} feed  Full feed object (unsigned fields are stripped internally)
 * @returns {Promise<string>}
 */
export async function computeFeedHash(feed) {
  const canonical = canonicalJson(signingPayload(feed));
  const hex = await _sha256hex(canonical);
  return `sha256:${hex}`;
}


// ─── Lifecycle ────────────────────────────────────────────────────────────────

/**
 * Return true if the from→to transition is valid.
 *
 * archived is terminal — archived→anything is always false (I-048).
 *
 * @param {string} fromStatus
 * @param {string} toStatus
 * @returns {boolean}
 *
 * Test vectors: E.1.1–E.1.10
 */
export function validateLifecycleTransition(fromStatus, toStatus) {
  if (!(fromStatus in VALID_TRANSITIONS))
    throw new Error(`Unknown pip:status: ${fromStatus}`);
  if (!(toStatus in VALID_TRANSITIONS))
    throw new Error(`Unknown pip:status: ${toStatus}`);
  return VALID_TRANSITIONS[fromStatus].has(toStatus);
}


// ─── Formatting Helpers ───────────────────────────────────────────────────────

/** Auto-SKU: "A" + zero-padded to 6 digits. Test vectors: D.6.1–D.6.4 */
export function autoSku(id) {
  return "A" + String(id).padStart(6, "0");
}

/** Format LPN. Test vectors: D.7.1–D.7.3 */
export function formatLpn(carrierCode, waybill) {
  return `${carrierCode.toUpperCase()}-${waybill}`;
}

/** Format QR payload. Test vector: D.7.4 */
export function formatQr(pid, lpn) {
  return `${pid}:${lpn}`;
}


// ─── Self-check (runs once at module load) ───────────────────────────────────

;(async () => {
  // Verify PROTOCOL_ID computed correctly
  console.assert(
    PROTOCOL_ID === "pip/1.0/db8dc559",
    `PROTOCOL_ID mismatch: ${PROTOCOL_ID}`
  );
  console.assert(BASE58_ALPHABET.length === 58, "BASE58_ALPHABET must be 58 chars");
  console.assert(GENESIS_PREV_HASH.length === 71, "GENESIS_PREV_HASH must be 71 chars");

  // Quick smoke test — D.2.3
  const pid = await derivePid(
    "3b6a27bcceb6a42d62a3a8d02a6f0d73653215771de243a63ac048a18b59da29",
    "handmade-zucchini-red-2026"
  );
  console.assert(pid === "2QMbLiwWmfnoLDHB", `derive_pid smoke test failed: ${pid}`);
})();
