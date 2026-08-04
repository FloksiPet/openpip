# AGENTS.md — navigation map of the PIP project for AI agents

> **Purpose.** This file is the map. **Read it first**, then jump straight to the files you need
> via the task→file table below. **Do not scan the whole repo** — everything you need is listed here.
> This is the canonical agent entry point. Point any LLM/agent at THIS file.

---

## 0. What this project is (one sentence)

**PIP (Product Identity Protocol)** is an open, decentralized protocol: every product gets a
cryptographic **PID** and a **signed feed** of data that anyone can verify locally, without a
central server. Entry-point domain: `openpip.org` (not a regulator — just a source of truth and
a growth point).

## 1. Source of truth (hierarchy)

1. **MASTER** = [`spec/v2.2/PIP_Specification_v2_2.md`](spec/v2.2/PIP_Specification_v2_2.md) — the single source of truth. Everything else aligns to it.
2. **Computation reference** = [`reference/python/pip_core.py`](reference/python/pip_core.py) (and `reference/javascript/pip-core.js`) — PID/signature math. ANY value (PID, feed_hash, signature) is **computed here, never invented**.
3. **Contracts** = `schemas/*.json`, `openapi/`, `contexts/`, `test-vectors/` — align to the master.
4. **UI prototypes** = `site/*.html` — align to the master; demos, not normative.

> ⚠️ **Rule #1:** never fabricate a hash/PID/code/signature. Compute it via the reference, or mark "needs verification".
> **Rule #2:** when you edit the master, update derived files and run the tests (below).

## 2. Mental model in 60 seconds

**PID** (16 Base58 chars):
```
pid = Base58( SHA256( PIP_CONSTANT + pubkey_hex + product_nonce ) )[0:16]
PIP_CONSTANT = "3.14159265358979323846264338327950288"
PROTOCOL_ID  = "pip/1.0/" + SHA256("3.14159265358979323846264338327950288")[:8]  # = pip/1.0/db8dc559
```
- Per-product uniqueness comes from **pubkey + nonce**. π is the protocol's shared domain anchor (anti-backdoor, anti-fork), NOT a product differentiator.

**Product record = 4 data buckets + pip: fields:**
| Bucket | Signed? | Contents | Mutability |
|---|---|---|---|
| `invariant` | ✅ yes | physical facts: weight_g, gtin, color, material, country_of_origin, `additionalProperty[]` (§6.6) | immutable → new VID |
| `localized` | ✅ yes | per-language: name, description, images[], inLanguage, source | updatable (new seq) |
| `commerce` | ✅ yes | MSRP: suggested_price, price_currency (§6.4) | updatable (new seq), NOT invariant |
| `offers` | ❌ no | the DEALER's actual price/availability (Schema.org Offer, §6.3/§10) | dealer-side, outside signature |

**Signing rule (single, identical everywhere):**
```
signed_payload = record \ SIGNING_EXCLUDED
SIGNING_EXCLUDED = { pip:signature, pip:signed_at, pip:feed_hash, pip:feed_url,
                     pip:transfer_from, pip:roles, offers }
signature = Ed25519.sign( privkey, UTF8( canonical_json(signed_payload) ) )   # RFC 8032, over the bytes
feed_hash = "sha256:" + SHA256( canonical_json(signed_payload) )
```
canonical_json = RFC 8785 (keys sorted, no whitespace, Unicode not escaped).

**Trust / ownership:** cryptography proves "key K signed this". "K = the real brand" is proven by the
**key↔domain binding** (`pip:anchor_domain`, DNS TXT) + reputation. A PID is *evidence*, not a new
legal right; disputes → trademark/court.

## 3. Where to go by task (task → file)

| If you need… | Go to |
|---|---|
| PID / canonical JSON / signature / feed_hash algorithm | [`reference/python/pip_core.py`](reference/python/pip_core.py); spec §4, §23 |
| Full specification (normative) | [`spec/v2.2/PIP_Specification_v2_2.md`](spec/v2.2/PIP_Specification_v2_2.md) |
| The `I-0xx` invariant rules | master, "Invariants" section (grep `I-0`) |
| Signed-feed structure (JSON Schema) | [`schemas/signed-feed.schema.json`](schemas/signed-feed.schema.json) |
| Dealer listing / ownership transfer / key rotation / discovery | `schemas/{dealer-listing,transfer-offer,key-rotation,discovery-index}.schema.json` |
| HTTP API | [`openapi/pip-api-v2.2.yaml`](openapi/pip-api-v2.2.yaml) |
| JSON-LD context / Schema.org mapping | [`contexts/pip/v2.json`](contexts/pip/v2.json); spec §5.3, §6.1 |
| Reference values for tests (PID, feed_hash, vectors) | [`test-vectors/pip-test-vectors.json`](test-vectors/pip-test-vectors.json) |
| Run tests / verify the math | `reference/python/test_pip.py`, `reference/javascript/test_pip.mjs` |
| CLI utilities (generate/sign/validate/publish) | `scripts/*.py` |
| **Implement in a specific language** | `impl/<lang>.md` (one self-contained file per language — see §6) |
| UI: create a feed + keys (manufacturer) | [`site/pip-studio.html`](site/pip-studio.html) |
| UI: pull a feed, markup, updates (dealer) | [`site/openpip-dealer.html`](site/openpip-dealer.html) |
| Developer docs (mixed JS/Python/Go/PHP) | [`site/openpip-docs.html`](site/openpip-docs.html), [`DEVELOPER_GUIDE.md`](DEVELOPER_GUIDE.md) |
| Philosophy / why / governance / license | `PHILOSOPHY.md`, `GOVERNANCE.md`, `LICENSE`, `ROADMAP.md` |
| Compatibility with GMC/Schema.org/GS1 | `COMPATIBILITY.md`; spec §6, §7 |
| Glossary / FAQ | `GLOSSARY.md`, `FAQ.md` |
| Protocol change proposals (PRC) | `prc/PRC-*.md` |
| Master audit (history of fixes) | `AUDIT_PIP_Specification_v2_2.md` |
| The openpip.org website (spec) | [`site/TZ.md`](site/TZ.md); `site/index.html` + `site/tools/` planned post-pilot (see §7) |

## 4. Tree (with purpose)

```
spec/v2.2/PIP_Specification_v2_2.md   ← MASTER (normative source of truth)
AUDIT_*.md                            master audit (defect/fix history)
reference/
  python/pip_core.py                  REFERENCE: derive_pid, canonical_json, signing_payload, compute_feed_hash
  python/test_pip.py                  runs test-vectors/*.json (61 cases, 41 must_pass; single command)
  javascript/pip-core.js, test_pip.mjs mirror JS reference
impl/
  python.md javascript.md go.md php.md  per-language self-contained implementation guides (§6)
schemas/*.json                        contracts: signed-feed (main), dealer-listing, transfer-offer, key-rotation, discovery-index
openapi/pip-api-v2.2.yaml             HTTP API
contexts/pip/v2.json                  JSON-LD context (Schema.org)
test-vectors/pip-test-vectors.json    reference PIDs/feed_hash/signatures
scripts/*.py                          CLI: generate-pid, sign-feed, validate-feed, publish-feed, index-snapshot, verify-deny-list
pilot/floksipet/                      producer pilot: build.{py,php} + verify.{py,php} (XML feed OR CSV → signed bundle), GUIDE.md/DEALER.md, sample-catalog.csv, .well-known/pip/index.json (real key; private.key gitignored)
site/
  pip-studio.html                     manufacturer: keys + signed feed + ZIP/CSV (entry tool)
  openpip-dealer.html                 dealer: verify feed, MSRP baseline, markup, subscribe to updates
  openpip-docs.html                   developer docs + examples in 4 languages
registry/carriers.json                carrier registry (postal codes)
deny-lists/global.json                open deny-list
.well-known/pip-pubkey.json           example key publication
DEVELOPER_GUIDE.md                    dev onboarding (text, step-by-step) — repo root
site/TZ.md                            openpip.org site spec (TZ); site/index.html + site/tools/ planned post-pilot
archive/PIP_Patch_v2.2.md             obsolete (merged into master) — not a source
README_UA.md / README_EN.md           human entry doors (value, no jargon)
PHILOSOPHY / GOVERNANCE / ROADMAP / COMPATIBILITY / GLOSSARY / FAQ / CONTRIBUTING / SECURITY / LICENSE / CHANGELOG / IMPLEMENTATIONS
prc/                                  protocol change proposals (RFC-style)
.github/                              CI + issue/PR templates
```

## 5. How to verify any change (Verify)

```bash
# 1) math/vectors (must be 36/36)
python3 reference/python/test_pip.py
# 2) schema validity
python3 -m json.tool schemas/signed-feed.schema.json >/dev/null
# 3) prototype↔spec consistency (sweep) — PID is 16 Base58 chars, not 10
grep -rnE 'base58[A-Za-z]*\(.*\)[^;]*(slice|substr)\([^)]*0, ?10' site/ impl/   # expect empty (10-char PID = bug)
grep -rn "mutable\|9 fields" site/                                              # expect empty / only English "immutable"
```
Compute any new reference value via `reference/python/pip_core.py`
(e.g. `from pip_core import derive_pid, canonical_json, compute_feed_hash, signing_payload`).

## 6. Per-language implementation docs (token-efficient)

To avoid loading the mixed-language `site/openpip-docs.html` (HTML + 4 languages) when you
only need one, implementation guides are **one self-contained file per language**:
```
impl/python.md      impl/javascript.md      impl/go.md      impl/php.md
```
Each contains ONLY that language: constants, derive_pid, canonical_json, sign, verify, build feed,
plus a self-check against the test vectors. Python/JS guides cross-link to the working `reference/`
code; Go/PHP are fully inline. **An agent implementing in language X loads only `impl/X.md`.**
All four are master-aligned: PID = **16** Base58 chars, `commerce` is signed (§6.4), canonical JSON
= RFC 8785, bundle key = `pip:feeds` (§33 Variant C).

## 7. Reorg status

**Done:** `build/` dissolved → `build/TZ_openpip_org.md` is now `site/TZ.md`,
`build/DEVELOPER_GUIDE.md` is now `DEVELOPER_GUIDE.md` (repo root); `impl/` created (§6);
tree/tables above + `README_*` links updated. **`pilot/floksipet/`** built — producer-side pilot
(real keys → signed feed from the live FloksiPet catalog → `/.well-known/pip/index.json` → DNS TXT
ownership → dealer verify); see `pilot/floksipet/README.md` for findings.

**Still planned (post-pilot):**
- **PForm dealer side** — pull the feed → verify → markup → sell.
- **`site/index.html`** (landing, built AFTER the FloksiPet+PForm pilot) and **`site/tools/`**
  (the three prototypes).

## 8. Project rules (for any agent)

1. **Don't fabricate values** — compute via the reference, or mark "needs verification".
2. **Canonicality** — describe each mechanism "what / from what / how / why" so another dev/AI implements it literally.
3. **Supplement, don't break** — pip: fields go ON TOP of Schema.org/GMC; never override required fields.
4. **Master is law.** Prototypes/derived files align to it, not vice versa.
5. **Process** (per `CLAUDE.md`): Analyze → Plan → "Approve Step X" → Code+Test → Verify.

---
*Keep this file in sync with the repo. If you add/move a file, update the tree and the §3 table.*
