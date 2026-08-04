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
**key↔domain binding** (`brand_owner_id` when it is a domain, DNS TXT — §18.3) + reputation. A PID is *evidence*, not a new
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
| **Optional extensions (logistics, encryption, articles)** | [`modules/README.md`](modules/README.md) — read BEFORE designing anything "as a module" |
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
pilot/floksipet/                      producer pilot (real key; private.key gitignored)
  build.{py,php} verify.{py,php}      XML/CSV catalogue → signed feeds; verify.py checks the published set
  split-bundle.py                     bundle → one {pid}.json per product + signed pointer index
  resign-brand-owner-id.py            one-off: emit brand_owner_id, drop pip:anchor_domain (I-054)
  .well-known/pip/index.json          §34 discovery_index (pid + feed_hash + seq), signed
  .well-known/pip/bundle.json         §33 Variant C — whole catalogue, for bulk sync
  .well-known/pip/{pid}.json          §33 Variant A — one signed feed per product (661)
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
modules/README.md                     OPTIONAL extensions: what a module is, why, and the register
modules/articles/                     ARTIKUL v3.0 — deterministic self-decoding article code; may serve as pip:product_nonce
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

## 9. Topic index — every place a mechanism is described

**Why this exists.** A single mechanism is described in many places at once: the DNS TXT record
appears in **10** spots in the master plus 4 more in code and guides; QR in **8**; LPN in **15**;
Web Trust in **27**. They drifted apart exactly as you would expect, and every drift was then
re-litigated from scratch. This table ends that: before writing about a mechanism, read **every**
place listed for it.

**Two rules, and they are the point of this section:**

1. **One NORMATIVE source per mechanism** (bold below). Everything else references it and
   MUST NOT restate the format. When they disagree, the normative source wins and the others
   are bugs.
2. **Never invent.** Do not introduce a field, format, endpoint or entity that is not already in
   one of the listed places. If something is genuinely missing, say "not specified" and open a
   PRC — do not fill the gap with a plausible-looking invention. Several such inventions have
   already had to be removed (`/api/validate`, "Standard PIP QR payload format").

| Mechanism | **Normative** | Also mentioned in | Code / UI | Vectors | ⚠ Known conflicts |
|---|---|---|---|---|---|
| **PID derivation** | **§4.2** | §2.1, §3, §4.3–4.7, §21.2, §24.1, A.2, D.2 | `pip_core.derive_pid`, `scripts/generate-pid.py`, `site/pip-studio.html` | D.2, A.2 | — |
| **`product_nonce`** | **§4.2** | §4.7, §5.2, GLOSSARY, I-001 | chosen by the publisher | D.2 | **Content is entirely the publisher's choice** — "any unique string" (§4.2). Requirements are only: unique per key, never changes. The pilot uses `{customs code}.{product id}`; that is one publisher's decision, NOT a protocol rule — do not present it as a convention. It is a **signed, public** field, so whatever goes in it is published forever (PRC-0004 practical questions, I-065) |
| **Canonical JSON** | **§23.3** (RFC 8785) | §6.6, §12, §23.1, §23.4–23.5, I-020, A.5, D.3 | `pip_core.canonical_json` | D.3 | — |
| **Signature / signing_payload** | **§23.3** | §5.2, §15.1, §23.2, §23.4, I-019, I-047, I-052 | `pip_core.signing_payload`, `scripts/sign-feed.py` | D.4 | — |
| **feed_hash / hash chain** | **§23.5** | §6.6, §13.1, §23.2–23.4, I-021, D.4, D.5 | `pip_core.compute_feed_hash` | D.4, D.5 | — |
| **DNS TXT record** | **§18.1** | §2.2, §16.2, §17.2, §17.3, §18.1, §34.1, ADR-R03, I-030, A.4, D.8 | `scripts/generate-pid.py`, `site/pip-studio.html`, `pilot/floksipet/GUIDE.md` | A.4, D.8 | **RESOLVED (PRC-0003).** One form: `pip1 k=ed25519 pubkey=<raw base64url>` — one record per KEY, never per product. §16.2/§17.3/§34.1/ADR-R03/A.4/D.8 now reference §18.1 instead of restating it. The `base64url:` prefix is forbidden in DNS and accepted in `?pubkey=` (§22 ↔ I-036/D.4b reconciled). Live record already matches. Test vectors `D.8` still assert the OLD form and have no runner — see the harness waiver. |
| **Anchor domain (key↔domain)** | **§18.3** | §6.2, §8.2, §16.2, §17.3, I-054–I-056, §30.2 | `pilot/floksipet/build.py`, `scripts/validate-feed.py` (S15–S17) | E-none yet | **RESOLVED (PRC-0003).** The anchor IS `brand_owner_id` when that value is a domain (§8.2 `is_domain` test); `pip:anchor_domain` exists ONLY for the non-domain case and MUST NOT be sent alongside (I-054). Direction is always feed → domain → DNS (I-056); never infer the owner from where the file was found. Container headers are advisory (I-058). |
| **Product QR** | **does not exist** | §4.3 mentions QR as a carrier medium, no format | `site/openpip-dealer.html` (working convention, marked non-normative) | — | **The buyer-facing QR is unspecified.** §19.5 is the *shipping label*, not the product. **No PRC covers this** — PRC-0003 is key↔domain binding and mentions QR zero times. Needs an owner before anyone invents a format. |
| **Shipping QR / LPN** | **§19.2, §19.5** | §3, §9.4, §19.1–19.4, ADR-018, I-003, I-006, I-015, App. B, D.7 | `registry/carriers.json` | D.7 | **LPN means two things**: "physical unit" (§3, §19.1) vs "shipment" (GLOSSARY, `{CARRIER}-{WAYBILL}`). App. B `inventory_items.lpn NOT NULL` contradicts §19.3 ("no LPN before dispatch"). Multiple items per parcel break `UNIQUE`. → Step 4 |
| **Carrier registry** | **`registry/carriers.json`** | §19.3, §20, App. B, `/api/v1/carrier/{prefix}` | `registry/carriers.json` (11 carriers) | — | §20 SQL and the JSON disagree on nearly every field name and type (`prefix`/`code`, `carrier_name`/`name` object, `api_endpoint` URL / `api_available` bool). §20 says the file "will become" open — it already is. → Step 4 |
| **Feed file structure** | **§33** | §21.1, §34.1, I-049, I-051 | `pilot/*/build.py`, `scripts/validate-feed.py`, `site/pip-studio.html` | `test-vectors/golden-bundle.json` | **Partly resolved.** The pilot now publishes correctly: `index.json` = §34 `discovery_index`, `bundle.json` = §33 Variant C, one `{pid}.json` per product (§33 Variant A) — see `split-bundle.py`. **Still open:** `site/pip-studio.html` writes a `bundle` to `index.json` (the §34 collision), and `schemas/discovery-index.schema.json` describes a third thing entirely (an index operator's crawl record, not a publisher's index) — the name collides with §34. |
| **Mixed-owner feeds** | **forbidden by I-051** | §33, §34.2 | `scripts/validate-feed.py` (enforces it) | — | **RESOLVED (PRC-0003).** §33 Variant D `aggregate` simply omits `pip:owner_pubkey`; I-051 applies only where an owner IS declared, so it needed no weakening (I-057). |
| **Web Trust** | **§16.3** | 27 places — §1, §2.1, §4.5, §6.2, §8.2, §16.\*, §17.1, §24.1, §24.5, ADR-R02, ADR-021, ADR-023, I-018, I-033, I-035, §29.2, App. B | not implemented | — | Weights are `1.0-alpha` (OPEN-1). ≥60% of the score requires owning a domain, which works against small producers — see ROADMAP RM-4 |
| **Access Level** | **§17.2** | §16.5, §17.1, §17.3, §24.2–24.3, ADR-021, I-030, §29.2, §30.2, App. B | not implemented | — | §17.3 says verification is free but "may be paid" — the FAQ must not promise otherwise |
| **Ownership roles** | **§8.2** | §8.3–8.5, §9, ADR-016, I-005, I-031, App. B | — | — | `brand_owner_id` is now required by the schema and checked by `validate-feed.py` (S15–S17) and is signed in every pilot feed. `manufacturer_id` / `registered_by` are declared in the schema but optional per §9.1 and still absent from published feeds; `manufacturer_id` also stays an unverifiable self-declaration until Challenge (§29) has an index. |
| **Dealer listing** | **§10** | §6.3, §9.2–9.4, §14, ADR-017, I-025, I-026, I-034 | `schemas/dealer-listing.schema.json`, `site/openpip-dealer.html` | — | — |
| **MSRP / `commerce`** | **§6.4** | §5.2, §6.3, §9.2, §23.3, I-052 | `pilot/*/build.py` | — | — |
| **Lifecycle states** | **§32.1–32.3** | §31.3, §32.4, I-047, I-048, App. B, E.2 | `scripts/validate-feed.py` | E.2 | Do not confuse `pip:status` (lowercase, signed) with `product_versions.state` (uppercase, DB-only) — §32.4 |
| **Ownership transfer** | **§31.3** | NFT preface, §8.2, §29.1, §31.\*, I-046, App. B | `schemas/transfer-offer.schema.json` | E.1 | — |
| **KeyRotation** | **§30.1–30.2** | §23.2, I-024, App. B | `schemas/key-rotation.schema.json` | — | §30.2 emergency path needs an index that does not exist → no recovery without a domain |
| **Deny list** | **§24.5** | §24.1, I-037 | `deny-lists/global.json`, `scripts/verify-deny-list.py` | — | Repo and `DENY_LIST_PUBKEY` do not exist; documented as Phase 2, fail-open |
| **HTTP API** | **§22** | §11, §13, §21.6, §22.z, §22.w, §29.2, §31.8, I-029, I-044 | `openapi/pip-api-v2.2.yaml` | — | **Spec and OpenAPI disagree on 12 of 22 endpoints** (8 specified but absent, 4 present but unspecified, incl. `/p/{pid}/verify`). Not deployed. → Step 3 |
| **Variants / ProductGroup** | **§25.1** | §3 (`parent_pid`), §6.1, §7.2, I-038–I-043 | — | — | — |
| **Modules (optional extensions)** | **`modules/README.md`** | `prc/PRC-0005` (confidential), `prc/PRC-0006` (logistics) | `modules/articles/` (written) | `modules/articles/reference/artikul.py` self-check | Scaffold only: the decisions exist as PRCs, the module texts do not. A module NEVER changes the core and is always optional; a feed does not declare which modules it uses — that is visible from the fields present. Before designing anything "as a module", read `modules/README.md` first |

**Reading a row.** "Normative" is what you implement. "Also mentioned" is what you must check for
contradictions before you change anything. "Known conflicts" are already-diagnosed defects — do
not re-diagnose them, and do not silently "fix" them by inventing a resolution; they have an owner
(a Step or a PRC).

---
*Keep this file in sync with the repo. If you add/move a file, update the tree and the §3 table.*
*If you add or change a mechanism, update its row in §9 — including its conflicts.*
