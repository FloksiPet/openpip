# PIP — Сумісність з існуючими стандартами

**Якщо ви вже використовуєте X — ось як PIP з цим співіснує.**

> English version — [Jump to English](#english)

---

Найчастіше запитання від організацій: «Ми вже використовуємо Schema.org / GS1 / Google Merchant Center. Навіщо нам PIP і що міняти?»

Відповідь: **PIP не замінює ці стандарти. PIP додає те чого в них немає — ідентичність і власність.**

---

## Schema.org

### Що є в Schema.org
Формат опису товару: назва, ціна, зображення, відгуки, пропозиції. Структуровані дані які Google, Bing та інші читають для Rich Snippets.

### Чого немає в Schema.org
Ідентичності. `Product` в Schema.org — це структура даних без власника. Один і той самий товар може описуватись мільйоном різних `Product` записів на мільйоні сайтів — і жоден не є «справжнім».

### Як поєднується з PIP
PIP **побудований поверх Schema.org**. Публічний API PIP (`GET /p/{pid}`) повертає саме `Schema.org JSON-LD`. Ви додаєте два поля:

```json
{
  "@type": "Product",
  "name": "Глиняне горнятко",
  "pip:pid": "2QMbLiwWmfnoLDHB",
  "pip:pubkey": "base64url:O2onvM62..."
}
```

**Ваш існуючий Schema.org код не змінюється.** Ви просто додаєте `pip:pid` як додаткову властивість. Google продовжує читати всі інші поля як раніше.

### Міграційне зусилля: мінімальне
- Новий атрибут `pip:pid` у наявному JSON-LD: **1 рядок**
- Зміна `@context` для підтримки простору імен `pip:`: **1 рядок**

---

## GS1 / GTIN / Штрихкод

### Що є в GS1
Глобальна система ідентифікації товарів через штрихкоди. GTIN (Global Trade Item Number) — 8, 12, 13 або 14 цифр. Видається компаніям через GS1-членство. Обов'язковий для великих рітейлерів (Walmart, Carrefour тощо).

### Обмеження GS1
- Коштує від $150/рік (малий бізнес) до тисяч доларів
- Охоплює тільки компанії-члени GS1
- GTIN ідентифікує SKU, але не прив'язаний до конкретних даних виробника
- Немає верифікації що «сайт X дійсно є власником GTIN Y»

### Як поєднується з PIP
GS1/GTIN і PIP — **взаємодоповнюючі, не конкуруючі**.

```
GTIN = «цей товар існує у глобальній торгівлі»
PID  = «цей товар має верифікованого власника і підписані дані»
```

Якщо у вас є GTIN → він зберігається у `invariant.gtin` в PIP фіді. PID не замінює GTIN, а додає до нього: тепер до GTIN прив'язані підписані характеристики.

Якщо GTIN немає (малий бізнес, унікальні вироби) → PID дає ідентичність без потреби в GS1-членстві.

| | GS1/GTIN | PIP/PID |
|--|---------|---------|
| Вартість | $150–$10,000/рік | Безкоштовно |
| Хто може отримати | Компанії-члени GS1 | Будь-хто |
| Що підтверджує | Існування SKU | Власність + дані |
| Підпис власника | ❌ | ✅ Ed25519 |
| Децентралізований | ❌ | ✅ |
| Зворотня сумісність | — | GTIN зберігається в PIP |

---

## Google Merchant Center (GMC)

### Що є в GMC
Система завантаження товарних фідів для Google Shopping. Очікує конкретні атрибути: `id`, `title`, `price`, `availability`, `gtin`, `mpn`, `brand`.

### Проблема GMC без PIP
GMC читає ваш фід, але не знає чи ваші дані справжні. Два магазини можуть описувати один і той самий товар по-різному — Google не може вирішити що правда.

### Як поєднується з PIP
PIP-фід генерує дані в форматі сумісному з GMC. `pip:pid` використовується як `id` у GMC фіді — тоді різні продавці одного товару мають однаковий `item_group_id` і Google розуміє що це варіації одного.

```
GMC attribute → PIP source
id            → pip:pid
title         → localized.uk.name
brand         → invariant.brand_name
gtin          → invariant.gtin
mpn           → invariant.mpn
```

Для PIP-сумісних магазинів: автоматична генерація GMC фіду з PID без ручного заповнення.

---

## Amazon / великі маркетплейси

### ASIN і подібні
Amazon має ASIN, Rozetka має власні ID, Prom.ua має власні. Кожен маркетплейс — власна ізольована система. Перенести товар з одного маркетплейсу на інший = переписати все вручну.

### Як поєднується з PIP
PID — нейтральний ідентифікатор незалежний від будь-якого маркетплейсу. Виробник реєструє PID один раз → будь-який маркетплейс читає дані через `GET /p/{pid}` і заповнює свій каталог автоматично.

```
Виробник реєструє PID один раз
    ↓
Amazon читає /p/{pid} → заповнює ASIN-картку
Rozetka читає /p/{pid} → заповнює свою картку
Prom.ua читає /p/{pid} → заповнює свою картку
```

Кожен маркетплейс зберігає свій внутрішній ID. PID — спільний «корінь» що підтверджує достовірність даних.

---

## W3C Decentralized Identifiers (DID)

### Що є в DID
W3C DID — стандарт для децентралізованих ідентифікаторів. Форма: `did:method:specific-id`. Призначені переважно для ідентифікації осіб і організацій (self-sovereign identity).

### Схожість з PIP
- Обидва децентралізовані
- Обидва використовують криптографічні ключові пари
- Обидва дозволяють верифікацію без центральної системи

### Різниця
DID ідентифікує **суб'єктів** (людей, організації). PID ідентифікує **об'єкти** (товари). DID не має вбудованої концепції «фіду» з підписаними фізичними характеристиками.

### Шлях інтеграції
В Фазі 3 дорожньої карти розглядається подання `did:pip:{domain}:{pid}` як DID-метод у W3C. Це дасть PIP формальний статус у екосистемі W3C. Поки що це опційно — PIP працює без DID.

---

## OpenAPI / REST API стандарти

PIP API відповідає REST принципам. OpenAPI 3.0 специфікація знаходиться у `openapi/pip-api-v2.2.yaml`. Будь-який OpenAPI-сумісний клієнт може автоматично генерувати код для роботи з PIP.

---

## Таблиця швидкого порівняння

| Стандарт | PIP замінює? | PIP доповнює? | Міграційне зусилля |
|----------|------------|--------------|-------------------|
| Schema.org | ❌ | ✅ | 2 рядки JSON |
| GS1/GTIN | ❌ | ✅ | GTIN зберігається в PIP |
| Google Merchant Center | ❌ | ✅ | Автогенерація фіду |
| Amazon ASIN | ❌ | ✅ | PID як спільне джерело |
| ISBN (книги) | ❌ | ✅ | ISBN → invariant.isbn |
| VIN (авто) | ❌ | ✅ | VIN → invariant.vin |
| W3C DID | ❌ | ✅ (Фаза 3) | DID-метод опційно |
| EAN/UPC | ❌ | ✅ | → invariant.gtin |

**PIP не замінює жодного існуючого стандарту.** Він заповнює прогалину яку всі вони мають: верифіковану ідентичність товару з підписаними даними.

---

<a name="english"></a>

---

# PIP — Compatibility with Existing Standards (English)

**If you already use X — here's how PIP coexists with it.**

---

The most common question from organizations: "We already use Schema.org / GS1 / Google Merchant Center. Why do we need PIP and what changes?"

Answer: **PIP doesn't replace these standards. PIP adds what they're missing — identity and ownership.**

---

## Schema.org

### What Schema.org has
A product description format: name, price, images, reviews, offers. Structured data that Google, Bing, and others read for Rich Snippets.

### What Schema.org lacks
Identity. A `Product` in Schema.org is a data structure without an owner. The same physical product can be described by millions of different `Product` records on millions of websites — and none of them is "the real one."

### How it works with PIP
PIP is **built on top of Schema.org**. The PIP public API (`GET /p/{pid}`) returns Schema.org JSON-LD. You add two fields:

```json
{
  "@type": "Product",
  "name": "Handmade ceramic mug",
  "pip:pid": "2QMbLiwWmfnoLDHB",
  "pip:pubkey": "base64url:O2onvM62..."
}
```

**Your existing Schema.org code doesn't change.** You simply add `pip:pid` as an additional property. Google continues reading all other fields as before.

### Migration effort: minimal
- New `pip:pid` attribute in existing JSON-LD: **1 line**
- Update `@context` to support the `pip:` namespace: **1 line**

---

## GS1 / GTIN / Barcodes

### What GS1 has
A global product identification system through barcodes. GTIN (Global Trade Item Number) — 8, 12, 13, or 14 digits. Issued to companies through GS1 membership. Required by major retailers (Walmart, Carrefour, etc.).

### GS1 limitations
- Costs from $150/year (small business) to thousands of dollars
- Only covers GS1 member companies
- GTIN identifies a SKU but isn't linked to specific manufacturer data
- No verification that "website X actually owns GTIN Y"

### How it works with PIP
GS1/GTIN and PIP are **complementary, not competing**.

```
GTIN = "this product exists in global trade"
PID  = "this product has a verified owner and signed data"
```

If you have a GTIN → it's stored in `invariant.gtin` in the PIP feed. A PID doesn't replace a GTIN, it adds to it: now the GTIN is linked to signed specifications.

If you don't have a GTIN (small business, unique handmade goods) → a PID gives identity without needing GS1 membership.

| | GS1/GTIN | PIP/PID |
|--|---------|---------|
| Cost | $150–$10,000/year | Free |
| Who can get one | GS1 member companies | Anyone |
| What it proves | SKU existence | Ownership + data |
| Owner signature | ❌ | ✅ Ed25519 |
| Decentralized | ❌ | ✅ |
| Backwards compatible | — | GTIN stored in PIP |

---

## Google Merchant Center (GMC)

### What GMC has
A system for uploading product feeds to Google Shopping. Expects specific attributes: `id`, `title`, `price`, `availability`, `gtin`, `mpn`, `brand`.

### The GMC problem without PIP
GMC reads your feed, but doesn't know whether your data is accurate. Two stores can describe the same product differently — Google can't determine which is true.

### How it works with PIP
The PIP feed generates data in GMC-compatible format. `pip:pid` is used as the `id` in the GMC feed — then different sellers of the same product share an `item_group_id` and Google understands they're variations of the same thing.

```
GMC attribute → PIP source
id            → pip:pid
title         → localized.en.name
brand         → invariant.brand_name
gtin          → invariant.gtin
mpn           → invariant.mpn
```

For PIP-compatible stores: automatic GMC feed generation from PIDs without manual data entry.

---

## Amazon / major marketplaces

### ASINs and similar
Amazon has ASINs, other marketplaces have their own IDs. Each marketplace is an isolated island. Moving a product from one to another means rewriting everything manually.

### How it works with PIP
A PID is a neutral identifier independent of any marketplace. The manufacturer registers a PID once → any marketplace reads the data through `GET /p/{pid}` and populates its catalog automatically.

```
Manufacturer registers PID once
    ↓
Amazon reads /p/{pid} → populates ASIN listing
Marketplace B reads /p/{pid} → populates its listing
Marketplace C reads /p/{pid} → populates its listing
```

Each marketplace keeps its own internal ID. The PID is the shared "root" that verifies data accuracy.

---

## W3C Decentralized Identifiers (DID)

### What DID has
W3C DID is a standard for decentralized identifiers. Form: `did:method:specific-id`. Primarily designed to identify persons and organizations (self-sovereign identity).

### Similarity to PIP
- Both are decentralized
- Both use cryptographic key pairs
- Both allow verification without a central system

### Difference
DIDs identify **subjects** (people, organizations). PIDs identify **objects** (products). DID has no built-in concept of a "feed" with signed physical specifications.

### Integration path
In Roadmap Phase 3, submitting `did:pip:{domain}:{pid}` as a DID method to W3C is being considered. This would give PIP formal status in the W3C ecosystem. For now this is optional — PIP works without DID.

---

## Quick comparison table

| Standard | PIP replaces? | PIP complements? | Migration effort |
|----------|--------------|-----------------|-----------------|
| Schema.org | ❌ | ✅ | 2 lines of JSON |
| GS1/GTIN | ❌ | ✅ | GTIN stored in PIP |
| Google Merchant Center | ❌ | ✅ | Auto-generate feed |
| Amazon ASIN | ❌ | ✅ | PID as shared source |
| ISBN (books) | ❌ | ✅ | ISBN → invariant.isbn |
| VIN (vehicles) | ❌ | ✅ | VIN → invariant.vin |
| W3C DID | ❌ | ✅ (Phase 3) | DID method optional |
| EAN/UPC | ❌ | ✅ | → invariant.gtin |

**PIP doesn't replace any existing standard.** It fills the gap they all share: verified product identity with signed data.

---

*PIP Specification v2.2 — Open Protocol — openpip.org*
