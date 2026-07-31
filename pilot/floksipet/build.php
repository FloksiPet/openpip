<?php
/**
 * build.php — FloksiPet producer-side PIP feed builder (PHP / shared-hosting friendly)
 * ====================================================================================
 *
 * The PHP twin of build.py — for cheap shared hosting where PHP (ext-sodium) is
 * available but Python is not. Produces a BYTE-IDENTICAL signed feed: same PIDs,
 * same signatures, same feed_hash as the Python reference (Ed25519 is deterministic;
 * canonical JSON matches exactly — note JSON_UNESCAPED_SLASHES so URLs aren't escaped).
 *
 * Dependency-light: needs only ext-sodium. Base58 is pure PHP (no gmp/bcmath).
 * Input is INPUT-AGNOSTIC — give it a Google/Facebook XML feed OR a CSV (e.g. a Google
 * Sheets export). Same product → same PID either way; only the reader differs.
 *
 * Usage (CLI):
 *   php build.php                                  # fetch live XML feed, sign all, write index.json
 *   php build.php --source=catalog.csv             # build from a CSV (Google Sheets export)
 *   php build.php --source=feed.xml --limit=5
 *   php build.php --net-weights=net.csv            # CSV "sku,grams" -> signed invariant.weight_g
 *
 * On a website call buildBundle(...) from your admin and write to /.well-known/pip/index.json.
 */

const PIP_CONSTANT   = "3.14159265358979323846264338327950288";
const PROTOCOL_ID    = "pip/1.0/db8dc559";
const GENESIS_HASH   = "sha256:0000000000000000000000000000000000000000000000000000000000000000";
const BASE58         = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz";
const G_NS           = "http://base.google.com/ns/1.0";
const FEED_URL_DEF   = "https://floksipet.com/facebook_feed.xml";
const ANCHOR_DOMAIN  = "floksipet.com";
const PUBLISH_URL    = "https://floksipet.com/.well-known/pip/index.json";
$ROLES               = ["creator", "manufacturer"];
$AVAIL = ["in stock"=>"InStock","out of stock"=>"OutOfStock","preorder"=>"PreOrder","available for order"=>"InStock"];

// ── Encoding ────────────────────────────────────────────────────────────────────
// Pure-PHP Base58 (big-endian byte division) — no gmp/bcmath required.
function base58Encode(string $bytes): string {
    $zeros = 0; $len = strlen($bytes);
    while ($zeros < $len && $bytes[$zeros] === "\x00") $zeros++;
    $input = array_values(unpack('C*', $bytes ?: "\x00"));   // bytes as ints
    $out = [];
    $start = $zeros;
    while ($start < count($input)) {
        $rem = 0;
        for ($i = $start; $i < count($input); $i++) {
            $acc = ($rem << 8) + $input[$i];
            $input[$i] = intdiv($acc, 58);
            $rem = $acc % 58;
        }
        $out[] = $rem;
        while ($start < count($input) && $input[$start] === 0) $start++;
    }
    $str = '';
    for ($i = count($out) - 1; $i >= 0; $i--) $str .= BASE58[$out[$i]];
    return str_repeat(BASE58[0], $zeros) . $str;
}
function b64u(string $bytes): string { return rtrim(strtr(base64_encode($bytes), '+/', '-_'), '='); }

// ── Canonical JSON (RFC 8785) — MUST NOT escape unicode or slashes (matches pip_core) ──
function canonicalJson($v): string {
    if (is_array($v) && array_keys($v) === range(0, count($v) - 1) && $v !== []) {   // list
        return '[' . implode(',', array_map('canonicalJson', $v)) . ']';
    }
    if (is_array($v)) {                                                              // object
        ksort($v);
        $parts = [];
        foreach ($v as $k => $val) {
            $parts[] = json_encode((string)$k, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES)
                     . ':' . canonicalJson($val);
        }
        return '{' . implode(',', $parts) . '}';
    }
    return json_encode($v, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
}

function derivePid(string $pubHex, string $nonce): string {
    return substr(base58Encode(hash('sha256', PIP_CONSTANT . $pubHex . $nonce, true)), 0, 16);
}

// ── Value parsing ────────────────────────────────────────────────────────────────
function parseWeightG(string $raw): ?int {
    if (!preg_match('/([0-9]*\.?[0-9]+)\s*(kg|g|grams?|кг|г)?/i', $raw, $m)) return null;
    $val = (float)$m[1]; $unit = mb_strtolower($m[2] ?? 'g');
    $g = (int)round(in_array($unit, ['kg','кг'], true) ? $val * 1000 : $val);
    return $g > 0 ? $g : null;
}
function parsePrice(string $raw): array {
    $raw = str_replace(',', '.', $raw);                          // UA decimal comma "370,00"
    if (!preg_match('/([0-9]*\.?[0-9]+)\s*([A-Za-z]{3})?/', $raw, $m)) return [null, null];
    $val = (float)$m[1];
    if ($val <= 0) return [null, null];
    $val = ($val == (int)$val) ? (int)$val : $val;
    return [$val, strtoupper($m[2] ?? 'UAH')];
}

// ── Normalized row → PIP buckets (the SINGLE mapping; input format is irrelevant here) ──
function mapRow(array $r, array $netWeights): ?array {
    $nonce = trim($r['id'] ?? '');
    if ($nonce === '') return null;

    $shippingG = parseWeightG($r['shipping_weight'] ?? '');      // gross/packaging -> UNSIGNED offer
    [$price, $currency] = parsePrice($r['price'] ?? '');

    $invariant = ["country_of_origin" => "UA"];
    foreach (["gtin"=>"gtin","brand"=>"brand","material"=>"material","color"=>"color","size"=>"size"] as $k=>$src) {
        $v = trim($r[$src] ?? '');
        if ($v !== '') $invariant[$k] = $v;
    }
    if (!empty($netWeights[$nonce])) $invariant["weight_g"] = (int)$netWeights[$nonce]; // NET (signed)

    $loc = ["inLanguage" => "uk", "source" => "manufacturer"];
    if (!empty(trim($r['title'] ?? '')))       $loc["name"]        = trim($r['title']);
    if (!empty(trim($r['description'] ?? '')))  $loc["description"] = trim($r['description']);
    if (!empty(trim($r['image'] ?? '')))        $loc["images"]      = [trim($r['image'])];

    $commerce = ($price !== null) ? ["suggested_price" => $price, "price_currency" => $currency] : [];

    global $AVAIL;
    $availRaw = mb_strtolower(trim($r['availability'] ?? ''));
    $avail = $AVAIL[$availRaw] ?? null;
    if ($avail === null && isset($r['qty'])) $avail = ((int)$r['qty'] > 0) ? "InStock" : "OutOfStock";
    $offers = [
        "@type" => "Offer",
        "itemCondition" => trim($r['condition'] ?? '') ?: "new",
        "availability"  => $avail ?: "InStock",
        "sku" => $nonce,
    ];
    if ($price !== null) { $offers["price"] = $price; $offers["priceCurrency"] = $currency; }
    if ($shippingG) $offers["shippingWeight"] = ["value" => $shippingG, "unitCode" => "GRM"]; // dealer-overridable
    if (!empty(trim($r['link'] ?? ''))) $offers["url"] = trim($r['link']);

    return ["nonce"=>$nonce, "invariant"=>$invariant, "localized"=>["uk"=>$loc],
            "commerce"=>$commerce, "offers"=>$offers];
}

// ── Readers: produce normalized rows from XML or CSV ─────────────────────────────
function rowsFromXml(string $xml): array {
    if (!class_exists('SimpleXMLElement')) {
        fwrite(STDERR, "❌ XML input needs ext-simplexml. Use a CSV source instead (--source=catalog.csv)\n"); exit(2);
    }
    $sx = new SimpleXMLElement($xml);
    $rows = [];
    foreach ($sx->xpath('//item') as $it) {
        $g = $it->children(G_NS);
        $rows[] = [
            'id'=>(string)$g->id, 'brand'=>(string)$g->brand, 'material'=>(string)$g->material,
            'color'=>(string)$g->color, 'size'=>(string)$g->size, 'gtin'=>(string)$g->gtin,
            'shipping_weight'=>(string)$g->shipping_weight, 'title'=>(string)$it->title,
            'description'=>(string)$it->description, 'image'=>(string)$g->image_link,
            'price'=>(string)$g->price, 'condition'=>(string)$g->condition,
            'availability'=>(string)$g->availability, 'link'=>(string)$it->link,
        ];
    }
    return $rows;
}

// CSV header aliases (lower-cased) → normalized key. Works with a Google Sheets export.
const CSV_ALIASES = [
    'id'=>['артикул','sku','id'], 'brand'=>['бренд','brand'], 'material'=>['матеріал','material'],
    'color'=>['різновид','колір','color','variant'], 'size'=>['розмір','size'],
    'title'=>['назва','name','title'], 'description'=>['опис','description'],
    'image'=>['фото','image','image_link','photo'], 'price'=>['ціна','price','вартість'],
    'qty'=>['кількість','qty','quantity'], 'gtin'=>['gtin'], 'shipping_weight'=>['shipping_weight','вага'],
    'condition'=>['condition','стан'], 'availability'=>['availability','наявність'], 'link'=>['link','url','посилання'],
];
function rowsFromCsv(string $csv): array {
    $lines = preg_split('/\r\n|\r|\n/', trim($csv));
    if (!$lines) return [];
    $header = str_getcsv(array_shift($lines));
    $colmap = [];
    foreach ($header as $idx => $h) {
        $h = mb_strtolower(trim($h));
        foreach (CSV_ALIASES as $key => $aliases) if (in_array($h, $aliases, true)) $colmap[$idx] = $key;
    }
    $rows = [];
    foreach ($lines as $line) {
        if (trim($line) === '') continue;
        $cells = str_getcsv($line);
        $row = [];
        foreach ($cells as $idx => $val) if (isset($colmap[$idx])) $row[$colmap[$idx]] = $val;
        $rows[] = $row;
    }
    return $rows;
}

// ── Sign one product as its own GENESIS feed ─────────────────────────────────────
function signProduct(array $prod, string $secret, string $pubB64u, string $pubHex, string $now, array $roles): array {
    $pid = derivePid($pubHex, $prod["nonce"]);
    $sp = ["invariant" => $prod["invariant"], "localized" => $prod["localized"]];
    if (!empty($prod["commerce"])) $sp["commerce"] = $prod["commerce"];   // signed MSRP §6.4
    $sp += [
        "pip:pid" => $pid, "pip:prev_hash" => GENESIS_HASH, "pip:product_nonce" => $prod["nonce"],
        "pip:protocol_id" => PROTOCOL_ID, "pip:pubkey" => "base64url:" . $pubB64u,
        "pip:seq" => 1, "pip:status" => "active", "pip:vid" => 1,
    ];
    $canonical = canonicalJson($sp);
    $sig = sodium_crypto_sign_detached($canonical, $secret);

    $rec = $sp;
    $rec["pip:roles"]     = $roles;
    $rec["pip:signature"] = "base64url:" . b64u($sig);
    $rec["pip:signed_at"] = $now;
    $rec["pip:feed_url"]  = PUBLISH_URL;
    $rec["pip:feed_hash"] = "sha256:" . hash('sha256', $canonical);   // same bytes that were signed
    if (!empty($prod["offers"])) $rec["offers"] = $prod["offers"];     // dealer offer — UNSIGNED §6.3/§10
    return $rec;
}

// ── Bundle builder (reusable from a website) ─────────────────────────────────────
function buildBundle(array $rows, string $seedHex, array $netWeights, array $roles, int $limit = 0): array {
    $kp = sodium_crypto_sign_seed_keypair(hex2bin($seedHex));
    $secret = sodium_crypto_sign_secretkey($kp);
    $pub    = sodium_crypto_sign_publickey($kp);
    $pubB64u = b64u($pub); $pubHex = bin2hex($pub);

    $now = gmdate('Y-m-d\TH:i:s\Z');
    $records = [];
    foreach ($rows as $i => $row) {
        if ($limit && count($records) >= $limit) break;
        $prod = mapRow($row, $netWeights);
        if ($prod === null) continue;
        $records[] = signProduct($prod, $secret, $pubB64u, $pubHex, $now, $roles);
    }
    return [
        "pip:feed_version" => "2.2", "pip:feed_type" => "bundle",
        "pip:owner_pubkey" => "base64url:" . $pubB64u, "pip:protocol_id" => PROTOCOL_ID,
        "pip:roles" => $roles, "pip:anchor_domain" => ANCHOR_DOMAIN,
        "pip:generated_at" => $now, "pip:feeds" => $records,
    ];
}

// ── CLI ──────────────────────────────────────────────────────────────────────────
function loadSource(string $source): string {
    if (is_file($source)) return file_get_contents($source);
    fwrite(STDERR, "🌐 Fetching $source ...\n");
    $ctx = stream_context_create(["http" => ["header" => "User-Agent: PIP-FloksiPet-build/2.2", "timeout" => 30]]);
    $data = @file_get_contents($source, false, $ctx);
    if ($data === false) { fwrite(STDERR, "❌ Could not fetch (allow_url_fopen?). Pass --source=FILE\n"); exit(2); }
    return $data;
}
function loadNetWeights(?string $path): array {
    if (!$path || !is_file($path)) return [];
    $out = [];
    foreach (file($path, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES) as $line) {
        if ($line[0] === '#') continue;
        [$sku, $grams] = array_pad(explode(',', $line, 2), 2, '');
        $g = (int)round((float)$grams);
        if ($g > 0) $out[trim($sku)] = $g;
    }
    return $out;
}

// ── Webhook (Push notification, spec §13 "Рівень 3" — format NOT defined by the spec,
// this is this pilot's own convention, documented in GUIDE.md "Webhook payload"). Sends
// only a CHANGE SIGNAL — the list of PIDs whose feed_hash changed since the previous
// build, each with its new feed_hash. It is NEVER a source of truth: a receiver MUST
// still re-fetch the product from PUBLISH_URL and run verifyFeed()/verify.php on it
// before trusting anything. This is a nudge to check sooner than the next poll, nothing
// more — the §11 TTL=1h background poll (spec, Section 11) MUST remain as the fallback.
function diffChangedPids(array $newBundle, ?array $prevBundle): array {
    $prevHashes = [];
    foreach (($prevBundle['pip:feeds'] ?? []) as $rec) {
        if (isset($rec['pip:pid'], $rec['pip:feed_hash'])) $prevHashes[$rec['pip:pid']] = $rec['pip:feed_hash'];
    }
    $changed = [];
    foreach ($newBundle['pip:feeds'] as $rec) {
        $pid = $rec['pip:pid'];
        $hash = $rec['pip:feed_hash'];
        if (!isset($prevHashes[$pid]) || $prevHashes[$pid] !== $hash) {
            $changed[] = ['pid' => $pid, 'feed_hash' => $hash, 'seq' => $rec['pip:seq']];
        }
    }
    return $changed;
}

function sendWebhook(string $url, array $changedPids, string $secret, string $pubB64u): bool {
    if (!$changedPids) { echo "ℹ️  No PID changed since last build — webhook not sent.\n"; return true; }

    $payload = [
        'pip:webhook_version' => '1',
        'pip:anchor_domain'   => ANCHOR_DOMAIN,
        'pip:feed_url'        => PUBLISH_URL,
        'pip:owner_pubkey'    => 'base64url:' . $pubB64u,
        'pip:generated_at'    => gmdate('Y-m-d\TH:i:s\Z'),
        'changed'             => $changedPids,   // [{pid, feed_hash, seq}, ...]
    ];
    $canonical = canonicalJson($payload);
    $sig = sodium_crypto_sign_detached($canonical, $secret);
    $payload['pip:signature'] = 'base64url:' . b64u($sig);

    $ch = curl_init($url);
    curl_setopt_array($ch, [
        CURLOPT_POST           => true,
        CURLOPT_POSTFIELDS     => json_encode($payload, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES),
        CURLOPT_HTTPHEADER     => ['Content-Type: application/json'],
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT        => 15,
    ]);
    $body = curl_exec($ch);
    $code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    curl_close($ch);

    $n = count($changedPids);
    if ($code >= 200 && $code < 300) {
        echo "✅ Webhook sent: {$n} changed PID(s) -> {$url} (HTTP {$code})\n";
        return true;
    }
    fwrite(STDERR, "⚠️  Webhook POST failed: HTTP {$code} " . substr((string)$body, 0, 200) . "\n");
    fwrite(STDERR, "    (non-fatal — the dealer's TTL=1h poll will still pick this up)\n");
    return false;
}

if (PHP_SAPI === 'cli' && isset($argv[0]) && realpath($argv[0]) === __FILE__) {
    $opt = getopt('', ['source::','key::','out::','limit::','net-weights::','webhook-url::']);
    $here = __DIR__;
    $source = $opt['source'] ?? FEED_URL_DEF;
    $keyPath = $opt['key'] ?? "$here/keys/private.key";
    $out = $opt['out'] ?? "$here/.well-known/pip/index.json";
    $limit = (int)($opt['limit'] ?? 0);
    $webhookUrl = $opt['webhook-url'] ?? null;

    if (!is_file($keyPath)) { fwrite(STDERR, "❌ Private key not found: $keyPath\n"); exit(2); }
    $seedHex = trim(file_get_contents($keyPath));
    if (!preg_match('/^[0-9a-fA-F]{64}$/', $seedHex)) {
        fwrite(STDERR, "❌ Expected 64-hex key in $keyPath (pointed at the placeholder?)\n"); exit(2);
    }

    $raw = loadSource($source);
    $isCsv = (bool)preg_match('/\.csv$/i', $source) || (strpos(ltrim($raw), '<') !== 0 && strpos($raw, ',') !== false);
    $rows = $isCsv ? rowsFromCsv($raw) : rowsFromXml($raw);

    // Read the PREVIOUS bundle before overwriting it — needed to compute the webhook delta.
    $prevBundle = ($webhookUrl && is_file($out)) ? json_decode((string)file_get_contents($out), true) : null;

    $bundle = buildBundle($rows, $seedHex, loadNetWeights($opt['net-weights'] ?? null), $ROLES, $limit);
    @mkdir(dirname($out), 0775, true);
    file_put_contents($out, json_encode($bundle,
        JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_PRETTY_PRINT) . "\n");
    $n = count($bundle['pip:feeds']);
    echo "✅ Wrote $n signed products to $out  (source: " . ($isCsv ? "CSV" : "XML") . ")\n";
    if ($n) echo "   e.g. {$bundle['pip:feeds'][0]['pip:pid']} ← nonce {$bundle['pip:feeds'][0]['pip:product_nonce']}\n";
    echo "   Verify:  php verify.php\n";

    if ($webhookUrl) {
        $kp = sodium_crypto_sign_seed_keypair(hex2bin($seedHex));
        $changed = diffChangedPids($bundle, $prevBundle);
        sendWebhook($webhookUrl, $changed, sodium_crypto_sign_secretkey($kp), b64u(sodium_crypto_sign_publickey($kp)));
    }
}
