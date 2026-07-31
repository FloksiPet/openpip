<?php
/**
 * verify.php — verify a PIP bundle in PHP (the dealer's check / the test)
 * ======================================================================
 *
 * PHP twin of verify.py. Needs only the PUBLIC key embedded in the feed.
 * For each product checks: PID · Ed25519 signature · feed_hash · genesis.
 *
 * Requires: ext-sodium, ext-gmp. Works on PHP 7.4+.
 *
 * Usage:  php verify.php  [--feed=PATH]
 * Exit:   0 = all valid, 1 = at least one failure.
 */

require __DIR__ . '/build.php';   // reuse constants + canonicalJson + derivePid + base58

const UNSIGNED = ["pip:signature","pip:signed_at","pip:feed_hash","pip:feed_url",
                  "pip:transfer_from","pip:roles","offers"];

function b64uDecode(string $s): string {
    $s = str_replace('base64url:', '', $s);
    return base64_decode(strtr($s, '-_', '+/') . str_repeat('=', (4 - strlen($s) % 4) % 4));
}

function signingPayload(array $rec): array {
    foreach (UNSIGNED as $k) unset($rec[$k]);
    return $rec;
}

function verifyRecord(array $rec): array {
    $errors = [];
    $pubB64 = $rec['pip:pubkey'] ?? '';
    $pub    = b64uDecode($pubB64);
    $nonce  = $rec['pip:product_nonce'] ?? '';

    // 1. PID
    if (derivePid(bin2hex($pub), $nonce) !== ($rec['pip:pid'] ?? '')) $errors[] = "PID mismatch";

    // 2. Signature
    $canonical = canonicalJson(signingPayload($rec));
    $sig = b64uDecode($rec['pip:signature'] ?? '');
    if (strlen($pub) !== 32 || strlen($sig) !== 64 ||
        !sodium_crypto_sign_verify_detached($sig, $canonical, $pub)) $errors[] = "signature invalid";

    // 3. feed_hash
    if (("sha256:" . hash('sha256', $canonical)) !== ($rec['pip:feed_hash'] ?? '')) $errors[] = "feed_hash mismatch";

    // 4. genesis
    if (($rec['pip:seq'] ?? null) !== 1) $errors[] = "expected genesis pip:seq=1";
    if (($rec['pip:prev_hash'] ?? '') !== GENESIS_HASH) $errors[] = "pip:prev_hash not GENESIS";
    if (($rec['pip:protocol_id'] ?? '') !== PROTOCOL_ID) $errors[] = "wrong pip:protocol_id";

    return $errors;
}

$opt  = getopt('', ['feed::']);
$feed = $opt['feed'] ?? (__DIR__ . '/.well-known/pip/index.json');
if (!is_file($feed)) { fwrite(STDERR, "❌ Feed not found: $feed (run build.php first)\n"); exit(2); }

$bundle = json_decode(file_get_contents($feed), true);
if (($bundle['pip:protocol_id'] ?? '') !== PROTOCOL_ID) { fwrite(STDERR, "❌ Bundle protocol_id wrong\n"); exit(1); }

$feeds = $bundle['pip:feeds'] ?? $bundle['products'] ?? [];
echo "🔍 Verifying " . count($feeds) . " products\n\n";
$fail = 0;
foreach ($feeds as $i => $rec) {
    $errs = verifyRecord($rec);
    $pid = $rec['pip:pid'] ?? '?';
    if ($errs) { $fail++; echo "  ❌ [$i] $pid  ← " . ($rec['pip:product_nonce'] ?? '') . "\n";
                 foreach ($errs as $e) echo "        • $e\n"; }
    else       { echo "  ✅ [$i] $pid  PID·sig·feed_hash·genesis OK  (" . ($rec['pip:product_nonce'] ?? '') . ")\n"; }
}
echo "\n" . str_repeat('─', 60) . "\n";
if ($fail) { echo "  ❌ $fail/" . count($feeds) . " products FAILED verification\n"; exit(1); }
echo "  ✅ ALL " . count($feeds) . " products verified — feed is authentic & untampered\n";
exit(0);
