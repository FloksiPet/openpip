# PIP v2.2 — PHP implementation guide

> **Self-contained.** There is no `reference/` for PHP — this file is the full implementation.
> **Master:** [`spec/v2.2/PIP_Specification_v2_2.md`](../spec/v2.2/PIP_Specification_v2_2.md).
> **Rule #1:** never invent a PID/hash/signature — compute it with this code, then check it against
> [`test-vectors/pip-test-vectors.json`](../test-vectors/pip-test-vectors.json).

Requires `ext-sodium` (bundled with PHP 7.2+) and `ext-gmp` (for Base58). PHP 8.1+.

## Full implementation

```php
<?php
// PIP v2.2 — PHP implementation

const PIP_CONSTANT = "3.14159265358979323846264338327950288";
const PROTOCOL_ID  = "pip/1.0/db8dc559";
const GENESIS_HASH = "sha256:" . "0000000000000000000000000000000000000000000000000000000000000000";
const BASE58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz";

// Transport + presentation fields kept OUT of the signature. Everything else IS signed.
const SIGNING_EXCLUDED = ['pip:signature','pip:signed_at','pip:feed_hash','pip:feed_url',
                          'pip:transfer_from','pip:roles','offers'];

// ── Encoding ──────────────────────────────────────────────────────
function base58Encode(string $bytes): string {
    $n = gmp_import($bytes);
    $r = '';
    while (gmp_cmp($n, 0) > 0) {
        [$n, $rem] = gmp_div_qr($n, 58);
        $r = BASE58[gmp_intval($rem)] . $r;
    }
    foreach (str_split($bytes) as $b) {
        if (ord($b) !== 0) break;
        $r = BASE58[0] . $r;
    }
    return $r;
}

function b64uEncode(string $bytes): string {
    return rtrim(strtr(base64_encode($bytes), '+/', '-_'), '=');
}
function b64uDecode(string $s): string {
    $s = str_replace('base64url:', '', $s);
    return base64_decode(strtr($s, '-_', '+/') . str_repeat('=', (4 - strlen($s) % 4) % 4));
}

// ── Canonical JSON (RFC 8785: sorted keys, no whitespace, unicode preserved) ──
function canonicalJson(mixed $v): string {
    if (is_array($v) && array_is_list($v)) {
        return '[' . implode(',', array_map('canonicalJson', $v)) . ']';
    }
    if (is_array($v)) {
        ksort($v);
        $parts = [];
        foreach ($v as $k => $val) {
            $parts[] = json_encode((string)$k, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES)
                     . ':' . canonicalJson($val);
        }
        return '{' . implode(',', $parts) . '}';
    }
    // JSON_UNESCAPED_SLASHES is REQUIRED: PHP escapes "/" by default → "https:\/\/" would break
    // cross-impl signatures (the Python/JS reference does NOT escape slashes).
    return json_encode($v, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
}

// ── PID — 16 Base58 chars ─────────────────────────────────────────
function derivePid(string $pubkeyHex, string $nonce): string {
    $hash = hash('sha256', PIP_CONSTANT . $pubkeyHex . $nonce, true);
    return substr(base58Encode($hash), 0, 16);   // 16 — NOT 10
}

// ── Keys ──────────────────────────────────────────────────────────
function generateKeypair(): array {
    $seed    = random_bytes(32);
    $keypair = sodium_crypto_sign_seed_keypair($seed);
    $pub     = sodium_crypto_sign_publickey($keypair);
    return ['seed' => b64uEncode($seed), 'pubkey' => b64uEncode($pub),
            'pubkey_hex' => bin2hex($pub), '_priv' => sodium_crypto_sign_secretkey($keypair)];
}

// ── Build a feed (signed payload = invariant + localized + commerce + pip: core) ──
// Each PID is the head of its OWN hash chain (§13, §23.5): pip:prev_hash links a product's
// future revisions, not neighbouring products in the bundle. Every product built here is a
// fresh genesis (pip:seq=1, pip:prev_hash=GENESIS_HASH) — per master §D.5 ("Перший фід кожного
// pid (seq=1) MUST мати pip:prev_hash = GENESIS") and §23.4 step 5 (stored_feed_hash[pid][seq-1]
// — keyed by pid, not by bundle position). Matches reference/python/pip_core.py validate_genesis()
// and pilot/floksipet/build.py (sign_product: "every bundle member is independently a genesis feed").
// §8.2 normative test: ':' → registry code/URL/IPv6; no '.' → handle.
function isDomain(string $boi): bool {
    return strpos($boi, ':') === false && strpos($boi, '.') !== false;
}

// $brandOwnerId is a §9.1 MUST. When it IS a domain it is also the anchor for the DNS check
// (§18.3), so $anchorDomain MUST NOT be sent as well (I-054) — pass it only when
// $brandOwnerId is not a domain, e.g. "EDRPOU:12345678". Both fields are signed.
function buildFeed(array $products, string $seedB64u, string $brandOwnerId,
                   array $roles = ['creator'],
                   string $feedUrl = '', string $anchorDomain = ''): array {
    $kp      = sodium_crypto_sign_seed_keypair(b64uDecode($seedB64u));
    $priv    = sodium_crypto_sign_secretkey($kp);
    $pub     = sodium_crypto_sign_publickey($kp);
    $pubB64u = b64uEncode($pub);
    $pubHex  = bin2hex($pub);

    $records  = [];

    foreach ($products as $prod) {
        $pid = derivePid($pubHex, $prod['nonce']);
        $sp = [
            'invariant'         => $prod['invariant'] ?? (object)[],
            'pip:pid'           => $pid,
            'pip:prev_hash'     => GENESIS_HASH,
            'pip:product_nonce' => $prod['nonce'],
            'pip:protocol_id'   => PROTOCOL_ID,
            'pip:pubkey'        => "base64url:{$pubB64u}",
            'pip:seq'           => 1,
            'pip:status'        => 'active',
            'pip:vid'           => 1,
        ];
        $sp['brand_owner_id'] = $brandOwnerId;                                 // §9.1 MUST — signed
        // I-054: when brand_owner_id IS a domain it is already the anchor (§18.3),
        // so pip:anchor_domain MUST NOT be sent as well.
        if ($anchorDomain && !isDomain($brandOwnerId)) $sp['pip:anchor_domain'] = $anchorDomain;
        if (!empty($prod['localized'])) $sp['localized'] = $prod['localized']; // signed text/media
        if (!empty($prod['commerce']))  $sp['commerce']  = $prod['commerce'];  // signed MSRP (§6.4)
        $canonical = canonicalJson($sp);
        $sig       = sodium_crypto_sign_detached($canonical, $priv);

        $rec = array_merge($sp, [
            'pip:roles'     => $roles,
            'pip:signature' => 'base64url:' . b64uEncode($sig),
            'pip:signed_at' => gmdate('Y-m-d\TH:i:s\Z'),
        ]);
        if ($feedUrl)                $rec['pip:feed_url'] = $feedUrl;
        if (!empty($prod['offers'])) $rec['offers']       = $prod['offers']; // dealer offer — UNSIGNED (§6.3/§10)
        $records[] = $rec;
    }

    $index = [
        'pip:feed_version' => '2.2',
        'pip:feed_type'    => 'bundle',
        'pip:owner_pubkey' => "base64url:{$pubB64u}",
        'pip:protocol_id'  => PROTOCOL_ID,
        'pip:roles'        => $roles,
        'pip:generated_at' => gmdate('Y-m-d\TH:i:s\Z'),
        'pip:feeds'        => $records,   // §33 Variant C: "pip:feeds", NOT "products"
    ];
    return $index;   // header is advisory only (I-058) — every fact is inside each signed feed
}

// ── Verify a feed ─────────────────────────────────────────────────
// A seq==1 record is always its own genesis (pip:prev_hash == GENESIS_HASH), regardless of
// its position in pip:feeds[] — the hash chain is keyed per pid (§23.4 step 5), not by bundle
// order. Checking against a running $prevHash across different products is WRONG (that was a
// bug in an earlier version of this guide) and rejects every valid multi-product bundle.
function verifyFeed(array $index): array {
    $errors = [];
    if (($index['pip:protocol_id'] ?? null) !== PROTOCOL_ID) $errors[] = 'wrong protocol_id';
    $records = $index['pip:feeds'] ?? $index['products'] ?? [];   // accept legacy "products"
    foreach ($records as $i => $p) {
        if ((int)($p['pip:seq'] ?? 0) === 1 && ($p['pip:prev_hash'] ?? null) !== GENESIS_HASH) {
            $errors[] = "[$i] genesis record must have pip:prev_hash == GENESIS_HASH";
        }
        $sp = array_diff_key($p, array_flip(SIGNING_EXCLUDED));
        $canonical = canonicalJson($sp);
        $pub = b64uDecode($p['pip:pubkey']);
        $sig = b64uDecode($p['pip:signature']);
        if (!sodium_crypto_sign_verify_detached($sig, $canonical, $pub)) $errors[] = "[$i] invalid signature";
        if (derivePid(bin2hex($pub), $p['pip:product_nonce']) !== $p['pip:pid']) $errors[] = "[$i] PID mismatch";
    }
    return ['valid' => empty($errors), 'errors' => $errors];
}
```

## Self-check (must reproduce the canonical vectors)

```php
assert(derivePid("3b6a27bcceb6a42d62a3a8d02a6f0d73653215771de243a63ac048a18b59da29",
                 "product:001") === "5xcJLpHK3zUgNkT6");          // D.2.1 (16 chars)
assert(canonicalJson(['name' => 'Дрон']) === '{"name":"Дрон"}');  // D.3.cj.5
```
> ⚠ `pubkeyHex` is lowercase 64-char hex; convert base64url keys via `bin2hex(b64uDecode(...))` before
> `derivePid`. `feed_hash` = `'sha256:' . hash('sha256', canonicalJson($signedPayload))` over the **same**
> bytes that were signed.
