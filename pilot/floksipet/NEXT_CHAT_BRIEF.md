# БРІФ ДЛЯ НОВОГО ЧАТУ: Dealer-side PIP на PForm

**Мета задачі:** реалізувати на PForm (маркетплейс-платформа дилерів) споживання PIP-фіду
виробника (Floksi Pet) за моделлю: дилер сам обирає, які поля брати з фіду виробника
(`sync_policy` per-field: always/manual/never), решта лишається на розсуд/дані дилера
(ціна, наявність, фото — завжди його), система у фоні виявляє оновлення фіду й підтягує
їх автоматично лише для полів з `always`. Захист від підміни — Ed25519-підпис (вже є).

Власник хоче **повну модель одразу**: БД-таблиця + polling-механізм + UI для дилера.

---

## 1. ЩО ВЖЕ ГОТОВО (не робити заново, не перечитувати)

### 1.1. Артикул/nonce/облік (Google Sheets)
- `docs/article/filtred/integrations/OblikGenerator.gs` — Apps Script генератор для вкладки «одяг».
  Один прогін («Облік → Генерувати») дає: детермінований артикул (`630790.XXXXXXX`,
  base36-хеш кортежу ідентичності, стабільний, НЕ bit-packed), ціну (з зовнішньої таблиці
  `ціни` за матеріал+назва+розмір + надбавка за принт), фото (реєстр_фото), багатий опис
  (структура як старий `catalog_new.php::generateDescription`, 7 секцій), Merchant-поля
  (стать/вік/вага/keywords/категорія/google_category).
- Усі словники — у вкладках `реєстр_*` (матеріал/назва/колір/аліаси/розмір/надбавки/фото/температура),
  редагуються БЕЗ коду. `setupRegistries()` створює/дооновлює їх, не затираючи правки.
- Результат прогону — файл `docs/article/фінал_одяг.csv` (661 товар, заголовки:
  `артикул,бренд,вид,тип,назва,модифікації,матеріал,волокно,начіс,stretch,колір,принт,hex,
  розмір,стать,вік,вага_г,кількість,ціна,категорія,ключові_слова,фото,опис,google_category,HS`).
- Повна документація моделі: `docs/article/filtred/OBLIK_TZ.md` (інваріанти OBL-01..16).
- Пам'ять сесії: memory-файл `oblik-redesign-tz.md` (memory search: "oblik") — там усі рішення
  й компроміси з власником, якщо треба контекст ЧОМУ так, а не як.

### 1.2. PIP-фід виробника — ВЖЕ В ПРОДАКШН
- `docs/git_PIP/pilot/floksipet/build.py` — читає `фінал_одяг.csv` (CSV_ALIASES розпізнають
  українські заголовки напряму), розкладає поля в PIP-бакети:
  - `invariant`: material, color, **pattern** (принт ОКРЕМО від color!), size, gender,
    age_group, weight_g, country_of_origin, brand
  - `localized.uk`: name, description, images, **keywords**, **category**
  - `commerce`: suggested_price, price_currency (підписане MSRP)
  - `offers` (НЕПІДПИСАНЕ): availability, price, shippingWeight, google_product_category,
    product_type, sku, url
  - Підписує Ed25519-ключем з `keys/private.key` (реальний, вже є в repo).
- Ключі вже існують: `docs/git_PIP/pilot/floksipet/keys/private.key` + `public.key`.
  Публічний ключ: `base64url:A7Oym-XJEcGFHRSv-rQ2ypVvv8oV9QSdJUPdEL8y1cA`
- **Файл виведено в продакшн:** `docs/git_PIP/pilot/floksipet/.well-known/pip/index.json`
  (661 товар, 2 363 090 байт) → викладено на `https://floksipet.com/.well-known/pip/index.json`
  → ПЕРЕВІРЕНО: MD5 живого файлу на сайті == MD5 локального (curl + md5sum, збіглись).
  → `python3 verify.py` (у тій же папці) = `✅ ALL 661 products verified`.
- **DNS TXT-запис додано** (Access Level 2, домен↔ключ):
  `_pip.floksipet.com TXT "pip1 k=ed25519 pubkey=A7Oym-XJEcGFHRSv-rQ2ypVvv8oV9QSdJUPdEL8y1cA"`
  (канонічна форма §18.1: один запис на ключ; без префікса `base64url:` і без `domain=`)
  Поширення DNS в процесі (нормально: різні резолвери бачать TXT у різний час, то з'являється
  то зникає — це очікувано, не баг, само вирівняється).
- **Автоматичного /register/challenge процесу від openpip.org НЕ існує** (ROADMAP.md незакрита
  галочка) — поточний TXT-запис це самостійна self-attestation форма за прикладом з
  PHILOSOPHY.md/key-rotation.schema.json, сумісна з майбутнім автоматичним flow.

### 1.3. Перевірка одного товару (приклад для тестів на PForm)
Один випадковий рядок з фіду вже витягнутий, підписаний і верифікований окремо (proof of concept
перед повним прогоном). Приклад PID з живого фіду: `2dUrRxgLAE1ffg66` ← nonce `630790.4IHYVDG`.
Референсна команда підпису (уже відпрацьована, працює):
```
cd docs/git_PIP/pilot/floksipet
python3 build.py --source "../../../article/фінал_одяг.csv" --out .well-known/pip/index.json
python3 verify.py
```

---

## 2. ТОЧНІ РОЗДІЛИ СПЕЦИФІКАЦІЇ (не шукати заново — вже перевірено агентом-дослідником)

Джерело істини: `docs/git_PIP/spec/v2.2/PIP_Specification_v2_2.md` (3566 рядків) +
`docs/git_PIP/schemas/*.json` + `docs/git_PIP/openapi/pip-api-v2.2.yaml` +
`docs/git_PIP/pilot/floksipet/DEALER.md` (готовий гайд для дилера-споживача, ВЖЕ ІСНУЄ,
прочитати першим — там вже описано базовий flow).

### 2.1. Canonical vs довільні поля
**§6.6** "Розширюваність — нові поля без зміни ядра" (рядки 627-651): 3 рівні полів —
(1) Field Registry §3 (стандартні, канонічний Schema.org-мапінг, нове поле = мінорна версія
реєстру), (2) `additionalProperty` (Schema.org PropertyValue, MUST мати `propertyID`),
(3) EU Digital Product Passport / ESPR-сумісність. PID/підпис/feed_hash обчислюються над
`canonical_json(signing_payload)` БУДЬ-ЯКОЇ структури, незалежно від набору полів.
**§3** Field Registry (рядки 206-238) — таблиця стандартних полів (weight_g, gtin, mpn,
country_of_origin, color, material, energy_class, certifications...).

### 2.2. Вибіркова підписка дилера на поля — ГОЛОВНЕ ДЛЯ ЦЬОГО ЗАВДАННЯ
**§14** "Підписка дилера" (рядки 968-991) — точний JSON-формат:
```json
{
  "pip:linked_pid": "2QMbLiwWmfnoLDHB",
  "subscribed_vid": 1,
  "sync_policy": {
    "weight_g":     "always",
    "gtin":         "always",
    "name_uk":      "manual",
    "images":       "never",
    "price":        "never"
  }
}
```
Три режими (рядки 985-989):
| Режим | Поведінка |
|---|---|
| `always` | Автооновлення при кожній новій версії |
| `manual` | Показати що є оновлення, дилер вирішує |
| `never` | Ніколи не брати від виробника |
Дефолт для нових полів: `manual` (рядок 991).

**§9.2** "Права на поля" (рядки 794-806):
| Поле | Дилер може міняти? |
|---|---|
| `invariant.*` | ❌ MUST NOT |
| `localized.name/description/images` | ✅ MAY (override) |
| `suggested_price` (MSRP) | успадковує як орієнтир |
| `offers.price/availability` | ✅ завжди своя |
| `dealer_sku` | ✅ завжди своя |

**§10** "Dealer Listing — формальна схема" (рядки 849-897) — повний JSON-приклад з
`sync_policy`, `local_overrides`, `conflict_check`. Правило (рядок 894):
`local_overrides` MUST NOT містити invariant поля (weight_g, dimensions, gtin).

**Готова JSON Schema:** `docs/git_PIP/schemas/dealer-listing.schema.json` — окрема сутність
DealerListing з власними price/currency/availability/stock_qty/images/description_override,
`additionalProperties: false` (без прав на invariant/localized виробника).

### 2.3. Виявлення оновлень + автооновлення
**§13** "Система сповіщень" (рядки 948-965) — 3 рівні:
- Рівень 1 (є, робочий): **ETag polling** — `GET /p/{pid}` з `If-None-Match: "vid-1-a3f82c1d"`
  → `304 Not Modified` або `200` + нові дані.
- Рівень 2 (є, концепт): RSS/Atom `GET /feed/{brand_owner_id}`.
- Рівень 3 (**НЕ РЕАЛІЗОВАНО НІДЕ**, лише назва): Webhook, тільки enterprise, тільки після
  "Фази 3" — **немає формату payload, підпису, retry-політики**. Не покладатись на це.

**§12** Версіонування (рядки 924-944): `pip:vid` зростає MUST при зміні фізичних характеристик
(weight_g, gtin, mpn...), НЕ зростає для name/description. `feed_version = SHA256(canonical_json)[:8]`.

**§11** Алгоритм пріоритету джерела (рядки 902-919):
```
1. pip:feed_url є і доступний? → owner_feed
2. недоступний? → кешовані дані + owner_feed_unavailable: true
3. немає feed_url? → registry
```
"Фід MUST перевірятись фоново (cron, TTL = 1 година). Не синхронно при запиті."

`docs/git_PIP/schemas/discovery-index.schema.json` — TTL-правила: 6г для нових PID (<7 днів),
1д (7-180 днів), 7д (>180 днів), 30д (deprecated), never (archived). Поле `seq` для fork-detection.

**Практичний рецепт з `pilot/floksipet/DEALER.md` (Step 5):** "Re-fetch periodically. Detect
changes via each product's `pip:feed_hash` (and `pip:seq`): unchanged hash → nothing to do;
changed → re-verify, then refresh your listing."

### 2.4. Захист від підміни (найдетальніший розділ специфікації)
**§23** Криптографічний підпис фіду:
- **§23.3** (рядки 1676-1717) — що ВИКЛЮЧЕНО з підпису:
  `pip:signature`, `pip:signed_at`, `pip:feed_hash`, `pip:feed_url`, `pip:transfer_from`,
  `pip:roles`, **`offers`** (дилерський офер — НЕ підписаний виробником).
  Правило: `signing_payload = record \ SIGNING_EXCLUDED` (whitelist через blacklist).
  Той самий список — `schemas/signed-feed.schema.json` `$defs.signedPayload` (рядки 328-352).
- **§23.4** (рядки 1719-1748) — 5-крокова верифікація: PID-деривація → Ed25519.verify →
  feed_hash mismatch check → replay check (`pip:seq > last_known_seq`) → chain break check
  (`pip:prev_hash == stored_feed_hash[seq-1]`).
- **Ключовий факт:** дилер НЕ може дописати щось у `invariant`/`localized`/`commerce` без
  ламання підпису. `offers` (де дилер пише ціну/наявність) явно виключений з підпису — тому
  дилерські дані не потребують ключа виробника і не ламають верифікацію.
- З `pilot/floksipet/DEALER.md`: "You must never modify the signed buckets; doing so breaks
  verification for everyone."

### 2.5. "Фід як торент" — це метафора, не буквальний протокол
**§2** (рядки 142-180): аналогія BitTorrent+DNS — "Seeder може бути будь-хто = фід може
хоститися де завгодно", "підпис самодостатній = не залежить від того, де лежить".
**§21.1** (рядки 1278-1292): фід може жити на `domain.com/.well-known/pip/{pid}.json`,
GitHub Pages, IPFS (`ipfs://Qm...`), дзеркалі будь-якого PIP-сервера.
**§21.6 + §22.w** (рядки 1340-1355, 1599-1625): реальний механізм — офіційні **щомісячні
підписані gzip NDJSON-снепшоти** від openpip.org (`GET /export/{owner}` для повного вивантаження),
НЕ реальний BitTorrent (немає infohash/.torrent/DHT/peer discovery).
**Висновок:** не проєктувати P2P-протокол — досить розуміти "фід самодостатньо верифікується
незалежно від хоста", решта (реальна відмовостійкість) — це просто "клади копію де хочеш".

---

## 3. ЩО РОБИТИ — ПЛАН (повна модель одразу, як хотів власник)

Власник обрав "Одразу повна модель (БД + sync_policy + UI)". Складові:

1. **Прочитати спершу** `docs/git_PIP/pilot/floksipet/DEALER.md` — там уже є базовий
   dealer-guide (fetch → verify → parse), не дублювати, розширювати.
2. **Знайти структуру PForm** — стек (ймовірно PHP + MySQL, за пам'яттю `pform-environment`/
   `pform-codemap` є докемап `docs/CODEMAP.md` у репо PForm — прочитати першим, там оркестратор
   документації проєкту). НЕ відомо з цього чату, де саме лежить репо PForm — знайти/спитати.
3. **БД:** таблиця `dealer_listings` (чи подібна) — за зразком `dealer-listing.schema.json`:
   `pid, linked_nonce, sync_policy(json), cached_invariant, cached_localized, local_price,
   local_availability, last_feed_hash, last_checked_at` (це чернетка зі звіту агента,
   звірити з реальною схемою PForm, не копіювати сліпо).
4. **Fetch+verify модуль** (PHP, бо PForm на PHP): порт логіки з `verify.py`/`pip_core.py`
   (Ed25519 через `sodium_crypto_sign_verify_detached` в PHP, canonical_json той самий алгоритм).
5. **Polling механізм**: cron-джоба, TTL 1 година (§11), ETag/If-None-Match або просто
   `feed_hash`-порівняння (простіше, той самий ефект).
6. **Sync engine**: при зміні фіду — для кожного PID/поля дивитись `sync_policy`, `always` →
   оновити автоматично, `manual` → позначити "є оновлення" в UI, `never` → ігнорувати.
7. **UI для дилера**: перемикачі always/manual/never на кожне синхронізоване поле товару +
   індикатор "є оновлення, застосувати?" для `manual`-полів.
8. Захист: перевірка підпису ПЕРЕД будь-яким записом у БД; ніколи не довіряти неверифікованому
   fetch; offers/ціна/наявність — завжди з дилерської таблиці, не з підписаного payload.

**Підхід до роботи:** за CLAUDE.md власника — покроково, з "Approve Step X" на кожному кроці,
показувати diff і QA перед переходом далі. Не робити все одразу без проміжних підтверджень,
навіть якщо мета — "повна модель".

---

## 4. ВАЖЛИВІ УТОЧНЕННЯ ВІД ВЛАСНИКА (дослівний контекст, не спрощувати)

Оригінальна вимога власника: "треба щоб пформ був адаптивний до різних данних, але до тих
полів що канонічні. були раніше розмови що є фід і людина сама підписується на обовязкові
поля а також на що є. щоб дилер сам міг вирішити що йому зпарсити, а що вписати своє. в
необовязкові для ПІД поля. ну і він може підписатися коли завгодно на них, а також завжди
бачити помітку що щось оновилося, якісь поля в фоні, а якщо він підписаний на оновлення то
вони оновлюються у дилера автоматично. і щоб це не могли підмінити чи ще щось. тобто це все
на рівні коду і мінімум втручання. раз налаштував і користуєшся поки фід не зникне."

Це співпадає з §14 sync_policy практично 1:1 — власник, ймовірно, вже десь бачив/обговорював
цю секцію специфікації раніше (звідси "були раніше розмови").

Про TXT/domain verification: якщо потрібно — вже зроблено (розділ 1.2 вище), не робити повторно.
