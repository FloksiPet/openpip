<?php
/**
 * docs/git_PIP/pilot/floksipet/examples/pip_signing_probe.php
 *
 * Самодіагностика середовища для PIP-виробника (floksipet.com): чи може ЦЕЙ хостинг
 * сам підписувати фід (Ed25519, spec §23.3) і слати підписаний push-webhook (spec §13.1,
 * Q2 у docs/agentic-readiness/06-open-questions.md), а НЕ через локальний build.py.
 * Вердикт: SODIUM-READY | COMPAT-FALLBACK | NO-SIGNING.
 *
 * Той самий підхід, що docs/DPS/examples/cityhost_probe.php (DPS-FISCAL) — лише READ-ONLY
 * перевірки, нічого не змінює, нічого не встановлює.
 *
 * Запуск (по SSH, той самий сервер що й pform.org):
 *   php docs/git_PIP/pilot/floksipet/examples/pip_signing_probe.php
 * Прожени і в CLI, і у web SAPI окремо — на shared-хостингу вони можуть мати різні php.ini
 * (як на цьому сервері: CLI=7.4, web через php82-FPM — див. docs/CODEMAP.md розділ 2).
 */

function yn($b) { return $b ? 'ТАК' : 'ні'; }

$php  = PHP_VERSION;
$sapi = PHP_SAPI;

// 1. Розширення sodium — потрібне для sodium_crypto_sign_* (core/Pip.php, api/pip-webhook.php).
//    PIP spec (DEVELOPER_GUIDE.md) вимагає ТІЛЬКИ libsodium/PyNaCl/TweetNaCl — не власну крипту.
$sodiumExt = extension_loaded('sodium');

// 2. Composer доступний? paragonie/sodium_compat — чистий PHP-фолбек без розширення,
//    той самий API (sodium_crypto_sign_*), просто повільніший. Працює всюди де є PHP 7.2+.
$composerBin = trim((string)@shell_exec('command -v composer 2>/dev/null'));
$hasComposer = $composerBin !== '';

// 3. exec/shell_exec — чи можна взагалі щось виконати (для встановлення composer-пакета
//    без панелі керування, якщо знадобиться `composer require` через SSH).
function disabled(string $fn): bool {
    $list = array_map('trim', explode(',', (string)ini_get('disable_functions')));
    return in_array($fn, $list, true) || !function_exists($fn);
}
$exec = !disabled('exec');

// 4. Чи можна реально підписати/перевірити ЩОСЬ прямо зараз — або через ext-sodium,
//    або через sodium_compat, ЯКЩО він вже десь є у vendor/ (composer.json підключено).
$canSignNow = false;
$signMethod = 'немає';
if ($sodiumExt) {
    $canSignNow = true;
    $signMethod = 'ext-sodium (нативне розширення)';
} else {
    // sodium_compat реєструє ті самі функції sodium_crypto_sign_* глобально після autoload —
    // якщо десь у проєкті вже є vendor/autoload.php з sodium_compat, спробуємо підключити.
    $autoloadCandidates = [
        __DIR__ . '/../../../../vendor/autoload.php',       // корінь репо (якщо composer.json там)
        __DIR__ . '/../vendor/autoload.php',                 // локально в pilot/floksipet
    ];
    foreach ($autoloadCandidates as $autoload) {
        if (is_file($autoload)) {
            require_once $autoload;
            break;
        }
    }
    if (function_exists('sodium_crypto_sign_keypair')) {
        $canSignNow = true;
        $signMethod = 'sodium_compat (чистий PHP, вже підключено через composer autoload)';
    }
}

// 5. Реальний smoke-test підпису (якщо метод є) — підписати тестовий рядок і перевірити,
//    що verify повертає true. Це найсильніший доказ, сильніший за просто "функція існує".
$smokeTestOk = false;
$smokeTestErr = '';
if ($canSignNow) {
    try {
        $kp   = sodium_crypto_sign_keypair();
        $priv = sodium_crypto_sign_secretkey($kp);
        $pub  = sodium_crypto_sign_publickey($kp);
        $msg  = 'pip-signing-probe-' . bin2hex(random_bytes(8));
        $sig  = sodium_crypto_sign_detached($msg, $priv);
        $smokeTestOk = sodium_crypto_sign_verify_detached($sig, $msg, $pub);
    } catch (Throwable $e) {
        $smokeTestErr = $e->getMessage();
    }
}

// Вердикт
if ($sodiumExt && $smokeTestOk) {
    $verdict = 'SODIUM-READY';
    $next    = 'Нативний sodium працює — можна писати production-скрипт підпису фіда прямо на floksipet.com.';
} elseif ($canSignNow && $smokeTestOk) {
    $verdict = 'COMPAT-FALLBACK';
    $next    = 'ext-sodium відсутній, але sodium_compat вже підключений і працює (повільніше, та коректно). Можна йти цим шляхом без встановлення розширень.';
} elseif ($hasComposer || $exec) {
    $verdict = 'COMPAT-NEEDS-INSTALL';
    $next    = 'Composer/exec доступні — можна встановити paragonie/sodium_compat через SSH (composer require paragonie/sodium_compat), після чого повторити цей probe.';
} else {
    $verdict = 'NO-SIGNING';
    $next    = 'Ні ext-sodium, ні composer/exec для встановлення фолбеку. Підпис фіда доведеться робити НЕ на floksipet.com (напр. локально, як зараз через build.py, або на окремому сервері з sodium) і заливати вже готовий index.json.';
}

echo "PIP-виробник · Probe криптографічного середовища (Ed25519)\n";
echo str_repeat('─', 65) . "\n";
echo "PHP версія:              $php  (SAPI: $sapi)\n";
echo "ext-sodium:               " . yn($sodiumExt) . "\n";
echo "composer доступний:       " . yn($hasComposer) . ($hasComposer ? " ($composerBin)" : "") . "\n";
echo "exec/shell_exec:          " . yn($exec) . "\n";
echo "Метод підпису:            $signMethod\n";
echo "Smoke-test (sign+verify): " . yn($smokeTestOk) . ($smokeTestErr ? "  помилка: $smokeTestErr" : "") . "\n";
echo str_repeat('─', 65) . "\n";
echo "Verdict:      $verdict\n";
echo "Next:         $next\n";
echo "\nЗанеси цей вивід у docs/git_PIP/pilot/floksipet/PIP_SIGNING_CHECKLIST.md (журнал).\n";
