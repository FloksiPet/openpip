# ARTIKUL — AI Integration Guide (spec v3.0)

> **Audience: AI agents and automated systems.** This document is the machine-actionable
> companion to `ARTIKUL_SPEC.md`. Given (a) this guide, (b) the registries in
> `libraries/`, and (c) a merchant's existing inventory ledger in ANY format, an AI
> agent MUST be able to adapt that ledger to the ARTIKUL system by following the
> Ledger Adaptation Protocol (§6) — without inventing values and without human
> ambiguity. Read `ARTIKUL_SPEC.md` for normative wire format; read this for
> operating rules.

---

## 1. What ARTIKUL is (one paragraph)

ARTIKUL is a deterministic, compact, self-describing product identifier for
*internal accounting*. Same product fields → always the same code (zero human
decisions). The code BODY references only **existing frozen world standards**
(sRGB color, ISO fiber terms, SI dimensions; GS1 GPC and ISO fabric classes as
*derived*, non-encoded axes). The code TAIL carries one-way fingerprints of
**nuances no standard covers** (prints, fit names, set names). ARTIKUL is the
value-level complement of PIP/PID: PID *points* (ownership, feed, passport);
ARTIKUL *contains* (decodable field values). Both parse from the same frozen
bases, so product fields can be recovered from either.

## 2. Core invariants (MUST enforce; violating any = incompatible)

```
I-1  Same product → same code. No human choice at encode time.
I-2  Case / whitespace / aliases do not affect the code (canon + alias resolve).
I-3  Modifier flag order irrelevant (bitmask).
I-4  Set member order irrelevant (sorted before fingerprint); quantities ARE part of identity.
I-5  A code is immutable. A changed defining attribute = a NEW product, new code.
I-6  Mandatory field missing → error, no code. Optional absence = legal frozen value.
I-7  Body decodes back with registries + public standards only (no central lookup).
I-8  Tail is deterministic and one-way (verify-only).
I-9  Registry/recipe change → version bump. Old codes stay valid under old version.
I-10 One engine serves all product types (recipes differ, algorithm doesn't).
I-11 Set composition lives in a registry, not in the code. Set code length is CONSTANT.
I-12 Bit stream is canonical: recipe defines order and widths; no field tags.
I-13 Derived axes (GPC brick, ISO fabric class) are computed via versioned maps, never encoded.
I-14 Body references only real frozen standards. Internal registries ONLY for names,
     labels, modifiers, prints. NEVER present an internal list as a standard.
```

## 3. Wire format (normative summary; reference: `reference/artikul.py`)

```
SIMPLE ITEM = HEADER(24 bits) + BODY + [TAIL]
SET         = <main member's full code> "." <suffix>
suffix      = HEADER(kind=1) + fp32(composition) [+ set_name tail(3 bytes)]

HEADER: ver(4)=1 | kind(1) 0=item,1=set | tail(1) | recipe_id(12) | recipe_ver(6)
TRANSPORT: Crockford Base32 (alphabet 0-9 A-Z minus I,L,O,U). Decode maps I/L→1, O→0, U→V.
           '-' is Crockford cosmetic and MUST be stripped. '.' is STRUCTURAL (set separator):
           split on '.' BEFORE base32 decoding. First char: item='2', set suffix='3'.
CANON:     canon(s) = NFC(s).strip().lower().collapse_whitespace()
TAIL FP:   sha256(canon(text))[0:N]
SET FP:    members as (CODE, qty), qty>=1; sort by CODE; join "CODE*QTY" with "|";
           fp = sha256(utf8)[0:4]. Main member MUST be in the composition; if the
           merchant does not declare a main member, the deterministic anchor is the
           lexicographically smallest member code.
COLOR:     body stores raw sRGB uint24 (presence bit + 24 bits). Input resolves via
           palette (name→hex) or literal #RRGGBB. Out-of-palette value = a PRINT → tail.
OPTENUM:   optional enum = presence bit + registry index (e.g. origin_country, ISO 3166-1).
           Absence is a legal frozen "unspecified" value.
FLAGS:     fixed width = registry capacity (appending a flag never bumps the recipe).
RECIPE FP: sha256(canonical_json({type,id,version,is_set,fields:[[name,kind,width]…],
           tail:[[name,nbytes]…]})) — canonical JSON: sorted keys, separators ",",":",
           UTF-8 unescaped. Ports MUST reproduce identical fingerprints.
```

Current recipes: `CLOTHING (1,v3)`, `MATTRESS (3,v3)`, `SET (2,v2)` — field tables in
`ARTIKUL_SPEC.md §6`. Test vectors in spec header MUST pass on every port.

**Two independent axes people conflate — keep them separate:**
- `brand` (whose trademark; internal, anchored to PIP `brand_owner_id`) vs
  `origin_country` (where physically made; external, ISO 3166-1 alpha-2). A mattress may be
  `brand=Floksi Pet` AND `origin_country=CN`. Never put a country in the brand registry.
- Distinct product categories get **distinct type registries and distinct recipes**, not one
  shared list: clothing uses `product_type`, mattresses use `mattress_type`. This keeps each
  category's fields clean (a mattress has no size/mods; clothing has no dimensions).

## 4. The two-layer value rule (the philosophy in one table)

| Question about an axis | Answer | Where it goes |
|---|---|---|
| Does a world frozen standard define its VALUES? (color→sRGB, fiber→ISO 2076/6938 + EU 1007/2011, dimensions→SI, country→ISO 3166-1) | yes | BODY, encoded directly (external) |
| Does a standard exist but coarser than the merchant needs? (category→GS1 GPC, fabric class→ISO 8388/3572) | yes, coarse | operational value in BODY via internal registry; standard axis as **derived map** (I-13) |
| Is it a name/label the merchant made up? (product type wording, trade fabric name, brand size label, modifiers) | no | BODY via **internal frozen registry** (readable, append-only) |
| Is it free-form flavor text? (print/pattern name, fit name, set name) | no | TAIL fingerprint; verbatim text stays in the product card |

**Decision rule for any new axis you meet in a ledger:** walk this table top-down;
first row that matches wins. If unsure between rows 3 and 4: values that recur and
need to be *decoded back* → registry (row 3); values that only need to be
*distinguished* → tail (row 4).

## 5. File contracts

### 5.1 `libraries/dictionaries.json` — frozen registries
```
{ "<axis>": { "id", "version", "capacity", "source": "external|internal",
              "entries": [canonical strings, APPEND-ONLY],
              "aliases": { "input variant": "canonical" },          // additive anytime
              "derived_<std>": { canonical → standard code|null } } // versioned map
  "palette": { "entries": [{ "name", "hex", "review"? }], "aliases": {...} } }
```
Rules: never reorder/delete entries; index = position = eternal. `capacity` fixes bit
width, never changes. Alias additions never bump versions. Palette is NOT positional
(hex is encoded, not index) — but a frozen entry's hex MUST never change.
`review: true` = proposed, awaiting owner confirmation BEFORE freeze; warn if used.

### 5.2 `libraries/feed_mappings.json` — per-ledger decomposition rules
Maps the merchant's raw columns onto spec axes: `material_map` (one column → fiber +
fabric), `name_map` (type + modifiers packed in one string), `size_rules` (dimension
patterns → dim fields), `color_rules` (base color vs print vs assorted), defaults,
print alias unification. This file is per-merchant; registries are shared.

### 5.3 `libraries/sets_catalog.json` — set composition registry
`full_set_code → { main, members: [[code, qty]…] (sorted), name, composition_fp }`.
Analogous to GS1 GDSN for predefined assortments: the code identifies, the registry
enumerates.

## 6. Ledger Adaptation Protocol (LAP) — follow exactly

Given a merchant ledger (CSV/XLSX/DB/feed), an AI agent MUST:

**LAP-1. Inventory the columns.** Parse ALL rows. Extract per-column unique values
with frequencies. Identify identity axes (affect what the product IS) vs bookkeeping
(stock, price, photos — passthrough, never encoded).

**LAP-2. Classify each identity axis** using the §4 table. Typical findings:
- one "material" column packing fiber+fabric → split via `material_map`;
- type strings packing modifiers ("jumpsuit snood") → split via `name_map`;
- a "color" column that is really print names → apply color_rules (§6, LAP-4);
- size labels mixing scales ("2", "M", "30x38") → label registry + dim pattern rule.

**LAP-3. Draft mappings, NEVER invent silently.** For every unique raw value produce
one of: (a) exact registry/alias hit; (b) proposed mapping flagged `"review": true`
with the open question stated; (c) entry in an `unresolved` list. Categories (b) and
(c) MUST go to the owner for confirmation. An AI MUST NOT guess trade-fabric fiber
content, color hex, or ambiguous type names without a review flag.

**LAP-4. Color rule (verbatim, in priority order):**
```
1. canon(value) or alias resolves in palette  → base color (body sRGB)
2. value is literal #RRGGBB                   → base color (body sRGB)
3. value in assorted_values ("assorted"…)     → color ABSENT, print ABSENT
   (stock does not distinguish colors; identical code for all — mirrors the ledger)
4. empty                                      → color ABSENT by default. A merchant MAY
   instead choose to DROP or HOLD rows with a blank required nuance (an intentional,
   configured per-ledger decision — never silently guess a value). The Floksi pilot drops
   truly-blank-color rows (distinct from "assorted").
5. anything else                              → PRINT: verbatim text to the print
   column (tail fp); body color ABSENT. Unify spelling via print_aliases first.
```
Composite two-tone values ("gray+pistachio") are prints (rule 5) unless the owner
promotes them to palette entries.

**LAP-5. Extend registries append-only.** New types/fabrics/sizes/flags → append to
`entries`. New spelling of existing value → alias. NEVER insert, reorder, delete.

**LAP-6. Convert and report.** Emit **one normalized table PER product category** —
distinct categories have distinct recipes, distinct type registries, and distinct column
schemas, so they MUST NOT share one mixed sheet (the Floksi pilot emits `clothing.csv` +
`mattress.csv`; a mattress has no size/mods column, clothing has no dimensions/origin
column). Plus a conversion report (counts per category, mappings used, review-flagged items
exercised, rows dropped) and an `unresolved` review file. Rows with unresolved values get
NO code (I-6) — they are listed, not guessed.

**LAP-7. Owner review gate.** Present: review-flagged mappings, proposed palette
hexes, unresolved values. Apply owner decisions (edit mappings/palette), re-run.
Iterate until unresolved = 0 or explicitly parked.

**LAP-8. FREEZE.** After owner sign-off: palette hexes and mappings become immutable
(I-5/I-9 apply). Only then are generated codes authoritative. Any later change =
version bump, old codes remain valid under old versions.

**LAP-9. Verify.** Run the reference implementation self-test; all spec test vectors
MUST match byte-for-byte. Round-trip N random converted rows (encode→decode→compare).
Duplicate codes across rows = SAME product (legitimate dedup signal, not an error).

## 7. Sets (bundles) — operating rules

- A SET exists only when several *self-sufficient* products are sold together
  (jumpsuit + hat). Built-in/removable parts and "2-in-1" features are **modifier
  flags of a simple item**, NOT sets.
- Set code = main member's code + `.` + constant-length suffix. 100 SKU mix → same
  suffix length. Composition (with quantities) goes to `sets_catalog.json`.
- Multipack (N identical) and bundle (distinct members) are the same mechanism;
  the GMC distinction (`multipack` vs `is_bundle`) is derived: all members equal →
  multipack.
- The "main/featured member" is merchant input (like GMC bundle's featured product);
  default deterministic anchor = lexicographically smallest member code.

## 8. Interop mapping (PIP / GMC / GS1 / Schema.org)

| ARTIKUL | PIP invariant | GMC | Schema.org |
|---|---|---|---|
| body color (sRGB hex) | `color` | `color` | `color` |
| body fiber (ISO term) | `material` | `material` | `material` |
| derived GPC brick of type | category | `google_product_category` (via GPC↔GPT map) | `category` |
| size label + size chart card | `size_code` | `size` | `size` |
| tail print (fp) + card text | `additionalProperty` (pattern) | `pattern` | `pattern` |
| set code | assortment PID + members | `is_bundle` / `multipack` | `ProductCollection` |
| recipe id+ver+fingerprint | publishable like a PRC | — | — |

Cross-check property: the PIP feed carries readable print text; the ARTIKUL tail
carries its fingerprint → `fp(feed.pattern) == tail bytes` verifies feed/code
consistency without a server.

## 9. Hard prohibitions (DO NOT)

- DO NOT reorder, renumber, or delete registry entries. Ever.
- DO NOT change a frozen palette hex or a frozen mapping (bump versions instead).
- DO NOT invent standard codes (GPC bricks, ISO terms) — verify or leave `null`+TODO.
- DO NOT put price, stock, photos, or any market state into the code.
- DO NOT emit a code with a missing mandatory field ("fill it later" does not exist).
- DO NOT treat the article as a public identifier — that is PID's role.
- DO NOT store set members inside the set code.
- DO NOT auto-merge rows whose codes collide — equal codes = same product by design;
  surface them for stock consolidation.
- DO NOT let spreadsheet software coerce code columns to numbers (force TEXT format).

## 10. Verification checklist for any port (GAS / PHP / JS / SQL)

```
[ ] Crockford encode/decode incl. I/L/O/U folding and '-' stripping
[ ] '.' split BEFORE base32; item codes start '2', set suffixes start '3'
[ ] canon() identical (NFC, trim, lower, collapse spaces)
[ ] alias resolution before index lookup
[ ] color: presence bit + uint24; palette name ↔ hex; literal hex accepted
[ ] optenum: presence bit + registry index; absence decodes to null
[ ] flags fixed width = capacity; order-insensitive
[ ] tail fps: sha256(canon)[0:N]; presence bits before fp bytes
[ ] set fp: sorted "CODE*QTY|…" sha256[0:4]; qty≥1; main ∈ members
[ ] all spec §"Тест-вектори" match byte-for-byte
[ ] recipe fingerprints match reference output
```

*ARTIKUL AI Guide for spec v3.0 — companion of `ARTIKUL_SPEC.md`. Source of truth:
`reference/artikul.py`.*
