/**
 * test_pip.mjs — PIP Protocol v2.2 JavaScript Test Suite
 * 
 * Loads test-vectors/pip-test-vectors.json and runs all must_pass cases.
 * 
 * Usage:
 *   node test_pip.mjs                    # all suites
 *   node test_pip.mjs D.2               # specific suite
 *   node test_pip.mjs --compliance CORE  # CORE suites only
 *   node test_pip.mjs --compliance FULL  # all required suites
 * 
 * Requirements: Node.js 18+
 * No external dependencies.
 */

import { readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

import {
  derivePid,
  verify,
  canonicalJson,
  computeFeedHash,
  pubkeyToHex,
  validateLifecycleTransition,
  autoSku,
  formatLpn,
  formatQr,
  computeProtocolId,
  GENESIS_PREV_HASH,
  PROTOCOL_ID,
  BASE58_ALPHABET,
} from "./pip-core.js";

// ─── Paths ────────────────────────────────────────────────────────────────────

const __dirname   = dirname(fileURLToPath(import.meta.url));
const VECTORS_PATH = join(__dirname, "..", "..", "test-vectors", "pip-test-vectors.json");

// ─── Suite runners ────────────────────────────────────────────────────────────

async function runD1(c) {
  const result = await computeProtocolId();
  return [result === c.expected_protocol_id, `got ${result}, want ${c.expected_protocol_id}`];
}

async function runD2(c) {
  const result = await derivePid(c.pubkey_hex, c.nonce);
  return [result === c.expected_pid, `got ${result}, want ${c.expected_pid}`];
}

async function runD3(c) {
  const result = await verify(c.pid, c.pubkey_hex, c.nonce);
  return [result === c.expected, `got ${result}, want ${c.expected}`];
}

async function runD4b(c) {
  if (c.expected_hex) {
    const result = pubkeyToHex(c.input_base64url);
    const ok = result === c.expected_hex && result.length === c.expected_hex_length;
    return [ok, `hex=${result.slice(0,20)}...`];
  }
  // D.4b.2: both paths produce same PID
  const fromHex = await derivePid(
    "3b6a27bcceb6a42d62a3a8d02a6f0d73653215771de243a63ac048a18b59da29",
    "product:001"
  );
  const fromB64 = await derivePid(
    "base64url:O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik",
    "product:001"
  );
  const ok = fromHex === fromB64 && fromHex === "5xcJLpHK3zUgNkT6";
  return [ok, `hex=${fromHex} b64=${fromB64}`];
}

function runD5(c) {
  return [GENESIS_PREV_HASH === c.expected_prev_hash, `got ${GENESIS_PREV_HASH}`];
}

function runD6(c) {
  const result = autoSku(c.input_id);
  return [result === c.expected_sku, `got ${result}, want ${c.expected_sku}`];
}

function runD7(c) {
  let result, expected;
  if (c.expected_lpn) {
    result = formatLpn(c.carrier_prefix, c.waybill);
    expected = c.expected_lpn;
  } else {
    result = formatQr(c.pid, c.lpn);
    expected = c.expected_qr;
  }
  return [result === expected, `got ${result}, want ${expected}`];
}

function runCanonical(c) {
  const result = canonicalJson(c.input);
  return [result === c.expected, `got ${result}, want ${c.expected}`];
}

function runE1(c) {
  const result = validateLifecycleTransition(c.from, c.to);
  const expected = c.expected === "ALLOW";
  return [result === expected, `${c.from}→${c.to}: got ${result ? "ALLOW" : "DENY"}, want ${c.expected}`];
}

async function runBundle(c) {
  const path = join(__dirname, "..", "..", "test-vectors", c.fixture);
  const bundle = JSON.parse(readFileSync(path, "utf-8"));
  if (bundle["pip:protocol_id"] !== PROTOCOL_ID)
    return [false, `bundle protocol_id ${bundle["pip:protocol_id"]}`];
  const feeds = bundle["pip:feeds"] || [];
  if (feeds.length !== c.records.length)
    return [false, `expected ${c.records.length} records, got ${feeds.length}`];
  for (let i = 0; i < c.records.length; i++) {
    const exp = c.records[i], rec = feeds[i];
    // C1: every bundle member is its own genesis (per-PID chain, not per-bundle)
    if (rec["pip:seq"] !== 1 || rec["pip:prev_hash"] !== GENESIS_PREV_HASH)
      return [false, `${exp.nonce}: not an independent genesis record (C1)`];
    const pid = await derivePid(rec["pip:pubkey"], rec["pip:product_nonce"]);
    if (pid !== exp.pid || rec["pip:pid"] !== exp.pid)
      return [false, `${exp.nonce}: PID mismatch (want ${exp.pid})`];
    // C2: record carries offers + pip:roles, yet feed_hash must exclude them
    if (!("offers" in rec) || !("pip:roles" in rec))
      return [false, `${exp.nonce}: fixture must carry offers+pip:roles`];
    const fh = await computeFeedHash(rec);
    if (fh !== exp.feed_hash || rec["pip:feed_hash"] !== exp.feed_hash)
      return [false, `${exp.nonce}: feed_hash mismatch (offers/roles not excluded?) got ${fh}`];
  }
  return [true, ""];
}

async function runVersioning(c) {
  const path = join(__dirname, "..", "..", "test-vectors", c.fixture);
  const fx = JSON.parse(readFileSync(path, "utf-8"));
  const vs = fx.versions || [];
  if (vs.length !== 2) return [false, `expected 2 versions, got ${vs.length}`];
  const [v1, v2] = vs;
  for (const v of [v1, v2]) {
    const pid = await derivePid(v["pip:pubkey"], v["pip:product_nonce"]);
    if (pid !== c.pid || v["pip:pid"] !== c.pid) return [false, "PID mismatch across versions"];
  }
  if (v1["pip:seq"] !== 1 || v1["pip:prev_hash"] !== GENESIS_PREV_HASH) return [false, "v1 not genesis"];
  if (await computeFeedHash(v1) !== c.v1.feed_hash) return [false, "v1 feed_hash mismatch"];
  if (v2["pip:seq"] !== 2) return [false, `v2 seq != 2 (${v2["pip:seq"]})`];
  if (v2["pip:vid"] !== v1["pip:vid"]) return [false, "pip:vid changed on commerce-only update (§6.4)"];
  if (v2["pip:prev_hash"] !== await computeFeedHash(v1)) return [false, "v2.prev_hash != v1 feed_hash — broken chain"];
  if (await computeFeedHash(v2) !== c.v2.feed_hash) return [false, "v2 feed_hash mismatch"];
  if (v1.commerce?.suggested_price === v2.commerce?.suggested_price) return [false, "versions identical"];
  return [true, ""];
}

const RUNNERS = {
  "D.1":                runD1,
  "D.2":                runD2,
  "D.3":                runD3,
  "D.bundle":           runBundle,
  "D.versioning":       runVersioning,
  "D.4b":               runD4b,
  "D.5":                runD5,
  "D.6":                runD6,
  "D.7":                runD7,
  "D.3.canonical_json": runCanonical,
  "E.1":                runE1,
};

// ─── Load vectors ─────────────────────────────────────────────────────────────

function loadVectors(path) {
  try {
    return JSON.parse(readFileSync(path, "utf-8"));
  } catch (e) {
    console.error(`❌ Cannot load test vectors: ${path}`);
    console.error(`   ${e.message}`);
    process.exit(1);
  }
}

// ─── Main runner ──────────────────────────────────────────────────────────────

async function runAll(vectors, filterSuite, compliance) {
  let allowedSuites = null;

  if (compliance) {
    const levels = vectors?.compliance?.levels ?? {};
    if (!(compliance in levels)) {
      console.error(`Unknown compliance level: ${compliance}. Available: ${Object.keys(levels).join(", ")}`);
      process.exit(1);
    }
    allowedSuites = new Set(levels[compliance].required_suites);
  }

  let passed = 0, failed = 0;

  for (const suite of vectors.suites) {
    const sid = suite.id;

    if (filterSuite && sid !== filterSuite) continue;
    if (allowedSuites && !allowedSuites.has(sid)) continue;

    const runner = RUNNERS[sid];
    if (!runner) continue;

    const cases = (suite.cases ?? []).filter(c => c.must_pass);
    if (!cases.length) continue;

    console.log(`\n${"─".repeat(56)}`);
    console.log(`  Suite ${sid}: ${suite.name}`);
    console.log("─".repeat(56));

    for (const c of cases) {
      let ok, detail;
      try {
        [ok, detail] = await runner(c);
      } catch (e) {
        ok = false;
        detail = `EXCEPTION: ${e.message}`;
      }

      const note = c.note ? ` [${c.note}]` : "";
      if (ok) {
        passed++;
        console.log(`  ✓  ${c.id}`);
      } else {
        failed++;
        console.log(`  ✗  ${c.id}  →  ${detail}${note}`);
      }
    }
  }

  return { passed, failed };
}

function printSummary(passed, failed) {
  const total = passed + failed;
  console.log(`\n${"═".repeat(56)}`);
  console.log(`  Results: ${passed}/${total} passed`);
  console.log("═".repeat(56));
  if (failed === 0) {
    console.log("\n  ✅  ALL TESTS PASSED — implementation is PIP-compliant\n");
  } else {
    console.log(`\n  ❌  ${failed} FAILURE(S) — implementation is NOT PIP-compliant\n`);
  }
}

// ─── CLI args ─────────────────────────────────────────────────────────────────

const args    = process.argv.slice(2);
const compIdx = args.indexOf("--compliance");
const compliance = compIdx !== -1 ? args[compIdx + 1] : null;
const filterSuite = args.find(a => !a.startsWith("--") && a !== (compliance ?? "")) ?? null;

const vectors = loadVectors(VECTORS_PATH);
const spec    = vectors._meta?.spec_version ?? "?";

console.log(`\nPIP Test Suite (JavaScript) — Spec v${spec}`);
console.log(`Vectors: ${VECTORS_PATH}`);
if (compliance) console.log(`Mode: ${compliance} compliance`);

const { passed, failed } = await runAll(vectors, filterSuite, compliance);
printSummary(passed, failed);
process.exit(failed > 0 ? 1 : 0);
