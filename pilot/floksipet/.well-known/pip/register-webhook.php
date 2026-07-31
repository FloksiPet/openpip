<?php
/**
 * docs/git_PIP/pilot/floksipet/.well-known/pip/register-webhook.php
 *
 * PIP producer-side webhook-subscriber registry (spec §13.1 — push нотифікація не має
 * централізованого протоколу реєстрації; це пілотна конвенція, дзеркальна на боці дилера
 * в api/pip-dealer-import.php::action=import). Дилер (PForm чи будь-хто інший, хто щойно
 * успішно підписався на цей фід) кличе цей endpoint ОДИН раз, повідомляючи "ось мій
 * api/pip-webhook.php URL — сюди слати нотифікацію про зміну фіда".
 *
 * Універсальне рішення: не прив'язано до конкретного дилера чи конкретного продукту.
 * Будь-хто, хто реально верифікував цей фід (доводить це, надіславши валідний PID з
 * поточного index.json), може зареєструватись — permissionless, як увесь протокол PIP,
 * але з мінімальним доказом "ти справді читав цей фід", а не сліпою довірою першому URL.
 *
 * POST { webhook_url: 'https://дилер.tld/api/pip-webhook.php', proof_pid: 'один PID з фіда' }
 * → 200 {ok:true} якщо proof_pid дійсно є у поточному index.json і URL коректний http(s)
 * → 400 інакше
 *
 * Зберігає у pip/webhook_subscribers.json (простий JSON-масив рядків-URL, без дублів) —
 * те саме джерело, яке читає pip/notify-webhook.php при кожній перевірці зміни фіда.
 *
 * РОЗМІЩЕННЯ НА ХОСТИНГУ: цей файл лежить ПОРЯД з index.json (обидва в .well-known/pip/,
 * document root) — дилер шле сюди POST з інтернету, той самий каталог, звідки бере фід.
 *   .well-known/pip/index.json              ← публічний фід (без змін)
 *   .well-known/pip/register-webhook.php    ← цей файл, поряд з фідом
 *   pip/keys/private.key                    ← поза document root, НІКОЛИ не видно з інтернету
 *   pip/notify-webhook.php                  ← поза document root, викликається з SSH/cron
 *   pip/webhook_subscribers.json            ← поза document root
 * У ЦЬОМУ пілотному репозиторії немає окремої public/ (docs/git_PIP/pilot/floksipet/ —
 * сам корінь), тому pip/ на рівень вище .well-known/. На РЕАЛЬНОМУ floksipet.com є
 * document root public/ — там .well-known/ лежить у public/, а pip/ окремо поза public/
 * на тому ж рівні, що й сам public/; підправ $pipDir нижче під реальний абсолютний шлях
 * при заливанні (dirname(dirname(__DIR__)) тоді вже не веде до pip/, бо між .well-known/
 * і коренем сайту з'являється додатковий рівень public/).
 */

declare(strict_types=1);

header('Content-Type: application/json; charset=utf-8');

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    http_response_code(405);
    echo json_encode(['ok' => false, 'error' => 'POST only']);
    exit;
}

// ── pip/ лежить поза document root, на два рівні вище .well-known/pip/ (тут: корінь
// пілотного репозиторію). На floksipet.com заміни на реальний абсолютний шлях, напр.
// '/var/www/ch6e3c11b4/www/floksipet.com/pip/webhook_subscribers.json'. ──
$pipDir          = '/var/www/ch6e3c11b4/www/floksipet.com/pip';
$feedPath        = __DIR__ . '/index.json';
$subscribersFile = $pipDir . '/webhook_subscribers.json';

$raw     = file_get_contents('php://input');
$payload = json_decode($raw, true);

if (!is_array($payload)) {
    http_response_code(400);
    echo json_encode(['ok' => false, 'error' => 'Malformed JSON']);
    exit;
}

$webhookUrl = trim((string)($payload['webhook_url'] ?? ''));
$proofPid   = trim((string)($payload['proof_pid']   ?? ''));

if ($webhookUrl === '' || !preg_match('#^https?://#i', $webhookUrl)) {
    http_response_code(400);
    echo json_encode(['ok' => false, 'error' => 'webhook_url MUST be a valid http(s):// URL']);
    exit;
}
if ($proofPid === '') {
    http_response_code(400);
    echo json_encode(['ok' => false, 'error' => 'proof_pid required (a PID from the CURRENT feed you just verified)']);
    exit;
}

// ── Доказ "ти справді читав цей фід" — proof_pid має існувати серед ЗАРАЗ опублікованих PID.
// Не криптографічний доказ права власності, лише бар'єр проти сліпого спаму реєстрацій. ──
if (!is_file($feedPath)) {
    http_response_code(500);
    echo json_encode(['ok' => false, 'error' => 'Feed not published yet']);
    exit;
}
$index = json_decode((string)file_get_contents($feedPath), true);
$knownPids = [];
foreach (($index['pip:feeds'] ?? []) as $rec) {
    if (isset($rec['pip:pid'])) $knownPids[$rec['pip:pid']] = true;
}
if (!isset($knownPids[$proofPid])) {
    http_response_code(400);
    echo json_encode(['ok' => false, 'error' => 'proof_pid not found in current feed']);
    exit;
}

// ── Зберегти (ідемпотентно — той самий URL не дублюється). ──
$subscribers = is_file($subscribersFile) ? (json_decode((string)file_get_contents($subscribersFile), true) ?: []) : [];
if (!in_array($webhookUrl, $subscribers, true)) {
    $subscribers[] = $webhookUrl;
    $written = file_put_contents($subscribersFile, json_encode(array_values($subscribers), JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES));
    if ($written === false) {
        http_response_code(500);
        echo json_encode(['ok' => false, 'error' => 'Failed to write subscribers file']);
        exit;
    }
}

echo json_encode(['ok' => true, 'registered' => $webhookUrl, 'total_subscribers' => count($subscribers)]);
