# Чекліст можливостей хостингу floksipet.com для автономного PIP-підпису (Ed25519)

> Мета: **до написання production-скрипта підпису фіда** точно знати, чи зможе floksipet.com
> сам генерувати/підписувати `index.json` і слати push-webhook (spec §13.1, Q2 у
> `docs/agentic-readiness/06-open-questions.md`) — без залежності від локального `build.py`
> (те лишається тестовим/пілотним інструментом, не production). Той самий підхід, що
> `docs/DPS/04-CITYHOST-FEASIBILITY-CHECKLIST.md` для ДСТУ-4145, тільки для Ed25519/libsodium.
> Запусти `examples/pip_signing_probe.php` на хостингу і звір з таблицею.

---

## Як запустити probe

```bash
# по SSH на floksipet.com (той самий сервер, що й pform.org — ch6e3c11b4):
php docs/git_PIP/pilot/floksipet/examples/pip_signing_probe.php
```

> На цьому сервері CLI та web PHP — різні версії (CLI=7.4, web через php82-FPM, порт 9005 —
> див. `docs/CODEMAP.md`). Якщо production-скрипт має запускатись через web (не CLI/крон),
> прожени probe і через web SAPI теж (тимчасово поклади в `public/`, відкрий у браузері, видали).

---

## Що перевіряємо і що це означає

| # | Перевірка | Як | SODIUM-READY | COMPAT-FALLBACK | NO-SIGNING |
|---|---|---|---|---|---|
| 1 | Розширення `sodium` | `extension_loaded('sodium')` | так | — | — |
| 2 | `composer` доступний | `command -v composer` | байдуже | так (для встановлення фолбеку) | — |
| 3 | `exec`/`shell_exec` | `function_exists` | байдуже | альтернатива composer | — |
| 4 | Smoke-test sign+verify | реальний `sodium_crypto_sign_*` цикл | так | так (через sodium_compat) | ні |

## Інтерпретація вердикту

- **SODIUM-READY** — нативний `ext-sodium` є і smoke-test пройшов. Можна писати production-скрипт
  підпису прямо на floksipet.com, той самий підхід що `core/Pip.php`/`build.py`, без обхідних шляхів.
- **COMPAT-FALLBACK** — `ext-sodium` відсутній, але `paragonie/sodium_compat` вже підключений
  (через composer autoload) і smoke-test пройшов. Той самий API `sodium_crypto_sign_*`,
  просто чистий PHP замість C-розширення — повільніше, коректно за криптографією (офіційний
  форк від Paragonie, той самий, що рекомендує DEVELOPER_GUIDE.md: "тільки libsodium/PyNaCl/
  TweetNaCl, ніякої власної крипти").
- **COMPAT-NEEDS-INSTALL** — `sodium` відсутній, `sodium_compat` ще не підключений, але
  `composer`/`exec` доступні → достатньо виконати `composer require paragonie/sodium_compat`
  через SSH і повторити probe.
- **NO-SIGNING** — ні розширення, ні можливості встановити фолбек. Підпис фіда доведеться
  робити НЕ на floksipet.com (локально як зараз, чи на окремому сервері з sodium), і заливати
  вже готовий підписаний `index.json` на хостинг лише як статичний файл (поточна пілотна схема).

---

## Питання до підтримки хостингу (якщо NO-SIGNING)

1. Чи можна встановити PHP-розширення `sodium` для мого тарифу (звичайне рекомендоване
   розширення PHP 7.2+, не щось екзотичне)?
2. Чи дозволено `composer require` через SSH (для `paragonie/sodium_compat` як фолбеку)?
3. Версії PHP у CLI та web (за потреби — чи можна вирівняти).

---

## Журнал результатів (заповнити після прогону)

```
Дата: 2026-07-12
CLI PHP (php, дефолтний):        7.4.33   ext-sodium: ні   composer: ні (не знайдено в PATH)
Web PHP (/opt/alt/php82/usr/bin/php, 8.2.31): ext-sodium: ТАК
Smoke-test (sign+verify) на php82:  ТАК

ВЕРДИКТ:  SODIUM-READY (через /opt/alt/php82/usr/bin/php, НЕ через дефолтний `php`)

Важливо: той самий шлях php82 вже використовується в crontab pform.org для
production-кронів (cron/storage-check.php, cron/sync-statuses.php тощо) — той самий
бінарник підходить і для майбутнього PIP-скрипта підпису фіда/webhook на floksipet.com.
Явно вказувати повний шлях /opt/alt/php82/usr/bin/php, НЕ покладатись на `php`/`php82`
у PATH (php82 як команда відсутня в PATH взагалі).

Наступний крок: писати production-скрипт підпису фіда на floksipet.com, викликаючи його
через /opt/alt/php82/usr/bin/php (CLI cron або крон-виклик), той самий підхід що
core/Pip.php (sodium_crypto_sign_*). build.py лишається лише пілотним/тестовим інструментом.
```
