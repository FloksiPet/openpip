# ТЗ: openpip.org — Веб-сайт і GitHub репозиторій
> ## ⚠️ Статус документа — прочитати першим
>
> **Це ТЗ на майбутнє, а не опис наявного.** Станом на **2026-08-05** із 12 критеріїв
> готовності (розділ 9) виконано **3**, частково виконано **2**, не виконано **7**.
>
> | | Критерій | Стан |
> |---|---|---|
> | ✅ | GitHub-репозиторій публічний | `pip-protocol/pip-protocol` |
> | ✅ | Python test suite проходить усі вектори | 50 із 50 обовʼязкових кейсів виконуються, waiver-ів немає. Реалізація на JS — ні: її харнес мовчки пропускає набори без ранера (див. AGENTS.md §9) |
> | ✅ | `vectors.json` містить вектори Додатка D | D.1–D.8 + bundle + versioning; `D.8` приведено до §18.1 і покрито ранером |
> | ⚠️ | `sha256(π)` наведено в README | немає |
> | ⚠️ | Spec ідентичний `PIP_Specification_v2.0.1.md` | застаріло — майстер уже **v2.2** |
> | ❌ | `curl openpip.org/p/{pid}` | сервера немає, домен не зареєстровано |
> | ❌ | `curl openpip.org/verify/…` | те саме |
> | ❌ | `POST /register/ping` | те саме |
> | ❌ | `/register` wizard для нетехнічного виробника | немає; задачу частково закриває `site/pip-studio.html` |
> | ❌ | DNS TXT → Access Level 2 автоматично | немає |
> | ❌ | Web Trust за TTL (§16.4) | немає |
> | ❌ | ZOMBIE PIDs видаляються через cron | немає |
>
> **Розбіжності з реальністю, про які треба знати:**
>
> - ТЗ базується на **v2.0.1**; чинний майстер — **v2.2** (документ на дві версії позаду).
> - ТЗ описує **багаторепову** структуру (`pip-protocol/spec`, `pip-py`, `pip-js`, `pip-php`,
>   `openpip-registry`). Насправді все живе в **одному** репозиторії `pip-protocol/pip-protocol`.
>   Репозиторію `openpip-registry` не існує — це запланований reference-сервер (розділ 6).
> - ТЗ згадує ліцензію `CC0 1.0` для спеки. Чинний `LICENSE` каже інше — розбіжність в роботі.
>
> Усе невиконане — це **Фаза 2** (публічний індекс). Актуальний стан → [`ROADMAP.md`](../ROADMAP.md).

---

## Product Identity Protocol — Public Face + Open Standard

**Версія:** 1.0  
**Дата:** 2026-06-12  
**Статус:** Ready for implementation  
**Базується на:** PIP Specification v2.0.1 + gap analysis

---

## Зміст

1. [Що таке openpip.org і навіщо він існує](#1)
2. [Архітектура: два незалежних продукти](#2)
3. [openpip.org — веб-сайт](#3)
4. [openpip.org — Registry API (бекенд)](#4)
5. [GitHub репозиторій: pip-protocol](#5)
6. [GitHub репозиторій: openpip-registry](#6)
7. [Технічний стек](#7)
8. [Фазування запуску](#8)
9. [Критерії готовності (Definition of Done)](#9)

---

<a name="1"></a>
## 1. Що таке openpip.org і навіщо він існує

```
openpip.org — це перший публічний індекс Product Identity Protocol (PIP).

Він НЕ є:
  — центральною базою даних (протокол децентралізований)
  — авторитетом (корінь — π-константа у специфікації)
  — єдиним індексом (будь-хто може підняти свій)

Він Є:
  — першою та найзручнішою точкою входу до екосистеми PIP
  — публічним пошуком PIDs за всіма індексованими товарами
  — API endpoint для GET /p/{pid} — стандартний URL товарного паспорта
  — репозиторієм специфікації протоколу (living standard)
  — інструментом верифікації (verify tool, DNS checker)
  — документацією для розробників і виробників
```

### Аудиторія

| Хто | Що шукає на сайті |
|-----|-------------------|
| **Школяр / ФОП** | "як зареєструвати мій перший товар" |
| **Дилер / магазин** | "як вставити PID у свою систему" |
| **Розробник** | "як реалізувати PIP в своєму SaaS" |
| **Виробник / бренд** | "як підтвердити свій бренд через DNS" |
| **Корпорація / маркетплейс** | "специфікація для інтеграції" |
| **Академія / стандарти** | "відкрита документація і ADR" |

### Ключова метафора для тексту сайту

Не "реєстр товарів". Не "база даних".

```
Кожен товар — цифровий паспорт.
Незалежний від магазину. Підписаний виробником.
Верифікований математично.
Читається будь-якою системою.
```

---

<a name="2"></a>
## 2. Архітектура: два незалежних продукти

```
┌─────────────────────────────────────────────────────────┐
│                    openpip.org                          │
│                                                         │
│  ┌──────────────────┐    ┌───────────────────────────┐  │
│  │  ПУБЛІЧНИЙ САЙТ  │    │     REGISTRY API          │  │
│  │  (статичний)     │    │     (динамічний)           │  │
│  │                  │    │                            │  │
│  │  - лендінг       │    │  GET /p/{pid}              │  │
│  │  - документація  │    │  GET /verify/{pid}         │  │
│  │  - spec viewer   │    │  POST /register/ping       │  │
│  │  - playground    │    │  GET /p/{pid}/trust        │  │
│  │  - blog/news     │    │  GET /feed/{owner_id}      │  │
│  └──────────────────┘    │  GET /export/{owner_id}    │  │
│         ↑                │  GET /search               │  │
│    Next.js / static      └───────────────────────────┘  │
│                                   ↑                     │
│                              PHP 8.2 / MySQL 8.4        │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│               github.com/pip-protocol                   │
│                                                         │
│  pip-protocol/spec          ← специфікація (living)    │
│  pip-protocol/test-vectors  ← канонічні вектори        │
│  pip-protocol/schema        ← JSON Schema + SQL        │
│  pip-protocol/libraries     ← reference implementations│
│  pip-protocol/registry-ref  ← reference index server  │
└─────────────────────────────────────────────────────────┘
```

---

<a name="3"></a>
## 3. openpip.org — веб-сайт

### 3.1 Структура сторінок

```
/                          → Головна (лендінг)
/spec                      → Специфікація (living document)
/spec/v2.0.1               → Конкретна версія
/spec/changelog            → Changelog всіх версій
/docs                      → Документація (для кожної аудиторії)
/docs/getting-started      → Для виробника (5 хвилин)
/docs/dealer               → Для дилера
/docs/developer            → Для розробника API
/docs/self-hosting         → Для тих хто піднімає свій індекс
/p/{pid}                   → Публічна картка товару (SEO-friendly)
/search                    → Пошук за PID / назвою / GTIN
/verify                    → Інструмент верифікації (playground)
/register                  → Реєстрація нового PID (wizard)
/field-registry            → Реєстр канонічних значень полів
/blog                      → Новини протоколу
/about                     → Про проект, governance, roadmap
```

### 3.2 Головна сторінка /

**Hero секція:**
```
[Заголовок]
Кожен товар — паспорт.
Від шкільного малюнка до світового бренду.

[Підзаголовок]
PIP — відкритий протокол цифрової ідентичності товару.
Безкоштовно. Децентралізовано. Математично верифіковано.

[CTA кнопки]
  [Зареєструвати перший товар →]   [Читати специфікацію →]
```

**Три колонки "Як це працює":**
```
[1. Виробник]              [2. Дилер]               [3. Будь-хто]
Генерує ключову пару.      Вставляє PID.            Сканує QR або
Публікує підписаний         Отримує паспорт          GET /p/{pid}.
фід. Додає DNS TXT.         автоматично.             Отримує Schema.org.
```

**Реальний приклад прямо на сторінці:**
```json
{
  "@type": "Product",
  "name": "Глиняний кабачок",
  "pip:pid": "2QMbLiwWmfnoLDHB",
  "pip:verified": true,
  "weight": { "value": 180, "unitCode": "GRM" }
}
```

**Інтерактивний verify widget (вбудований на головну):**
```
Введіть PID:  [2QMbLiwWmfnoLDHB      ]  [Перевірити →]
→ ✅ PID верифікований. Web Trust: 0.73. DNS: ✓
```

**Аудиторні плитки:**
```
🎨 Я школяр / майстер       🏪 Я магазин / дилер
🏭 Я виробник               💻 Я розробник
🌍 Я маркетплейс            📋 Я стандарти / академія
```
Кожна → відкриває свій getting-started path.

**Footer:**
```
Протокол відкритий. Специфікація: openpip.org/spec
GitHub: github.com/pip-protocol
Ліцензія: специфікація — CC BY 4.0, код — Apache-2.0 (див. `LICENSE`). Корінь: π-константа.
```

---

### 3.3 Сторінка /p/{pid} — публічна картка товару

**URL:** `https://openpip.org/p/2QMbLiwWmfnoLDHB`

**Мета:**
- Людиночитабельна картка товару
- Машиночитабельна (Schema.org JSON-LD у `<head>`)
- SEO-оптимізована
- QR-код генерується на льоту

**Структура сторінки:**

```
┌──────────────────────────────────────────────────────┐
│  [Фото якщо є]    Глиняний кабачок                   │
│                   PID: 2QMbLiwWmfnoLDHB                    │
│                   ✅ Математично верифікований        │
│                   🌐 Web Trust: 0.73                  │
│                   🏭 Виробник: Майстерня Марії        │
│                   🔒 DNS верифіковано: maria-studio.ua│
├──────────────────────────────────────────────────────┤
│  ХАРАКТЕРИСТИКИ                    QR-КОД            │
│  Вага: 180 г               [QR: openpip.org/p/...]   │
│  Розміри: 120×80×80 мм                               │
│  Матеріал: Кераміка                                   │
│  Країна: Україна                                      │
├──────────────────────────────────────────────────────┤
│  ДИЛЕРИ (N пропозицій)                               │
│  MyShop  350 UAH  В наявності  [→ Купити]            │
│  ArtShop 380 UAH  В наявності  [→ Купити]            │
├──────────────────────────────────────────────────────┤
│  ВЕРИФІКАЦІЯ                                         │
│  verify(2QMbLiwWmfnoLDHB, pubkey, nonce) = ✅ TRUE         │
│  Ed25519 підпис: ✅ Валідний                         │
│  DNS TXT _pip.maria-studio.ua: ✅ Знайдено           │
│  Остання версія: seq=1, vid=1                        │
├──────────────────────────────────────────────────────┤
│  ТЕХНІЧНІ ДЕТАЛІ (collapsed)                         │
│  [JSON-LD] [Raw feed] [Verify API] [History]         │
└──────────────────────────────────────────────────────┘
```

**SEO мета-теги:**
```html
<title>Глиняний кабачок (2QMbLiwWmfnoLDHB) — openpip.org</title>
<meta name="description" content="Паспорт товару: Глиняний кабачок. Виробник: Майстерня Марії. Вага: 180г. Перевірено через PIP протокол.">
<script type="application/ld+json">{ /* Full Schema.org Product */ }</script>
```

---

### 3.4 Сторінка /docs/getting-started (для виробника)

**Заголовок:** "Зареєструй свій перший товар за 5 хвилин"

**Покрокова інструкція:**

```
Крок 1: Генеруй ключову пару
━━━━━━━━━━━━━━━━━━━━━━━━━━━
pip install pip-protocol   або   npm install @pip-protocol/core

python3 -c "from pip_protocol import keygen; k = keygen(); print(k)"
→ privkey: keep_this_secret_forever.json
→ pubkey:  O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik

⚠️ privkey = твій підпис. Втрата = ручний review. Зберігай офлайн.

Крок 2: Зареєструй PID
━━━━━━━━━━━━━━━━━━━━━━
pip register \
  --pubkey O2onvM62... \
  --nonce  "my-first-product-2026" \
  --name   "Мій товар"
→ PID: 5xcJLpHK3zUgNkT6
→ feed: .well-known/pip/5xcJLpHK3zUgNkT6.json

Крок 3: Опублікуй фід (обирай варіант)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Варіант A: На своєму домені
  → Завантаж feed.json → https://yourdomain.com/.well-known/pip/5xcJLpHK3zUgNkT6.json

Варіант B: GitHub Pages (безкоштовно)
  → Fork pip-protocol/feed-template
  → Push feed.json
  → GitHub Pages = твій хостинг фіду

Варіант C: IPFS (максимальна децентралізація)
  → ipfs add 5xcJLpHK3zUgNkT6.json
  → pin на nft.storage або web3.storage (безкоштовно до 1 GB)

Крок 4: Додай DNS TXT (для Web Trust +0.35)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
_pip.yourdomain.com  TXT  "pip1 k=ed25519 pubkey=O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik"

Крок 5: Повідом індекс
━━━━━━━━━━━━━━━━━━━━━
POST https://openpip.org/register/ping
{ "feed_url": "https://yourdomain.com/.well-known/pip/5xcJLpHK3zUgNkT6.json" }
→ { "status": "queued", "estimated_index": "< 1 хвилина" }
```

---

### 3.5 Сторінка /verify — Playground

**Два режими:**

**Режим 1: Перевір PID**
```
PID:     [ 2QMbLiwWmfnoLDHB        ]
pubkey:  [ O2onvM62...       ]
nonce:   [ handmade-zucchini ]
[Перевірити]

Результат:
✅ PID математично валідний
   formula: Base58(SHA256("pip/1.0/π=..." + pubkey_hex + nonce))[0:16]
   expected: 2QMbLiwWmfnoLDHB
   got:      2QMbLiwWmfnoLDHB
```

**Режим 2: Перевір DNS TXT**
```
Домен:  [ maria-studio.ua    ]
[Перевірити DNS]

Результат:
✅ DNS TXT знайдено: _pip.maria-studio.ua
   pid=2QMbLiwWmfnoLDHB  pubkey=O2onvM62...  nonce=handmade-zucchini-red-2026
✅ PID верифікований математично
✅ Access Level 2 буде присвоєно автоматично
```

---

### 3.6 Сторінка /spec — Living Standard

Рендер специфікації з GitHub (markdown → HTML), з:
- Sidebar навігацією за розділами
- Версіями (v2.0.1, v2.0, v1.1...)
- Посиланням "Запропонувати зміну" → GitHub PR
- Мовами: UA (основна), EN (переклад)
- Copy-кнопками для всіх code блоків

---

### 3.7 Сторінка /register — Wizard реєстрації

**Крок 1: Вибір шляху**
```
Ти хто?
  🎨 [Майстер / невеликий виробник]  → спрощений flow
  🏭 [Компанія / бренд]              → повний flow
  💻 [Розробник / інтеграція]        → API flow
```

**Крок 2: Генерація ключів (у браузері, WebCrypto API)**
```
⚠️ Ключі генеруються локально. Ми НІКОЛИ не бачимо privkey.
[Згенерувати ключову пару]
→ privkey.json  [Завантажити і зберегти ОБОВ'ЯЗКОВО]
→ pubkey: O2onvM62...
```

**Крок 3: Дані товару**
```
Назва:          [________________]
Nonce:          [product-name-2026] (підказка: зробіть осмисленим)
Вага (г):       [____]
Матеріал:       [CERAMIC ▼]
Країна:         [UA ▼]
```

**Крок 4: Генерація і публікація**
```
Ваш PID: 2QMbLiwWmfnoLDHB
[Завантажити feed.json]
[Скопіювати для GitHub Pages]
[Інструкція з публікації]
[Повідомити openpip.org]
```

---

<a name="4"></a>
## 4. openpip.org — Registry API

### 4.1 Всі endpoints

| Method | Path | Auth | Опис |
|--------|------|------|------|
| `GET` | `/p/{pid}` | — | Schema.org JSON-LD товару |
| `GET` | `/p/{pid}/raw` | — | Внутрішній формат (indexed дані) |
| `GET` | `/p/{pid}/trust` | — | Web Trust Signal (кешований) |
| `GET` | `/p/{pid}/diff?from_vid={n}` | — | Diff між версіями |
| `GET` | `/p/{pid}/lpn/{lpn}` | — | Товар + статус посилки |
| `GET` | `/p/{pid}/history` | — | Всі версії фіду (seq) |
| `GET` | `/verify/{pid}?pubkey={hex}&nonce={str}` | — | Stateless верифікація PID |
| `GET` | `/search?q={query}&lang={lang}` | — | Повнотекстовий пошук |
| `GET` | `/feed/{owner_id}` | — | Atom feed змін власника |
| `GET` | `/export/{owner_id}` | `API-Key` | ZIP архів для міграції |
| `GET` | `/api/v1/carrier/{prefix}` | — | Інформація перевізника |
| `GET` | `/api/v1/field-registry` | — | Canonical colors/materials |
| `GET` | `/snapshots/{year}-{month}.json.gz` | — | Публічний місячний snapshot |
| **`POST`** | **`/register/ping`** | — | Notify про новий/оновлений фід |
| `POST` | `/register/challenge` | `API-Key` | Запит на brand_owner challenge |
| `GET` | `/admin/notifications` | `Admin` | GTIN конфлікти, pending challenges |

---

### 4.2 POST /register/ping — Bootstrap endpoint

**Request:**
```http
POST /register/ping
Content-Type: application/json

{
  "feed_url": "https://maria-studio.ua/.well-known/pip/2QMbLiwWmfnoLDHB.json"
}
```

**Що відбувається:**
```
1. Система завантажує feed_url (timeout: 5s)
2. Верифікує Ed25519 підпис
3. verify(pid, pubkey, nonce) == TRUE?
4. Якщо так → ставить у чергу індексування (async)
5. Відповідає негайно
```

**Response 200:**
```json
{
  "status": "queued",
  "pid": "2QMbLiwWmfnoLDHB",
  "estimated_index_seconds": 60,
  "message": "Фід поставлено в чергу верифікації"
}
```

**Response 400:**
```json
{
  "error": "feed_verification_failed",
  "code": 400,
  "detail": "Ed25519 signature invalid",
  "feed_url": "https://..."
}
```

**Response 429:**
```json
{
  "error": "rate_limit",
  "code": 429,
  "detail": "Max 10 pings per hour per IP",
  "retry_after": 3600
}
```

**Rate limiting:** 10 pings/год per IP (без auth), 1000/год з `API-Key`.

---

### 4.3 GET /p/{pid} — Schema.org відповідь

**Headers відповіді:**
```http
Content-Type: application/ld+json
Access-Control-Allow-Origin: *
Cache-Control: public, max-age=3600
ETag: "vid-1-a3f82c1d"
X-PIP-Version: 2.0.1
X-PIP-Verified: true
X-PIP-Web-Trust: 0.73
X-PIP-Data-Source: owner_feed
```

**Якщо PID не знайдений:**
```json
{
  "error": "not_found",
  "code": 404,
  "pid": "2QMbLiwWmfnoLDHB",
  "message": "PID не знайдений в індексі"
}
```

---

### 4.4 Стандартний формат помилок API

**Всі помилки MUST відповідати схемі:**
```json
{
  "error": "machine_readable_code",
  "code": 400,
  "detail": "Людиночитабельне пояснення",
  "field": "опційно — яке поле викликало проблему",
  "docs": "https://openpip.org/docs/errors#machine_readable_code"
}
```

| HTTP | error | Коли |
|------|-------|------|
| 400 | `invalid_pid_format` | PID не відповідає Base58[16] |
| 400 | `feed_verification_failed` | Ed25519 або verify() провалились |
| 400 | `invalid_pubkey_format` | pubkey не hex і не base64url |
| 400 | `feed_unreachable` | feed_url timeout |
| 404 | `not_found` | PID немає в індексі |
| 409 | `gtin_conflict` | GTIN вже є у іншого brand_owner |
| 410 | `pid_archived` | PID видалений (soft delete) |
| 429 | `rate_limit` | Перевищено ліміт запитів |
| 422 | `invariant_conflict` | Dealer намагається змінити invariant |
| 500 | `internal_error` | Серверна помилка |

---

### 4.5 GET /verify/{pid} — Stateless верифікація

```
GET /verify/2QMbLiwWmfnoLDHB?pubkey=3b6a27bc...&nonce=handmade-zucchini-red-2026

Response 200:
{
  "pid": "2QMbLiwWmfnoLDHB",
  "valid": true,
  "formula": "Base58(SHA256(PIP_CONSTANT + pubkey_hex + nonce))[0:16]",
  "pip_constant": "3.14159265358979323846264338327950288",
  "computed": "2QMbLiwWmfnoLDHB",
  "pubkey_format_used": "hex"
}
```

**Підтримувані формати pubkey:**
- Hex: `3b6a27bcceb6a42d...` (64 символи)
- Base64url: `O2onvM62pC1io6jQ...` (43 символи, без `base64url:` префікса)

Сервер автоматично визначає формат за довжиною. Конверсія:
```
base64url → bytes → hex → використовується у формулі
```

---

<a name="5"></a>
## 5. GitHub репозиторій: pip-protocol/spec

### 5.1 Структура

```
pip-protocol/
├── README.md                    ← Головний вхідний документ
├── LICENSE                      ← CC0 1.0 Universal (public domain)
├── CONTRIBUTING.md              ← Як запропонувати зміну
├── CODE_OF_CONDUCT.md
│
├── spec/
│   ├── v2.0.1/
│   │   ├── PIP_Specification.md ← Канонічний spec файл
│   │   ├── CHANGELOG.md
│   │   └── OPEN_ITEMS.md        ← Задокументовані прогалини v2.1
│   ├── v2.0/
│   │   └── PIP_Specification.md
│   └── v1.1/
│       └── PIP_Specification.md
│
├── test-vectors/
│   ├── README.md                ← Як запустити тести
│   ├── vectors.json             ← Машиночитабельні вектори
│   ├── python/
│   │   └── test_pip.py          ← Python reference test suite
│   ├── javascript/
│   │   └── test_pip.js          ← JS/Node reference tests
│   ├── go/
│   │   └── test_pip_test.go     ← Go reference tests
│   └── rust/
│       └── test_pip.rs          ← Rust reference tests
│
├── schema/
│   ├── feed.schema.json         ← JSON Schema для підписаного фіду
│   ├── dealer_listing.schema.json
│   ├── web_trust_cache.schema.json
│   └── sql/
│       ├── mysql_8.4.sql        ← Повна SQL схема
│       └── migrations/
│           ├── v1.1_to_v2.0.sql
│           └── v2.0_to_v2.0.1.sql
│
├── field-registry/
│   ├── colors.json              ← Canonical color values
│   ├── materials.json           ← Canonical material values
│   ├── carriers.json            ← Carrier registry
│   └── hs_codes_common.json     ← Поширені HS коди
│
├── adr/
│   ├── ADR-R01-pid-derivation.md
│   ├── ADR-R02-web-trust.md
│   ├── ADR-R03-dns-brand.md
│   ├── ADR-015-gtin-conflict.md
│   ├── ADR-016-ownership-roles.md
│   ├── ADR-017-dealer-listing.md
│   ├── ADR-018-lpn-not-pii.md
│   ├── ADR-019-data-portability.md
│   ├── ADR-020-schema-separation.md
│   ├── ADR-021-access-vs-trust.md
│   └── ADR-022-openpip-as-ca.md
│
├── examples/
│   ├── minimal-feed.json        ← Мінімальний валідний фід
│   ├── full-feed.json           ← Повний фід з усіма полями
│   ├── dealer-listing.json      ← Приклад dealer listing
│   ├── dns-txt-examples.txt     ← Приклади DNS TXT записів
│   └── self-hosted/
│       ├── nginx.conf           ← Nginx конфіг для .well-known
│       ├── apache.htaccess      ← Apache конфіг
│       └── github-pages/        ← Template для GitHub Pages
│
└── reference-implementations/
    ├── README.md
    ├── python/                  ← pip install pip-protocol
    │   ├── pip_protocol/
    │   │   ├── __init__.py
    │   │   ├── keygen.py        ← Ed25519 key generation
    │   │   ├── pid.py           ← derive_pid(), verify()
    │   │   ├── feed.py          ← Підписання і верифікація фіду
    │   │   └── dns.py           ← DNS TXT parsing
    │   ├── pyproject.toml
    │   └── tests/
    ├── javascript/              ← npm install @pip-protocol/core
    │   ├── src/
    │   │   ├── index.js
    │   │   ├── pid.js
    │   │   ├── feed.js
    │   │   └── verify.js
    │   └── package.json
    └── php/                     ← composer require pip-protocol/core
        ├── src/
        │   ├── PidGenerator.php
        │   ├── FeedSigner.php
        │   └── Verifier.php
        └── composer.json
```

---

### 5.2 README.md головного репозиторію

```markdown
# Product Identity Protocol (PIP)

Відкритий протокол цифрової ідентичності товару.
Від шкільного малюнка до всесвітнього бренду.

## В одному реченні

PID = підписаний товарний паспорт, незалежний від будь-якого магазину,
      верифікований математично, читабельний будь-якою системою.

## Чому не UUID, не GTIN, не SKU?

| | UUID | GTIN | SKU | PID |
|---|---|---|---|---|
| Математична верифікація | ❌ | ❌ | ❌ | ✅ |
| Самосуверенний (без реєстратора) | ✅ | ❌ | ✅ | ✅ |
| Підписаний виробником | ❌ | ❌ | ❌ | ✅ |
| Децентралізований | ✅ | ❌ | ✅ | ✅ |
| Сумісний з Schema.org | ❌ | ✅ | ❌ | ✅ |
| Короткий (16 символів) | ❌ | ✅ | ✅ | ✅ |

## 30 секунд — згенерувати перший PID

```python
pip install pip-protocol

from pip_protocol import keygen, derive_pid, sign_feed

keys = keygen()  # Ed25519 key pair
pid  = derive_pid(keys.pubkey_hex, "my-product-2026")
# → "AB82KD91XQ2Wp7Hk"

feed = sign_feed(keys, pid, {
    "name":      "Мій товар",
    "weight_g":  500,
    "material":  "CERAMIC"
})
# → підписаний фід готовий до публікації
```

## Математика не бреше

```
PID = Base58( SHA256( "3.14159265358979323846264338327950288" + pubkey_hex + nonce ) )[0:16]
```

Будь-хто верифікує без сервера. Корінь — число π, не компанія.

## Документація

- [Специфікація](spec/v2.0.1/PIP_Specification.md)
- [Перші кроки](https://openpip.org/docs/getting-started)
- [Test vectors](test-vectors/)
- [Reference implementations](reference-implementations/)

## Ліцензія

Специфікація: CC0 1.0 (public domain)
Код бібліотек: MIT
```

---

### 5.3 vectors.json — машиночитабельні тест-вектори

```json
{
  "version": "2.0.1",
  "pip_constant": "3.14159265358979323846264338327950288",
  "protocol_id": "pip/1.0/db8dc559",
  "test_pubkey": {
    "hex":       "3b6a27bcceb6a42d62a3a8d02a6f0d73653215771de243a63ac048a18b59da29",
    "base64url": "O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik"
  },
  "pid_derivation": [
    { "nonce": "product:001", "pid": "5xcJLpHK3zUgNkT6", "valid": true },
    { "nonce": "product:002", "pid": "44XZwC2i2u6BRShw", "valid": true },
    { "nonce": "handmade-zucchini-red-2026", "pid": "2QMbLiwWmfnoLDHB", "valid": true },
    { "nonce": "wrong-nonce",  "pid": "2QMbLiwWmfnoLDHB", "valid": false },
    { "nonce": "handmade-zucchini-red-2026", "pid": "WRONGPIDXX", "valid": false }
  ],
  "protocol_id_derivation": {
    "input": "3.14159265358979323846264338327950288",
    "sha256": "db8dc55940e6d40593c7003309b2b16d3dc34e03715d1e86a3ddcf951c863b90",
    "protocol_id": "pip/1.0/db8dc559"
  },
  "canonical_json": [
    { "input": {"b": 2, "a": 1}, "output": "{\"a\":1,\"b\":2}" },
    { "input": {"name": "Дрон"}, "output": "{\"name\":\"Дрон\"}" }
  ],
  "auto_sku": [
    { "id": 1,      "sku": "A000001" },
    { "id": 42,     "sku": "A000042" },
    { "id": 999999, "sku": "A999999" }
  ],
  "lpn_format": [
    { "carrier": "NP",  "waybill": "59000123456789", "lpn": "NP-59000123456789" },
    { "carrier": "DHL", "waybill": "1234567890",     "lpn": "DHL-1234567890"    }
  ]
}
```

---

<a name="6"></a>
## 6. GitHub репозиторій: pip-protocol/openpip-registry

**Це reference implementation Registry сервера** (не продакшн, а зразок для тих хто хоче підняти свій індекс).

```
openpip-registry/
├── README.md              ← "Підніми свій PIP індекс за 10 хвилин"
├── docker-compose.yml     ← mysql + php + nginx в одній команді
├── .env.example
│
├── api/                   ← PHP 8.2 API endpoints
│   ├── p.php              ← GET /p/{pid}
│   ├── verify.php         ← GET /verify/{pid}
│   ├── trust.php          ← GET /p/{pid}/trust
│   ├── ping.php           ← POST /register/ping
│   ├── search.php         ← GET /search
│   ├── export.php         ← GET /export/{owner_id}
│   ├── feed.php           ← GET /feed/{owner_id}
│   └── challenge.php      ← POST /register/challenge
│
├── core/
│   ├── PidVerifier.php    ← verify(pid, pubkey, nonce)
│   ├── FeedCrawler.php    ← Завантаження і верифікація фідів
│   ├── WebTrust.php       ← Обчислення Web Trust Signal
│   ├── DnsTxtChecker.php  ← Перевірка DNS TXT записів
│   ├── SchemaMapper.php   ← invariant/localized → Schema.org
│   └── DenyList.php       ← Перевірка проти deny lists
│
├── cli/
│   ├── crawl_feed.php     ← Кравлер: оновлення фідів
│   ├── compute_trust.php  ← Перерахунок Web Trust за TTL
│   ├── zombie_cleanup.php ← Видалення ZOMBIE PIDs
│   └── snapshot.php       ← Генерація місячного snapshot
│
├── cron/
│   └── crontab.example    ← Готовий crontab файл
│
└── sql/
    ├── install.sql        ← Повна схема з нуля
    └── seed.sql           ← Тестові дані (Maria's ceramics)
```

**docker-compose.yml для запуску:**
```yaml
version: '3.8'
services:
  db:
    image: mysql:8.4
    environment:
      MYSQL_ROOT_PASSWORD: ${DB_ROOT_PASS}
      MYSQL_DATABASE: pip_registry
  registry:
    build: .
    ports: ["8080:80"]
    depends_on: [db]
    environment:
      DB_HOST: db
      DB_NAME: pip_registry
```

**README.md для openpip-registry:**
```markdown
# openpip-registry — Reference PIP Index Server

Підніми свій PIP-сумісний індекс за 10 хвилин.

## Швидкий старт
git clone https://github.com/pip-protocol/openpip-registry
cd openpip-registry
cp .env.example .env
docker compose up -d
curl http://localhost:8080/p/2QMbLiwWmfnoLDHB

## Сумісність
Будь-який сервер що реалізує ці endpoints — PIP-сумісний:
  GET /p/{pid}                → Schema.org JSON-LD
  GET /verify/{pid}           → Stateless PID verification
  POST /register/ping         → Bootstrap new feed
  GET /export/{owner_id}      → Full data export

## Внести свій carrier
Відредагуй field-registry/carriers.json і зроби Pull Request.
```

---

<a name="7"></a>
## 7. Технічний стек

### openpip.org (продакшн)

| Компонент | Технологія | Причина |
|-----------|-----------|---------|
| Публічний сайт | Next.js 14 (static export) | SEO, швидкість, GitHub Pages |
| Registry API | PHP 8.2 | Той самий стек що PForm |
| База даних | MySQL 8.4 | Той самий стек що PForm |
| Cache | Redis (або APCu) | Web Trust TTL, ETag |
| CDN | Cloudflare | Безкоштовно для публічного API |
| DNS | Cloudflare | DDoS захист |
| Crawling | PHP CLI + cron | Простота, той самий стек |
| Snapshots | S3-compatible | Wasabi або Backblaze B2 |

### GitHub репозиторії

| Репо | Мова/формат | Ліцензія |
|------|-------------|---------|
| `pip-protocol/spec` | Markdown | CC0 1.0 |
| `pip-protocol/openpip-registry` | PHP 8.2 | MIT |
| `pip-protocol/pip-py` | Python 3.10+ | MIT |
| `pip-protocol/pip-js` | TypeScript | MIT |
| `pip-protocol/pip-php` | PHP 8.1+ | MIT |

---

<a name="8"></a>
## 8. Фазування запуску

### Фаза 0 — Landing + Spec (1-2 тижні)

```
□ Домен openpip.org зареєстровано
□ GitHub org pip-protocol створено
□ pip-protocol/spec репозиторій з v2.0.1 специфікацією
□ README.md з 30-секундним прикладом
□ vectors.json з канонічними тест-векторами
□ Лендінг (статичний HTML, без бекенду)
□ /spec сторінка (рендер spec з GitHub)
□ /docs/getting-started базова
```

**Результат:** Будь-хто може знайти протокол, прочитати spec, запустити тест-вектори.

---

### Фаза 1 — Core API (2-4 тижні)

```
□ GET /p/{pid} → Schema.org JSON-LD (з PForm БД)
□ GET /verify/{pid} → stateless, без БД
□ POST /register/ping → crawler queue
□ /verify playground на сайті
□ /p/{pid} публічна картка товару
□ PHP reference implementation (pip-php)
□ Python reference implementation (pip-py)
```

**Результат:** Перший PID живе на openpip.org. Ping працює.

---

### Фаза 2 — Trust + Search (1-2 місяці)

```
□ Web Trust Signal v1 (DNS + .well-known тільки)
□ Access Level автоматичне підвищення (DNS TXT → Level 2)
□ GET /search (повнотекст)
□ GET /p/{pid}/trust
□ /register wizard (WebCrypto у браузері)
□ DNS TXT checker (/verify режим 2)
□ ZOMBIE cleanup cron
□ Публічний місячний snapshot
```

**Результат:** Перший виробник самостійно реєструється через сайт.

---

### Фаза 3 — Open Standard (3-6 місяців)

```
□ openpip-registry Docker образ публічний
□ Перший незалежний PIP-сумісний сервер (не наш)
□ OpenAPI 3.0 специфікація
□ /docs повний (всі аудиторії)
□ EN переклад spec
□ Партнерство GS1 Ukraine (переговори)
□ Challenge mechanism (brand_owner change)
□ Deny Lists (публічний GitHub repo)
□ Web Trust v2 (crawling Schema.org web presence)
```

---

<a name="9"></a>
## 9. Критерії готовності (Definition of Done)

### Фаза 0 готова коли:
- [ ] `echo -n "3.14159265358979323846264338327950288" | sha256sum` → `db8dc559...` знаходиться у README
- [ ] vectors.json містить всі вектори з Appendix D
- [ ] Spec файл ідентичний PIP_Specification_v2.0.1.md
- [ ] GitHub репо публічне

### Фаза 1 готова коли:
- [ ] `curl https://openpip.org/p/2QMbLiwWmfnoLDHB` повертає валідний Schema.org JSON-LD
- [ ] `curl https://openpip.org/verify/2QMbLiwWmfnoLDHB?pubkey=3b6a27bc...&nonce=handmade-zucchini-red-2026` повертає `"valid": true`
- [ ] POST /register/ping з валідним фідом повертає `"status": "queued"`
- [ ] Python test suite (`python test_pip.py`) проходить всі вектори

### Фаза 2 готова коли:
- [ ] Виробник без технічних знань може пройти /register wizard і отримати PID
- [ ] DNS TXT `_pip.testdomain.com` автоматично підвищує Access Level до 2
- [ ] Web Trust Score оновлюється за TTL з розділу 16.4
- [ ] ZOMBIE PIDs видаляються через cron

---

*ТЗ v1.0 — 2026-06-12*  
*Базується на PIP Specification v2.0.1 + Critical Gap Analysis*
