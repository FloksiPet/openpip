<?php
/**
 * docs/git_PIP/pilot/floksipet/pip/notify-webhook.php
 *
 * PIP producer-side "push a nudge on change" (spec §13.1, Q2 у
 * docs/agentic-readiness/06-open-questions.md — push як опційний прискорювач поверх
 * обов'язкового TTL-poll). Спостерігає за ../.well-known/pip/index.json (публічний фід,
 * лежить у document root на floksipet.com) і, якщо pip:feed_hash якогось товару змінився
 * з останнього прогону, шле підписаний Ed25519-webhook кожному зареєстрованому дилеру.
 *
 * Універсальне рішення — НЕ хардкодить конкретних дилерів: список підписників наповнюється
 * автоматично через .well-known/pip/register-webhook.php, коли дилер (PForm чи будь-хто
 * інший) вперше успішно підписується на цей фід. Один виробник може мати довільну кількість
 * дилерів; один дилер може бути одночасно підписаний на фіди довільної кількості різних
 * виробників — це вже підтримано на боці дилера (кожен shop_products.pip_feed_url незалежний
 * рядок, pip_subscriptions по рядку).
 *
 * РОЗМІЩЕННЯ НА ХОСТИНГУ:
 *   pip/keys/private.key                     ← поза document root, НІКОЛИ не видно з інтернету
 *   pip/notify-webhook.php                   ← цей файл, поза document root, SSH/cron тільки
 *   pip/webhook_subscribers.json             ← список підписників, поза document root
 *   pip/.notify-webhook-state.json           ← прапорець "що вже надіслано", поза document root
 *   public/.well-known/pip/index.json        ← публічний фід (без змін)
 *   public/.well-known/pip/register-webhook.php ← ЄДИНИЙ файл всього набору в document root —
 *                                                 дилер шле сюди POST, лежить поряд з index.json
 *
 * ВАЖЛИВО (з docs/git_PIP/pilot/floksipet/PIP_SIGNING_CHECKLIST.md): на цьому хостингу
 * ext-sodium є ТІЛЬКИ в /opt/alt/php82/usr/bin/php (8.2), НЕ в дефолтному `php` (7.4).
 * Запускати ЛИШЕ через:
 *   /opt/alt/php82/usr/bin/php pip/notify-webhook.php
 *
 * Що НЕ робить цей скрипт: не генерує index.json, не підписує товари — лише спостерігає
 * за вже готовим підписаним файлом і сигналізує підписникам, коли він змінюється.
 *
 * Запуск: вручну одразу після заливання нового index.json, або в crontab з невеликим
 * інтервалом (напр. кожні 5 хв) — ідемпотентно: якщо файл не змінився, нічого не шле.
 */

declare(strict_types=1);

$here             = __DIR__;                              // pip/
$producerRoot     = dirname($here);                        // корінь виробника (де public/, pip/)
$feedPath         = $producerRoot . '/public/.well-known/pip/index.json';
$stateFile        = $here . '/.notify-webhook-state.json';
$subscribersFile  = $here . '/webhook_subscribers.json';
$keyFile          = $here . '/keys/private.key';

function fail(string $msg): void { fwrite(STDERR, "❌ $msg\n"); exit(1); }

if (!extension_loaded('sodium')) {
    fail('ext-sodium відсутній у цьому SAPI. Запусти через /opt/alt/php82/usr/bin/php (див. ../PIP_SIGNING_CHECKLIST.md).');
}
if (!is_file($feedPath)) {
    fail("Немає $feedPath — спершу згенеруй і заливи index.json.");
}

$index = json_decode((string)file_get_contents($feedPath), true);
if (!is_array($index) || !isset($index['pip:feeds'])) {
    fail("$feedPath не парситься як PIP-бандл (pip:feeds відсутнє).");
}

// ── Крок 1: чи змінився фід з останнього прогону? Прапорець — feed_hash кожного товару
// (весь бандл підписаний одним ключем; будь-яка зміна в CSV змінює feed_hash кожного
// зачепленого товару, а генерований timestamp — узгоджено з build.py). ──
$feeds = $index['pip:feeds'];
if (!$feeds) { fail('index.json не містить жодного товару (pip:feeds порожній).'); }

$currentHashes = [];
foreach ($feeds as $rec) {
    if (isset($rec['pip:pid'], $rec['pip:feed_hash'])) {
        $currentHashes[$rec['pip:pid']] = $rec['pip:feed_hash'];
    }
}

$prevState = is_file($stateFile) ? (json_decode((string)file_get_contents($stateFile), true) ?: []) : [];
$prevHashes = $prevState['hashes'] ?? [];

$changed = [];
foreach ($currentHashes as $pid => $hash) {
    if (($prevHashes[$pid] ?? null) !== $hash) {
        $changed[] = ['pid' => $pid, 'feed_hash' => $hash];
    }
}

if (!$changed) {
    echo "ℹ️  Фід не змінився з останньої перевірки (" . count($currentHashes) . " товарів, той самий hash) — нічого слати.\n";
    exit(0);
}

echo "📣 " . count($changed) . " змінений(і) товар(и) з " . count($currentHashes) . " — надсилаю webhook підписникам.\n";

// ── Крок 2: хто підписаний? Простий текстовий реєстр, наповнюється public/register-webhook.php. ──
$subscribers = is_file($subscribersFile) ? (json_decode((string)file_get_contents($subscribersFile), true) ?: []) : [];
if (!$subscribers) {
    echo "ℹ️  Немає жодного зареєстрованого дилера (webhook_subscribers.json порожній) — оновлюю стан і виходжу.\n";
    file_put_contents($stateFile, json_encode(['hashes' => $currentHashes, 'notified_at' => gmdate('Y-m-d\TH:i:s\Z')], JSON_PRETTY_PRINT));
    exit(0);
}

// ── Крок 3: підписати payload Ed25519 (той самий канонічний формат, що build.py/core/Pip.php). ──
if (!is_file($keyFile)) { fail("Немає $keyFile — приватний ключ виробника відсутній."); }
$privHex = trim((string)file_get_contents($keyFile));
if (!preg_match('/^[0-9a-fA-F]{64}$/', $privHex)) { fail('Приватний ключ у keys/private.key має бути 64-символьним hex.'); }

$seed = hex2bin($privHex);
$kp   = sodium_crypto_sign_seed_keypair($seed);
$priv = sodium_crypto_sign_secretkey($kp);
$pub  = sodium_crypto_sign_publickey($kp);
$pubB64u = 'base64url:' . rtrim(strtr(base64_encode($pub), '+/', '-_'), '=');

$anchorDomain = $index['pip:anchor_domain'] ?? 'floksipet.com';
$now = gmdate('Y-m-d\TH:i:s\Z');

function canonicalJson($v) {
    if (is_array($v) && array_is_list($v)) {
        return '[' . implode(',', array_map('canonicalJson', $v)) . ']';
    }
    if (is_array($v)) {
        ksort($v);
        $parts = [];
        foreach ($v as $k => $val) {
            $parts[] = json_encode((string)$k, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES) . ':' . canonicalJson($val);
        }
        return '{' . implode(',', $parts) . '}';
    }
    return json_encode($v, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
}

$payload = [
    'pip:owner_pubkey'  => $pubB64u,
    'pip:anchor_domain' => $anchorDomain,
    'pip:sent_at'       => $now,
    'changed'           => $changed,
];
$canonical = canonicalJson($payload);
$sig = sodium_crypto_sign_detached($canonical, $priv);
$payload['pip:signature'] = 'base64url:' . rtrim(strtr(base64_encode($sig), '+/', '-_'), '=');
$body = json_encode($payload, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);

// ── Крок 4: розіслати кожному підписнику. Best-effort — одна невдала адреса не блокує інші. ──
$okCount = 0;
foreach ($subscribers as $url) {
    $url = trim((string)$url);
    if ($url === '') continue;
    $ch = curl_init($url);
    curl_setopt_array($ch, [
        CURLOPT_POST           => true,
        CURLOPT_POSTFIELDS     => $body,
        CURLOPT_HTTPHEADER     => ['Content-Type: application/json'],
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT        => 15,
    ]);
    $resp = curl_exec($ch);
    $code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    $err  = curl_error($ch);
    curl_close($ch);
    if ($code === 200) {
        echo "  ✅ $url → HTTP 200: " . substr((string)$resp, 0, 150) . "\n";
        $okCount++;
    } else {
        echo "  ⚠️  $url → HTTP $code" . ($err ? " ($err)" : '') . "\n";
    }
}

echo "Готово: $okCount/" . count($subscribers) . " підписників сповіщено.\n";

// ── Крок 5: зберегти новий стан, ЩОБ наступний прогін бачив тільки НОВІ зміни. ──
file_put_contents($stateFile, json_encode(['hashes' => $currentHashes, 'notified_at' => $now], JSON_PRETTY_PRINT));
