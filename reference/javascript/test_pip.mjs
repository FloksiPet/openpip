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
  parseDnsTxt,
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

async function runD8(c) {
  // Parse a `_pip.<domain>` TXT record against Section 18.1, the normative source.
  // `expected_parsed` is null when 18.1 says the record is unusable — a foreign
  // first token, a forbidden `base64url:` prefix, a missing or unsupported `k=`,
  // or either superseded per-product form.
  const got = parseDnsTxt(c.raw_txt_record);
  const want = c.expected_parsed ?? null;

  if (want === null) {
    return [got === null, `expected rejection, parser returned ${JSON.stringify(got)}`];
  }
  if (got === null) return [false, "parser rejected a record Section 18.1 declares valid"];
  for (const [field, value] of Object.entries(want)) {
    if (got[field] !== value) {
      return [false, `${field}: got ${JSON.stringify(got[field])}, want ${JSON.stringify(value)}`];
    }
  }
  return [true, ""];
}


async function runD4bAutodetect(c) {
  // Autodetect the encoding of a `?pubkey=` query parameter (Section 22). A case
  // either names the hex it must decode to, or declares the input unusable and
  // requires outright rejection — guessing at an unrecognised length is how a
  // verifier ends up checking a signature against a key nobody published. The
  // `base64url:` prefix is accepted here and refused in a DNS record (D.8.3).
  if (c.expected_hex) {
    let got;
    try {
      got = pubkeyToHex(c.input_pubkey);
    } catch (e) {
      return [false, `rejected a valid ${c.detected_format} key: ${e.message}`];
    }
    return [got === c.expected_hex, `got ${got}, want ${c.expected_hex}`];
  }
  try {
    const got = pubkeyToHex(c.input_pubkey);
    return [false, `accepted an invalid pubkey (${c.input_pubkey.length} chars) → ${got}`];
  } catch {
    return [true, ""];
  }
}


async function runD4Payload(c) {
  // feed_hash is taken over the SAME bytes that are signed (Section 23.3/23.5).
  const cp = c.canonical_payload;
  if (cp["pip:pid"].length !== 16) return [false, `pid is not 16 chars: ${cp["pip:pid"]}`];
  if (!(await verify(cp["pip:pid"], cp["pip:pubkey"], cp["pip:product_nonce"]))) {
    return [false, `pid does not verify against pubkey+nonce: ${cp["pip:pid"]}`];
  }
  const got = await computeFeedHash(cp);
  return [got === c.expected_feed_hash, `got ${got}, want ${c.expected_feed_hash}`];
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
  "D.8":                runD8,
  "D.4b.autodetect":    runD4bAutodetect,
  "D.4.payload":        runD4Payload,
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
  const levels = vectors?.compliance?.levels ?? {};

  if (compliance) {
    if (!(compliance in levels)) {
      console.error(`Unknown compliance level: ${compliance}. Available: ${Object.keys(levels).join(", ")}`);
      process.exit(1);
    }
    allowedSuites = new Set(levels[compliance].required_suites);
  }

  let passed = 0, failed = 0;

  // R1 — a filtered run must be able to say what it left out, so the scope of
  // every number below is recorded here rather than inferred by the reader.
  const scope = {
    mode: compliance ? `--compliance ${compliance}` : filterSuite ? `suite ${filterSuite}` : "full",
    totalSuites: vectors.suites.length,
    selectedSuites: 0,
    dataOnly: [],      // R2 — selected, but verifies nothing
    untracked: [],     // R3 — cases present that no count would ever mention
    uncovered: [],     // must_pass cases with no runner
  };

  for (const suite of vectors.suites) {
    const sid = suite.id;

    if (filterSuite && sid !== filterSuite) continue;
    if (allowedSuites && !allowedSuites.has(sid)) continue;
    scope.selectedSuites++;

    const rawCases = suite.cases ?? [];
    const cases = rawCases.filter(c => c.must_pass);

    // R3 — a case with no must_pass field is in neither total. Silence here means
    // the file can grow cases that are never run and never missed.
    const untracked = rawCases.length - cases.length;
    if (untracked) scope.untracked.push([sid, untracked, rawCases.length]);

    // R2 — a suite that verifies nothing must say so rather than vanish.
    if (suite.data_only || !rawCases.length) {
      const requiredIn = Object.entries(levels)
        .filter(([, d]) => (d.required_suites ?? []).includes(sid)).map(([lv]) => lv);
      scope.dataOnly.push([sid, suite.name ?? "", requiredIn, suite.data_only_reason ?? ""]);
      scope.untracked = scope.untracked.filter(u => u[0] !== sid);
      continue;
    }

    const runner = RUNNERS[sid];
    if (!runner) {
      // A suite with must_pass cases and no runner is NOT metadata: it is a claim
      // the harness never checks. Reporting the total as complete is how suites
      // stayed green while the mechanisms they cover diverged.
      if (cases.length) scope.uncovered.push([sid, cases.length, suite.name ?? ""]);
      continue;
    }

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

  return { passed, failed, scope };
}

function wrap(text, width) {
  const out = []; let cur = "";
  for (const w of text.split(/\s+/)) {
    if (cur.length + w.length + 1 > width) { out.push(cur); cur = w; }
    else cur = cur ? `${cur} ${w}` : w;
  }
  if (cur) out.push(cur);
  return out;
}

/**
 * Print results. Every line states the scope of the number it prints.
 *
 * A count without its denominator is the defect this harness shipped: it reported
 * "37/37 passed — implementation is PIP-compliant" while the vectors file held 50
 * must_pass cases, because `if (!runner) continue` passed over three suites in
 * silence. The Python harness had the same bug and lost it in c55fa6d.
 */
function printSummary(passed, failed, scope) {
  const total = passed + failed;
  const skipped = scope.uncovered.reduce((n, [, c]) => n + c, 0);
  const partial = scope.selectedSuites < scope.totalSuites;

  console.log(`\n${"═".repeat(56)}`);
  console.log(`  Scope:    ${scope.mode} — ${scope.selectedSuites} of ${scope.totalSuites} suite(s)`);
  console.log(`  Executed: ${passed}/${total} passed`);
  if (skipped) {
    console.log(`  NOT RUN:  ${skipped} must_pass case(s) in ${scope.uncovered.length} suite(s) — no runner`);
  }
  if (scope.dataOnly.length) {
    console.log(`  DATA ONLY: ${scope.dataOnly.length} selected suite(s) verify nothing — reference tables`);
  }
  if (scope.untracked.length) {
    const n = scope.untracked.reduce((a, [, u]) => a + u, 0);
    console.log(`  UNTRACKED: ${n} case(s) have no must_pass field — in neither total`);
  }
  console.log("═".repeat(56));

  for (const [sid, n, name] of scope.uncovered) {
    console.log(`\n  ❌  ${sid} — ${n} must_pass case(s) NOT executed  (${name})`);
    console.log("       No runner and no recorded reason. Write the runner, or record why not.");
  }
  for (const [sid, name, requiredIn, reason] of scope.dataOnly) {
    const where = requiredIn.length ? `required by ${requiredIn.join(", ")}` : "not required by any level";
    console.log(`\n  ℹ  ${sid} — reference data, not coverage  (${name})`);
    console.log(`       ${where}. Contributes 0 to both totals above.`);
    if (reason) for (const line of wrap(reason, 68)) console.log(`       ${line}`);
  }
  for (const [sid, n, raw] of scope.untracked) {
    console.log(`\n  ⚠  ${sid} — ${n} of ${raw} case(s) carry no \`must_pass\` field`);
    console.log("       Neither executed nor reported as missing. Give each an explicit must_pass.");
  }

  if (failed) {
    console.log(`\n  ❌  ${failed} FAILURE(S) — implementation is NOT PIP-compliant\n`);
    return 1;
  }
  if (skipped) {
    console.log("\n  ❌  Uncovered suites — the total above is not a statement about the\n" +
                "      protocol. Write their runners.\n");
    return 1;
  }
  // R1 — a compliance claim is only ever made for what was actually run.
  if (partial) {
    console.log(`\n  ✅  ${passed}/${total} passed for ${scope.mode} — ${scope.selectedSuites} of ${scope.totalSuites} suites.`);
    console.log(`      This is NOT a statement about the protocol: ` +
                `${scope.totalSuites - scope.selectedSuites} suite(s) were not run.\n`);
    return 0;
  }
  if (scope.untracked.length) {
    console.log(`\n  ✅  ${passed}/${total} executed cases passed — but coverage is incomplete\n` +
                "      (see above). This is NOT full coverage.\n");
    return 0;
  }
  const q = scope.dataOnly.length ? ` (${scope.dataOnly.length} of them reference tables that verify nothing)` : "";
  console.log(`\n  ✅  ALL TESTS PASSED across all ${scope.totalSuites} suites${q} — implementation is PIP-compliant\n`);
  return 0;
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

const { passed, failed, scope } = await runAll(vectors, filterSuite, compliance);
process.exit(printSummary(passed, failed, scope));
