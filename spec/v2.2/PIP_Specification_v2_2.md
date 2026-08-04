# Product Identity Protocol (PIP) v2.2
### Канонічна специфікація

**Домен:** openpip.org  
**Автор / Редактор:** Стрижко Євген Миколайович (Yevhen M. Stryzhko)  
**Статус:** Канонічний документ. Специфікація є коренем, не сервер.  
**Версія:** 2.2 — Voluntary Transfer, Lifecycle States, Feed Structure  
**Попередня версія:** 2.1 (2026-06-12), 2.0.1 (2026-06-12), 2.0 (2026-06-12), 1.2 (2026-06-11)  
**Дата:** 2026-06-12  
**Ліцензія:** Open Protocol

### Changelog v2.1 → v2.2

```
[ADD] Розділ 31: Voluntary Ownership Transfer (TransferOffer / TransferAccept)
[ADD] Розділ 32: PID Lifecycle States (draft / active / deprecated / archived)
[ADD] Розділ 33: Feed File Structure — one feed per owner, index.json
[ADD] Розділ 34: Feed Discovery без ping (/.well-known/pip/index.json)
[ADD] Розділ 22.z: /search — формат відповіді
[ADD] Розділ 22.w: Snapshot format (.json.gz місячний дамп)
[ADD] I-044: /verify — rate limit (stateless але не безлімітний)
[ADD] I-045: Fork detection — два фіди з однаковим seq від одного ключа
[ADD] I-046: Dealer notification при transfer (Atom feed event)
[UPD] Розділ 22: /search endpoint — повний опис response
```

### Changelog v2.0.1 → v2.1

```
[FIX]  I-036: pubkey encoding — явна конверсія base64url→bytes→hex перед хешуванням
[ADD]  Розділ 22.x: Стандартний формат помилок API (7 кодів + таблиця)
[ADD]  Розділ 22.y: POST /register/ping — bootstrap endpoint для self-hosted фідів
[ADD]  Розділ 24.5: Decentralized Deny Lists (відкритий GitHub реєстр)
[ADD]  Розділ 25.x: Variant/ProductGroup — повна семантична модель ієрархії
[ADD]  Розділ 29: Challenge Mechanism — передача brand_owner_id (3-кроковий процес)
[ADD]  Розділ 30: KeyRotation Procedure — повний алгоритм з fallback для втраченого ключа
[UPD]  I-024: KeyRotation розширено до повної процедури з SLA і endpoint
[UPD]  /verify endpoint: явне підтвердження автодетекції формату pubkey
[CLOSE] OPEN-1: ваги Web Trust залишаються 1.0-alpha, але процес калібрування визначено
[CLOSE] OPEN-2: namespace для self-hosted PIDs зафіксовано як URL-based
[CLOSE] OPEN-3: feed_hash у D.4 обчислений першою реалізацією і зафіксований
```

### Changelog v2.0 → v2.0.1

```
[FIX]  protocol_id додано як поле підписаного payload (сумісність з README test vectors)
[FIX]  Підписаний payload: уніфіковано іменування полів (pip: префікс скрізь)
[FIX]  I-019 уточнено: protocol_id = "pip/1.0/" + SHA256(π_string)[:8]
[ADD]  I-034: GDPR — конкретний список PII що MUST NOT бути в підписаному payload
[ADD]  Web Trust TTL значення зафіксовано як конкретні числа
[ADD]  Dealer key: рішення зафіксовано (окрема пара рекомендована, не обов'язкова)
[ADD]  Appendix D: Reconciled test vectors (pip_2_0 + README.md)
```

Ключові слова MUST, SHOULD, MAY інтерпретуються відповідно до RFC 2119.

---

## Зміст

1. [Філософія і мета](#1)
2. [Принципи протоколу: BitTorrent + DNS](#2)
3. [Ядро протоколу](#3)
4. [PID — генерація і верифікація](#4)
5. [Формат даних](#5)
6. [Schema.org Mapping](#6)
7. [Google Merchant Center сумісність](#7)
8. [Модель власності: три ролі](#8)
9. [Модель Виробник → Дилер](#9)
10. [Dealer Listing — формальна схема](#10)
11. [Алгоритм пріоритету джерела](#11)
12. [Версифікація і diff](#12)
13. [Система сповіщень](#13)
14. [Підписка дилера](#14)
15. [Локалізація](#15)
16. [Web Trust Signal](#16)
17. [Access Level — права в реєстрі](#17)
18. [Захист брендів через DNS TXT](#18)
19. [LPN і трекінг посилок](#19)
20. [Реєстр перевізників](#20)
21. [Децентралізація](#21)
22. [Публічний API](#22)
    - [22.z /search — формат відповіді](#22z)
    - [22.w Snapshot Format](#22w)
23. [Криптографічний підпис фіду](#23)
24. [Захист від спаму](#24)
25. [Ієрархія SKU / артикулів та варіанти](#25)
26. [Architecture Decision Records](#26)
27. [Інваріанти системи](#27)
28. [Дорожня карта](#28)
29. [Challenge Mechanism](#29)
30. [KeyRotation Procedure](#30)
    - [NFT-аналогія (передмова до передачі власності)](#nft)
31. [Voluntary Ownership Transfer](#31)
32. [PID Lifecycle States](#32)
33. [Feed File Structure](#33)
34. [Feed Discovery](#34)
35. [Додаток A: Тест-вектори](#A)
36. [Додаток B: SQL схема](#B)
37. [Додаток C: Field Registry](#C)
38. [Додаток D: Reconciled Test Vectors](#D)
39. [Додаток E: Тест-вектори нових розділів](#E)

---

<a name="1"></a>
## 1. Філософія і мета

### Корінь — специфікація, не сервер

Попередні версії PIP мали одне фундаментальне слабке місце: довіра залежала від центрального адміністратора. Адміністратор призначав Trust Score, верифікував бренди, вирішував конфлікти. Якщо адміністратор — ворог або сервіс закрився — система ламається.

**PIP v2.0 усуває цю залежність.** Корінь протоколу — публічна константа виведена з π. Корінь не на сервері. Корінь у специфікації.

```
Стара модель:  довіра ← центральний адміністратор
Нова модель:   довіра ← математика + мережева присутність
```

### Три принципи нової моделі

**Принцип 1: Математична верифікація.** PID виводиться з публічного ключа виробника через π-константу. Будь-хто може перевірити законність PID без звернення до будь-якого сервера.

**Принцип 2: Мережева довіра.** Web Trust обчислюється з публічних сигналів (DNS, веб-присутність). Не зберігається числом. Не призначається адміністратором. Визначається ринком.

**Принцип 3: Дані децентралізовані.** Підписаний фід є самодостатнім документом. Він валідний незалежно від того де зберігається — на сервері виробника, GitHub Pages, IPFS або у дзеркалі.

### Головна ідея залишається

Товар перестає бути записом у магазині і стає **незалежною цифровою сутністю** зі стабільним ідентифікатором, підписаними даними і відкритим доступом — поверх Schema.org.

PIP додає до Schema.org:
- поле `pip:pid` — стабільний ідентифікатор
- поле `pip:pubkey` — власник (той хто має privkey)
- поле `pip:signature` — Ed25519 підпис фіду
- алгоритм верифікації — незалежний від центральної системи

---

<a name="2"></a>
## 2. Принципи протоколу: BitTorrent + DNS

### 2.1 BitTorrent-компонент (дані)

| BitTorrent | PIP |
|------------|-----|
| `.torrent` файл містить `infohash` | підписаний фід містить `pip:pid` |
| `infohash = SHA1(torrent metadata)` | `pid = Base58(SHA256(PIP_CONSTANT + pubkey + nonce))[:16]` |
| Верифікація без трекера | `verify(pid, pubkey, nonce)` без опенпіп.org |
| Seeder може бути будь-хто | фід може хоститися де завгодно |
| Підпис = вміст сам верифікує себе | Ed25519 підпис самодостатній |
| DHT — децентралізований пошук | Web Trust Signal — децентралізований рейтинг |

**Ключова властивість:** підписаний фід валідний незалежно де лежить. openpip.org — зручний індекс, не авторитет.

### 2.2 DNS-компонент (ідентичність)

| DNS | PIP |
|-----|-----|
| Корінь — 13 root-серверів ICANN | Корінь — π-константа в специфікації |
| `apple.com` глобально унікальний | `AB82KD91XQ2Wp7Hk` унікальний математично |
| Реєстратори видають домени | openpip.org — перший індекс PIDs |
| DNSSEC — криптографічне підтвердження | Ed25519 підпис фіду |
| `dig TXT _domainkey.domain` (DKIM) | `dig TXT _pip.domain` (PIP) |
| TTL кешування | Web Trust Signal кешується з TTL |
| Subdomain delegation | namespace: `openpip.org/p/{pid}` |

**Ключова різниця від DNS:** в DNS корінь = 13 фізичних серверів. В PIP корінь = константа в документі. Якщо openpip.org зникає — специфікація залишається, і будь-хто може підняти новий індекс.

### 2.3 Де BitTorrent і DNS не працюють — і як PIP вирішує

**Проблема BitTorrent:** немає привʼязки файлу до авторства. Будь-хто може сідати будь-який торрент.

**PIP вирішує:** privkey = єдиний доказ власності. `pip:pubkey` публічно відомий. Підпис перевіряється. Підробити без privkey неможливо.

**Проблема DNS:** зміна змісту сайту не відображається в домені. Phishing site може мати легітимний домен.

**PIP вирішує:** hash chain. Кожен фід містить `pip:prev_hash` — посилання на попередній. Прихована зміна минулих версій виявляється автоматично.

---

<a name="3"></a>
## 3. Ядро протоколу

Мінімальне незмінне ядро:

```
PIP_CONSTANT = "3.14159265358979323846264338327950288"   # число π як ASCII-рядок; у SHA-256 входить саме воно (див. §4.1)

PID    — ідентифікатор товару, виведений з pubkey
VID    — версія фізичних характеристик (ціле число, зростає)
LPN    — ідентифікатор фізичної одиниці {CARRIER}-{WAYBILL}
Event  — незмінна подія в часі (тільки INSERT)
```

### Чотири правила протоколу

```
1. Виробник генерує Ed25519 ключову пару і виводить PID з pubkey + nonce
2. Дилер підписується на поля які хоче синхронізувати
3. Система вирішує пріоритет джерела автоматично
4. Кожен фід верифікується: verify(pid, pubkey, nonce) + Ed25519.verify(sig)
```

### Field Registry — стандартизовані назви полів

Виробник MUST вибирати з реєстру, не вигадувати свої назви для стандартних полів.

| Поле | Тип | Одиниця | Schema.org |
|------|-----|---------|------------|
| `weight_g` | INT | грами | `weight.unitCode: "GRM"` |
| `length_mm` | SMALLINT | мм | `depth.unitCode: "MMT"` |
| `width_mm` | SMALLINT | мм | `width.unitCode: "MMT"` |
| `height_mm` | SMALLINT | мм | `height.unitCode: "MMT"` |
| `gtin` | CHAR(14) | — | `gtin` / `gtin13` / `gtin14` |
| `hs_code` | VARCHAR(10) | — | `additionalProperty[hs_code]` |
| `mpn` | VARCHAR(64) | — | `mpn` |
| `country_of_origin` | CHAR(2) | ISO 3166-1 | `countryOfOrigin.name` |
| `battery_capacity` | INT | mAh | `additionalProperty[battery_capacity]` + `unitText "mAh"` |
| `color` | VARCHAR(32) | canonical | `color` |
| `material` | VARCHAR(64) | canonical | `material` |
| `voltage` | DECIMAL(5,2) | В | `additionalProperty[voltage_v]` |
| `power_w` | DECIMAL(7,2) | Вт | `additionalProperty[power_w]` |
| `frequency_band` | VARCHAR(32) | — | `additionalProperty[frequency_band]` |
| `release_date` | DATE | — | `releaseDate` |
| `parent_pid` | CHAR(16) | — | `isVariantOf.productID` |
| `brand` | VARCHAR(120) | — | `brand` (Brand) |
| `size` | VARCHAR(32) | canonical | `size` |
| `pattern` | VARCHAR(48) | — | `pattern` |
| `age_group` | VARCHAR(16) | newborn/infant/toddler/kids/adult | `audience.suggestedAge` |
| `gender` | VARCHAR(8) | male/female/unisex | `audience.suggestedGender` |
| `country_of_assembly` | CHAR(2) | ISO 3166-1 | `countryOfAssembly` |
| `suggested_price` | DECIMAL(12,2) | — | `offers.priceSpecification` (MSRP) |
| `price_currency` | CHAR(3) | ISO 4217 | `offers.priceCurrency` |
| `energy_class` | VARCHAR(8) | A–G | `hasEnergyConsumptionDetails` |
| `certifications` | JSON | масив | `hasCertification` (Certification) |

---

<a name="4"></a>
## 4. PID — генерація і верифікація

### 4.1 PIP_CONSTANT

```
PIP_CONSTANT = "3.14159265358979323846264338327950288"
```

**Що саме хешується.** `PIP_CONSTANT` — це десятковий запис числа **π = 3.14159265358979323846264338327950288** (35 знаків після коми) як звичайний ASCII-рядок. У SHA-256 входить **саме цей рядок числа і нічого більше** — ані гліф `π`, ані підпис «π=», ані будь-який префікс. Позначку «π =» специфікація наводить **виключно як людське пояснення** (показати, що це загальновідома світова константа π, а не випадкове число); у хешування вона НЕ входить.

Оскільки в хеш іде чистий ASCII (лише цифри й крапка), розбіжностей між реалізаціями через кодування бути не може. Канонічні байти рядка (37 шт., UTF-8 = ASCII):
```
33 2e 31 34 31 35 39 32 36 35 33 35 38 39 37 39 33 32 33 38 34 36 32 36 34 33 33 38 33 32 37 39 35 30 32 38 38
```

Те, що це саме π — доводить відсутність прихованого бекдору: будь-хто впізнає число й перевірить незалежно. Прецедент: SHA-256 initial values використовують дробові частини квадратних коренів перших 8 простих чисел — той самий принцип «nothing-up-my-sleeve».

### 4.2 Генерація PID

```
Крок 1: Виробник генерує Ed25519 ключову пару
        privkey = random(32 bytes)        ← ніколи не залишає виробника
        pubkey  = Ed25519.publicKey(privkey)

Крок 2: Для кожного товару — унікальний nonce
        product_nonce = будь-який унікальний рядок
        Приклади: "product:001", "zucchini-red-2026", UUID, timestamp

Крок 3: PID виводиться детерміновано
        payload = PIP_CONSTANT + pubkey_hex + product_nonce
        pid = Base58( SHA256(payload) )[0:16]
```

**⚠️ Кодування pubkey — критично для сумісності:**

```
Зберігається у фіді:   pip:pubkey = "base64url:O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik"
Використовується у формулі: pubkey_hex = "3b6a27bcceb6a42d62a3a8d02a6f0d73..."

Обов'язкова конверсія перед обчисленням PID:
  base64url → bytes (32 bytes Ed25519 raw public key)
  bytes     → hex string (lowercase, 64 символи)

Реалізація (Python):
  import base64
  pubkey_bytes = base64.urlsafe_b64decode(pubkey_base64url + "=")   # 43→44, доповнити до кратного 4
  pubkey_hex   = pubkey_bytes.hex()

Реалізація (JavaScript):
  const bytes     = Buffer.from(pubkeyBase64url, 'base64url');
  const pubkeyHex = bytes.toString('hex');
```

Приклад:
```
base64url: O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik
hex:       3b6a27bcceb6a42d62a3a8d02a6f0d73653215771de243a63ac048a18b59da29
```

```python
PIP_CONSTANT = "3.14159265358979323846264338327950288"

def derive_pid(pubkey_hex: str, product_nonce: str) -> str:
    payload = PIP_CONSTANT + pubkey_hex + product_nonce
    h = hashlib.sha256(payload.encode('utf-8')).digest()
    return base58_encode(h)[:16]

def derive_pid_from_base64url(pubkey_b64: str, product_nonce: str) -> str:
    """Зручна обгортка — приймає base64url pubkey напряму."""
    pubkey_hex = base64.urlsafe_b64decode(pubkey_b64 + "=")   # 43→44 симв., доповнити до кратного 4.hex()
    return derive_pid(pubkey_hex, product_nonce)
```

### 4.3 Алгебраїчна гарантія унікальності

PID = перші **16** символів Base58 від SHA-256 → простір **58¹⁶ ≈ 1.64 × 10²⁸** (≈ 93.7 біт).

```
Колізія двох PID вимагає збігу перших 16 Base58-символів:
  Base58(SHA256(CONSTANT+pubkey₁+nonce₁))[:16] == Base58(...pubkey₂+nonce₂)[:16]

Ймовірність для будь-якої конкретної пари:
  P(пара) = 1 / 58¹⁶ ≈ 6.1 × 10⁻²⁹

Birthday-оцінка (очікувана к-ть колізій ≈ n² / (2 · 58¹⁶)):
  n = 10⁹  (млрд PID):     ≈ 3.1 × 10⁻¹¹   (практично ніколи)
  n = 10¹¹ (100 млрд):      ≈ 3.1 × 10⁻⁷    (поріг помітності)
  n = 1.5 × 10¹⁴:           ≈ 50 %          (birthday-межа)
```

**Стеля й namespace.** У межах одного індексу PID статистично унікальний до ~10¹¹ товарів
(P < 10⁻⁶) — більше за всі товарні моделі світу сьогодні. Глобально стеля знімається
namespace (§21.5): повний PID = `{domain}/{pid}`, тож кожен власник домену має власний
93.7-бітний простір. За (вкрай малоймовірної) колізії в межах індексу реєстратор просить
інший `product_nonce` — інший nonce детерміновано дає інший PID.

**Чому саме 16 символів.** Узгоджено з класом фізичних носіїв (RFID/NFC EPC — 96 біт):
PID органічно записується на чипи, QR і у БД, лишаючись компактним для маркування.

Математична гарантія без центральної реєстрації.

### 4.4 Алгоритм верифікації PID

```
verify(pid, pubkey_hex, product_nonce):
    expected = Base58(SHA256(PIP_CONSTANT + pubkey_hex + product_nonce))[0:16]
    return expected === pid

Результат:
  TRUE  → PID законний, виробник може підписувати фіди
  FALSE → PID не відповідає протоколу → ігнорується індексом
```

Верифікація не потребує інтернету. Будь-хто перевіряє локально.

### 4.5 Зворотна сумісність (Legacy PIDs)

PIDs згенеровані за UUIDv7 алгоритмом (v1.x) залишаються валідними як **legacy PIDs**. Вони:
- Мають поле `pip:pid_version: "legacy"` замість `pip:product_nonce`
- Не проходять `verify(pid, pubkey, nonce)` алгоритм
- Залишаються в індексі але без математичної верифікації
- Отримують Web Trust Signal нижчий ваговий коефіцієнт (≤ 0.7 відносно v2 PIDs)

Міграція legacy → v2: виробник перереєструє PID з тим самим pubkey і новим product_nonce. Старий PID отримує `pip:superseded_by: {new_pid}`.

### 4.6 Base58-алфавіт

```
123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz
(виключено: 0, O, I, l — символи що плутаються при читанні)
```

### 4.7 Multiple PIDs per producer

Один виробник, N товарів: одна ключова пара + N різних nonces.

```python
my_products = [
    {"nonce": "product:001", "name": "Червоний кабачок"},
    {"nonce": "product:002", "name": "Синя ваза"},
    {"nonce": "product:003", "name": "Зелена миска"},
]
for p in my_products:
    p["pid"] = derive_pid(pubkey_hex, p["nonce"])
# Один privkey підписує всі три фіди
```

---

<a name="5"></a>
## 5. Формат даних

### 5.1 Два формати — одне джерело

```
Внутрішній формат (БД + підпис):  invariant / localized структура
Публічний API (/p/{pid}):          Schema.org JSON-LD
```

Це не два різних документи. Публічний API генерується з внутрішнього формату через трансляцію (розділ 6).

### 5.2 Внутрішній формат (для підпису і зберігання)

```json
{
  "pip:pid":           "2QMbLiwWmfnoLDHB",
  "pip:pubkey":        "base64url:O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik",
  "pip:product_nonce": "handmade-zucchini-red-2026",
  "pip:seq":           1,
  "pip:prev_hash":     "sha256:0000000000000000000000000000000000000000000000000000000000000000",
  "pip:signature":     "base64url:...",
  "pip:signed_at":     "2026-06-12T10:00:00Z",
  "pip:feed_url":      "https://maria-studio.ua/.well-known/pip/2QMbLiwWmfnoLDHB.json",

  "registered_by":     "maria_studio",
  "manufacturer_id":   "maria_studio",
  "brand_owner_id":    "maria-studio.ua",

  "invariant": {
    "weight_g":          180,
    "length_mm":         120,
    "width_mm":          80,
    "height_mm":         80,
    "color":             "RED",
    "material":          "CERAMIC",
    "country_of_origin": "UA",
    "mpn":               "ZUC-RED-001"
  },

  "localized": {
    "uk": {
      "name":        "Глиняний кабачок",
      "description": "Ручна робота, унікальний виріб, майстриня Марія",
      "inLanguage":  "uk",
      "source":      "manufacturer"
    }
  },

  "commerce": {
    "suggested_price": 350,
    "price_currency":  "UAH"
  }
}
```

> **Три підписані об'єкти даних:** `invariant` (фізична правда, незмінна — VID),
> `localized` (текст за мовою, оновлюваний), `commerce` (MSRP-орієнтир, оновлюваний).
> Усі троє входять у `signing_payload` (§23.3); оновлення `localized`/`commerce` — новий
> `pip:seq` без зміни VID. Ціна/наявність ПРОДАЖУ тут не зберігаються (вони в dealer `offers`).

### 5.3 Публічний API формат (Schema.org JSON-LD)

Генерується автоматично з внутрішнього формату. MUST відповідати Schema.org.

```json
{
  "@context": ["https://schema.org", {"pip": "https://openpip.org/ns#"}],
  "@type":    "Product",
  "@id":      "https://openpip.org/p/2QMbLiwWmfnoLDHB",

  "name":        "Глиняний кабачок",
  "description": "Ручна робота, унікальний виріб, майстриня Марія",
  "image":       ["https://maria-studio.ua/img/zuc-red.jpg"],

  "brand":        { "@type": "Brand",        "name": "Майстерня Марії" },
  "manufacturer": { "@type": "Organization", "name": "maria_studio" },

  "weight": { "@type": "QuantitativeValue", "value": 180, "unitCode": "GRM" },
  "depth":  { "@type": "QuantitativeValue", "value": 120, "unitCode": "MMT" },
  "width":  { "@type": "QuantitativeValue", "value": 80,  "unitCode": "MMT" },
  "height": { "@type": "QuantitativeValue", "value": 80,  "unitCode": "MMT" },

  "color":    "RED",
  "material": "CERAMIC",
  "mpn":      "ZUC-RED-001",
  "countryOfOrigin": { "@type": "Country", "name": "UA" },

  "additionalProperty": [
    { "@type": "PropertyValue", "name": "hs_code", "value": "6913100000" }
  ],

  "pip:pid":          "2QMbLiwWmfnoLDHB",
  "pip:pubkey":       "base64url:O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik",
  "pip:product_nonce":"handmade-zucchini-red-2026",
  "pip:seq":           1,
  "pip:web_trust":     null,
  "pip:feed_url":     "https://maria-studio.ua/.well-known/pip/2QMbLiwWmfnoLDHB.json",
  "pip:registered_at":"2026-01-10T12:00:00Z",
  "pip:canonical":     true
}
```

---

<a name="6"></a>
## 6. Schema.org Mapping

### 6.1 Обов'язкова таблиця трансляції (Field Registry → Schema.org)

Публічний API MUST транслювати всі поля. Внутрішні назви MUST NOT з'являтися в публічній відповіді.

| PIP Field Registry | Schema.org Property | Тип | unitCode |
|---------------------|---------------------|-----|---------|
| `weight_g` | `Product.weight.value` | QuantitativeValue | `GRM` |
| `length_mm` | `Product.depth.value` | QuantitativeValue | `MMT` |
| `width_mm` | `Product.width.value` | QuantitativeValue | `MMT` |
| `height_mm` | `Product.height.value` | QuantitativeValue | `MMT` |
| `gtin` (14 цифр) | `Product.gtin14` | Text | — |
| `gtin` (13 цифр) | `Product.gtin13` | Text | — |
| `gtin` (12 цифр) | `Product.gtin12` | Text | — |
| `gtin` (8 цифр) | `Product.gtin8` | Text | — |
| `mpn` | `Product.mpn` | Text | — |
| `color` | `Product.color` | Text | — |
| `material` | `Product.material` | Text | — |
| `country_of_origin` | `Product.countryOfOrigin.name` | Country | ISO 3166-1 |
| `release_date` | `Product.releaseDate` | Date | ISO 8601 |
| `parent_pid` | `Product.isVariantOf.productID` | ProductGroup | — |
| `hs_code` | `additionalProperty[name=hs_code]` | PropertyValue | — |
| `battery_capacity` | `additionalProperty[name=battery_capacity]` | PropertyValue | — (`unitText "mAh"`) |
| `voltage` | `additionalProperty[name=voltage_v]` | PropertyValue | `VLT` |
| `power_w` | `additionalProperty[name=power_w]` | PropertyValue | `WTT` |
| `frequency_band` | `additionalProperty[name=frequency_band]` | PropertyValue | — |
| `brand` | `Product.brand` | Brand | — |
| `size` | `Product.size` | SizeSpecification / Text | — |
| `pattern` | `Product.pattern` | Text | — |
| `age_group` | `Product.audience` (PeopleAudience.suggestedAge) | Audience | — |
| `gender` | `Product.audience` (PeopleAudience.suggestedGender) | Audience | — |
| `country_of_assembly` | `Product.countryOfAssembly` | Text | ISO 3166-1 |
| `suggested_price` | `offers.priceSpecification` → `UnitPriceSpecification.priceType` = `https://schema.org/MSRP` | Offer | ISO 4217 |
| `energy_class` | `Product.hasEnergyConsumptionDetails` | EnergyConsumptionDetails | — |
| `certifications` | `Product.hasCertification` | Certification | — |

**Одиниці (`unitCode`).** Значення `unitCode` — це коди **UN/CEFACT Recommendation 20**:
`GRM` (грам), `KGM` (кілограм), `MMT` (міліметр), `VLT` (вольт), `WTT` (ват). Для
міліампер-години (mAh) стандартного 3-літерного коду немає → використовується
`unitText: "mAh"` (Schema.org дозволяє `unitText` як альтернативу `unitCode`).

**Чому `length_mm → depth`.** Schema.org `Product` має `width`, `height`, `depth`, але НЕ
має властивості `length`. Третій лінійний вимір канонічно мапиться на `depth`.

**`countryOfOrigin`.** Значення — ISO 3166-1 alpha-2 (як очікує Google Merchant Center),
напр. `{"@type":"Country","name":"UA"}`.

### 6.2 PIP-розширення (поля без Schema.org еквівалента)

Ці поля MUST мати префікс `pip:`:

| PIP Extension | Значення |
|---------------|---------|
| `pip:pid` | PID товару |
| `pip:pubkey` | Base64url публічний ключ власника |
| `pip:product_nonce` | Nonce для верифікації PID |
| `pip:seq` | Номер публікації фіду |
| `pip:web_trust` | Обчислений Web Trust Score (null якщо не кешований) |
| `pip:feed_url` | URL підписаного фіду |
| `pip:registered_at` | Дата першої реєстрації |
| `pip:canonical` | Чи є цей PID canonical для даного товару |
| `pip:pid_version` | `"v2"` або `"legacy"` |
| `pip:anchor_domain` | Домен, чий DNS ручається за ключ підпису — **лише коли `brand_owner_id` доменом НЕ є** (§8.2). Ті самі обмеження, що й для доменної форми `brand_owner_id` (lowercase ASCII, RFC 1123, A-label). MAY бути масивом. **Підписується** — не входить у `SIGNING_EXCLUDED` (§23.3). Правила — I-054…I-056, перевірка — §18.3 |

### 6.3 Dealer additions (в Offer)

Ціна і наявність від дилера MUST йти в `offers`, не в Product:

```json
"offers": {
  "@type":           "Offer",
  "price":           350,
  "priceCurrency":   "UAH",
  "availability":    "https://schema.org/InStock",
  "itemCondition":   "https://schema.org/NewCondition",
  "url":             "https://shop.ua/catalog/zuc-red",
  "seller": {
    "@type": "Organization",
    "name":  "MyShop"
  }
}
```

**PID NEVER містить ЦІНУ ПРОДАЖУ або наявність.** Ці дані завжди в dealer listing.
Єдиний виняток — *рекомендована* ціна виробника (MSRP), див. §6.4.

### 6.4 Рекомендована ціна виробника (MSRP)

Виробник MAY опублікувати **рекомендовану** роздрібну ціну у своєму підписаному фіді —
в окремому об'єкті **`commerce`** (сиблінг `invariant`/`localized`):

```json
"commerce": {
  "suggested_price": 350,
  "price_currency":  "UAH"
}
```

- **`commerce` ПІДПИСУЄТЬСЯ** (входить у `signing_payload`, §23.3) → цілісність MSRP гарантована.
- **АЛЕ це НЕ `invariant`.** Ціну виробник оновлює штатно — новим `pip:seq` (той самий `pip:vid`).
  `invariant` змінювати НЕ можна (§9.2, §12 — це новий VID); `commerce` оновлюється вільно, як і
  `localized`. Тобто «підписане» ≠ «незмінне»: підпис гарантує авторство й цілісність версії,
  а не заборону оновлень.
- **Це орієнтир, не зобов'язання.** Фактична ціна продажу — завжди `offers.price` дилера (§6.3).
  Дилер MAY успадкувати MSRP і застосувати коефіцієнт (`offers.price = suggested_price × k`) або
  встановити власну. Особливі домовленості (опт, знижки) — приватна логіка дилера, поза протоколом.

Schema.org-мапінг (`priceType` = MSRP — канонічний член `PriceTypeEnumeration`):
```json
"offers": {
  "@type": "Offer",
  "priceSpecification": {
    "@type": "UnitPriceSpecification",
    "priceType": "https://schema.org/MSRP",
    "price": 350,
    "priceCurrency": "UAH"
  }
}
```

### 6.5 Сертифікати (`hasCertification`)

Виробник MAY додати сертифікати (CE, RoHS, ISO, енергоклас, органік) у масив `certifications`,
що мапиться на Schema.org `Product.hasCertification` → `Certification`:
```json
"hasCertification": {
  "@type": "Certification",
  "name": "EU Energy Label",
  "issuedBy": { "@type": "Organization", "name": "European Commission" },
  "certificationStatus": "https://schema.org/CertificationActive",
  "certificationIdentification": "1779994",
  "certificationRating": { "@type": "Rating", "ratingValue": "A", "bestRating": "A", "worstRating": "G" },
  "validFrom": "2026-01-01",
  "expires": "2031-01-01"
}
```

### 6.6 Розширюваність — нові поля без зміни ядра

**Гарантія незмінності ядра.** PID, `pip:signature` і `feed_hash` обчислюються над
`canonical_json(signing_payload)` *будь-якої структури* і НЕ залежать від набору полів. Тому
додавання нових полів ніколи не ламає ядро протоколу й не змінює його версію.

Три рівні полів:
1. **Field Registry (§3)** — стандартні поля з канонічним Schema.org-мапінгом. Нове стандартне
   поле = мінорна версія реєстру (не протоколу).
2. **`additionalProperty`** (Schema.org `PropertyValue`) — будь-яке нестандартне / регуляторне /
   майбутнє поле. MUST мати `propertyID` (URI на визначення) для однозначності:
   ```json
   "additionalProperty": [{
     "@type": "PropertyValue",
     "propertyID": "https://eur-lex.europa.eu/espr#repairability_index",
     "name": "repairability_index",
     "value": 8.2,
     "maxValue": 10
   }]
   ```
3. **ЄС Digital Product Passport (DPP / ESPR).** Поля `repairability_index`, `recyclability`,
   `carbon_footprint`, `material_composition` тощо публікуються через `additionalProperty` з
   `propertyID` на офіційне визначення, або (де є вимірювана величина) через `hasMeasurement`;
   сертифікати відповідності — через `hasCertification` (§6.5). Так PIP лишається сумісним із
   чинними й майбутніми регуляторними вимогами **без зміни ядра**.

---

<a name="7"></a>
## 7. Google Merchant Center сумісність

### 7.1 Обов'язкові поля GMC (через Schema.org)

| GMC Attribute | Schema.org | PIP Source |
|---------------|-----------|------------|
| `id` | `productID` або `pip:pid` | PID |
| `title` | `name` | `localized.{lang}.name` |
| `description` | `description` | `localized.{lang}.description` |
| `link` | `offers.url` | dealer listing |
| `image_link` | `image[0]` | `localized.{lang}.images[0]` |
| `price` | `offers.price + priceCurrency` | dealer listing |
| `availability` | `offers.availability` | dealer listing |
| `condition` | `offers.itemCondition` | dealer listing |
| `brand` | `brand.name` | `invariant.brand_name` |
| `gtin` | `gtin` / `gtin13` / `gtin14` | `invariant.gtin` |
| `mpn` | `mpn` | `invariant.mpn` |

### 7.2 Рекомендовані поля GMC

| GMC Attribute | Schema.org | Примітка |
|---------------|-----------|---------|
| `product_type` | `category` | `localized.{lang}.category` |
| `shipping` | `offers.shippingDetails` | dealer додає |
| `return_policy` | `offers.hasMerchantReturnPolicy` | dealer додає |
| `color` | `color` | `invariant.color` |
| `size` | `size` | `localized.{lang}.size` |
| `material` | `material` | `invariant.material` |
| `age_group` | `audience.suggestedAge` | якщо є |
| `item_group_id` | `isVariantOf.productID` | `invariant.parent_pid` |

### 7.3 Structured Data для Rich Snippets

Для відображення зірочок, ціни і наявності у Google Shopping MUST бути:
- `aggregateRating` або `review` (додається дилером)
- `offers` з `price`, `priceCurrency`, `availability`
- `brand` або `manufacturer`

---

<a name="8"></a>
## 8. Модель власності: три ролі

### 8.1 Проблема одного owner_id

`owner_id` в v1.x об'єднував три різні концепти:
1. Хто технічно зареєстрував PID
2. Хто фізично виробляє товар
3. Хто має права на бренд / IP / дизайн

Це три незалежні факти. Вони MUST бути окремими полями.

### 8.2 Нова схема власності

```json
{
  "registered_by":          "dealer_x",
  "manufacturer_id":        "keramika_factory",
  "brand_owner_id":         "maria-studio.ua",
  "authorized_distributors": ["keramika_factory", "dealer_shop_y"]
}
```

| Поле | Незмінне | Хто заповнює | Що означає |
|------|----------|--------------|-----------|
| `registered_by` | ✅ | система автоматично | хто натиснув "зареєструвати" |
| `manufacturer_id` | ❌ | `brand_owner_id` або через challenge | хто фізично виготовляє |
| `brand_owner_id` | ❌ | через challenge з вищим Web Trust | хто має права на IP / бренд |
| `authorized_distributors` | ❌ | `brand_owner_id` | список авторизованих продавців |

**Канонічне визначення `brand_owner_id`.**
- **Що це:** стабільний ідентифікатор власника прав на бренд/IP товару.
- **Тип:** рядок (`VARCHAR(64)`), людиночитабельний.
- **Формат** (будь-який стабільний ідентифікатор): домен (`maria-studio.ua`), код реєстру
  (`EDRPOU:12345678`, `GS1:...`) або handle у межах індексу (`maria_studio`).
- **Це НЕ ключ.** Контроль (право підпису) доводиться окремо через `pip:pubkey` +
  `verify(pid, pubkey, nonce)` (§4, §23). `brand_owner_id` лише *іменує* власника.
- **Незмінність:** стабільний для даного власника. Змінюється тільки через передачу
  власності — Challenge (§29) або Voluntary Transfer (§31).
- **При передачі оновлюються ОБИДВА** незалежно: `brand_owner_id` → ідентифікатор нового
  власника; `pip:pubkey` → ключ нового власника.
- **У відповідях індексу** (`/search`, snapshot, Atom feed) використовується та сама назва
  поля `brand_owner_id` — без скорочень.

**Нормативний тест «чи є `brand_owner_id` доменом».** Від нього залежить, де шукати DNS-запис
(§18.1) і чи взагалі присутнє `pip:anchor_domain` (§6.2), тож він MUST бути однаковий у всіх
реалізаціях:

```
is_domain(brand_owner_id):
  1. містить ":"     → НІ   (код реєстру, URL-схема, IPv6-літерал)
  2. не містить "."  → НІ   (handle у межах індексу)
  3. інакше          → ТАК
```

Значення в доменній формі MUST задовольняти:
- lowercase ASCII, hostname за RFC 1123;
- без кінцевої крапки (`example.com`, не `example.com.`);
- не IP-літерал (рядок лише з цифр і крапок);
- IDN — **виключно A-label** (punycode `xn--…`), ніколи U-label.

**Чому саме A-label.** Причина не в зручності `dig`, а в детермінізмі підпису: RFC 8785
(§23.3) Unicode **не нормалізує**, він лише забороняє екранування. Тому візуально ідентичні
NFC- і NFD-форми того самого IDN дають різні байти, різний `feed_hash` і різний підпис —
тихий і невідтворюваний клас помилок. A-label є чистим ASCII і цю неоднозначність знімає.
Вимога стосується **підписаного поля**; людиночитабельну U-форму (`майстриня.укр`) інтерфейси
SHOULD показувати при відображенні — так само, як це роблять браузери. Це не суперечить
пункту «людиночитабельний» вище: він про те, що значення не є ключем чи хешем, а не про
писемність.

### 8.3 Підписне право: canonical signing

```
I-031  Signing key реєструється під brand_owner_id (або registered_by
       якщо brand_owner не визначений).
       registered_by фіксує факт першої реєстрації — підписного права
       не надає якщо brand_owner_id відрізняється.
       Після зміни brand_owner_id → підписне право переходить до нового власника.
```

### 8.4 Сценарій: Марія + Завод

```json
{
  "registered_by":          "maria_studio",
  "manufacturer_id":        "keramika_factory",
  "brand_owner_id":         "maria-studio.ua",
  "authorized_distributors": ["keramika_factory"]
}
```

Завод **не реєструє окремий PID**. Він вказаний як `manufacturer_id` і в `authorized_distributors`. Коли завод продає цей товар → dealer listing з `pip:linked_pid`. Система підтверджує авторизацію через `authorized_distributors`.

### 8.5 Міграція від owner_id (зворотна сумісність)

Поле `owner_id` з v1.x залишається як аліас для `registered_by`. При читанні legacy записів: `owner_id` → `registered_by`. При записі нових: тільки нові поля.

---

<a name="9"></a>
## 9. Модель Виробник → Дилер

### Фундаментальна модель

**PID належить товару. Дилер має listing, не PID.**

```
Виробник  →  PID record     (паспорт товару, підписаний)
Дилер     →  Dealer listing  (картка на полиці, посилається на PID)
```

### 9.1 Що надає виробник

Виробник MUST надати:
- `invariant` з хоча б одним фізичним полем (не тільки назва)
- `localized` для хоча б однієї мови
- `brand_owner_id`

Виробник SHOULD надати:
- `gtin` якщо товар має штрихкод
- `mpn` — reference number виробника
- `country_of_origin`
- `pip:feed_url` для self-hosted фіду

### 9.2 Права на поля

| Поле | Дилер може? | Причина |
|------|------------|---------|
| `invariant.*` (фізичні) | ❌ MUST NOT | підписано виробником, математично захищено |
| `localized.name` | ✅ MAY | маркетинг дилера |
| `localized.description` | ✅ MAY | опис для свого ринку |
| `localized.images` | ✅ MAY | власні фото зі студії |
| `suggested_price` (MSRP) | ⬇️ успадковує як орієнтир | рекомендація виробника, підписана; фактичну ставить дилер |
| `offers.price` | ✅ завжди своя | PID NEVER містить ЦІНУ ПРОДАЖУ |
| `offers.availability` | ✅ завжди своя | залежить від складу |
| `dealer_sku` | ✅ завжди своя | артикул дилера |

### 9.3 Три стани довіри

**Стан 1: PID без математичної верифікації** (`pip:pid_version: "legacy"`)
```json
"pip:trust_indicator": {
  "verified": false,
  "message": "PID не пройшов математичну верифікацію. Дані надані реєстратором."
}
```

**Стан 2: PID з математичною верифікацією** (`verify(pid, pubkey, nonce) == TRUE`)
```json
"pip:trust_indicator": {
  "verified": true,
  "web_trust": 0.73,
  "dns_verified": true,
  "message": "PID математично підтверджений. DNS TXT верифікований."
}
```

**Стан 3: Конфлікт invariant**
```json
"pip:trust_indicator": {
  "verified": true,
  "conflicts": {
    "weight_g": {"manufacturer": 1200, "dealer": 950}
  },
  "message": "Увага: дані продавця не збігаються з підписаними даними виробника."
}
```

### 9.4 Цінність для дилера

1. **Вставив PID → отримав форму** — invariant поля вже заповнені, треба тільки price і availability
2. **Автоматичний артикул** — `A000042` якщо дилер не надав свій
3. **QR-код** — `{PID}:{LPN}` генерується при відправці
4. **Синхронізація** — якщо виробник змінив вагу, дилер отримує сигнал
5. **Захист** — математично неможливо підробити invariant виробника

---

<a name="10"></a>
## 10. Dealer Listing — формальна схема

DealerListing є першокласною сутністю (не просто концепт).

```json
{
  "@type":            "pip:DealerListing",
  "pip:linked_pid":   "2QMbLiwWmfnoLDHB",
  "pip:dealer_key":   "base64url:DEALER_PUBKEY",
  "pip:listing_sig":  "base64url:DEALER_SIGNATURE",
  "pip:linked_at":    "2026-06-12T10:00:00Z",

  "local_overrides": {
    "name_uk":        "Глиняний кабачок — подарунок з душею",
    "description_uk": "Ідеальний подарунок, ручна робота...",
    "images":         ["https://myshop.ua/img/zuc-red-studio.jpg"]
  },

  "offers": {
    "@type":           "Offer",
    "price":           350,
    "priceCurrency":   "UAH",
    "availability":    "https://schema.org/InStock",
    "url":             "https://myshop.ua/products/zuc-red",
    "seller": { "@type": "Organization", "name": "MyShop" }
  },

  "dealer_sku": "ZUC-R-001",

  "sync_policy": {
    "weight_g":   "always",
    "images":     "never",
    "name_uk":    "manual"
  },

  "conflict_check": {
    "invariant_matches": true,
    "conflicts": []
  }
}
```

### Правила DealerListing

- `pip:linked_pid` MUST вказувати на існуючий PID
- `local_overrides` MUST NOT містити invariant поля (weight_g, dimensions, gtin)
- Конфлікт invariant → `conflict_check.conflicts` заповнюється + публічне попередження
- `pip:dealer_key` + `pip:listing_sig` → дилер підписує свій лістинг (опційно, але рекомендовано)
- Зміни `local_overrides` MUST NOT модифікувати PID record

---

<a name="11"></a>
## 11. Алгоритм пріоритету джерела

При запиті `GET /p/{pid}`:

```
1. pip:feed_url є і доступний?
   ТАК → дані від виробника з self-hosted фіду, data_source: "owner_feed"
   НІ  → крок 2

2. pip:feed_url є але недоступний?
   ТАК → кешовані дані + owner_feed_unavailable: true
   НІ  → крок 3

3. Немає pip:feed_url?
   → дані з реєстру (openpip.org), data_source: "registry"
```

Фід MUST перевірятись фоново (cron, TTL = 1 година). Не синхронно при запиті.

---

<a name="12"></a>
## 12. Версифікація і diff

### VID

Новий VID MUST при зміні фізичних характеристик:

| Зміна | Новий VID? |
|-------|-----------|
| `weight_g`, будь-яке `*_mm` | ✅ MUST |
| `gtin`, `mpn` | ✅ MUST |
| `battery_capacity`, `voltage` | ✅ MUST |
| `name`, `description` | ❌ |
| Виправлення typo без зміни значення | ❌ `FieldCorrected` event |

### feed_version

```
feed_version = SHA256(canonical_json_of_internal_format)[:8]
```

Однакові дані = однаковий feed_version. Незалежно від timestamp.

---

<a name="13"></a>
## 13. Система сповіщень

**Рівень 1: ETag polling** (нульове навантаження)
```
GET /p/2QMbLiwWmfnoLDHB
If-None-Match: "vid-1-a3f82c1d"
→ 304 Not Modified  або  200 + нові дані
```

**Рівень 2: RSS/Atom feed виробника**
```
GET /feed/{brand_owner_id}
→ Atom feed всіх PID змін
```

**Рівень 3: Webhook** — тільки enterprise, тільки після Фази 3.

### 13.1 Формат Webhook (референсна реалізація, не MUST)

> Ця секція описує **робочу конвенцію**, обкатану в pilot (FloksiPet → PForm, 2026-07-11):
> `pilot/floksipet/build.py` (`send_webhook()`) на стороні виробника,
> `pform.org/api/pip-webhook.php` на стороні дилера. Це не змінює Рівень 3 з "enterprise
> після Фази 3" на MUST — це референс для тих, хто вирішив push-сигнал реалізувати вже
> зараз, до Фази 3, за власним рішенням (spec §13 лишає формат невизначеним, отже кожна
> реалізація МОЖЕ або узгодитись з цим прикладом, або зробити інакше — узгодженість
> між реалізаціями бажана, не обов'язкова).

**Головний принцип: webhook — це СИГНАЛ, ніколи джерело правди.** Отримувач НІКОЛИ не
записує product-дані з тіла webhook-запиту напряму в БД. Webhook лише повідомляє "перевір
зараз" — отримувач завжди повторно фетчить `pip:feed_url` і проганяє повний `verify()`
(Крок 2–5, §23.4) перед тим, як щось застосувати. TTL-poll (§11, 1 година) лишається
обов'язковим фолбеком незалежно від того, чи прийшов webhook — на випадок втраченого
POST, недоступності отримувача в момент відправки, чи відсутності підписки на webhook
у конкретного дилера.

**Payload (дельта змінених PID, не весь фід):**
```json
{
  "pip:owner_pubkey":  "base64url:A7Oym-XJEcGFHRSv-rQ2ypVvv8oV9QSdJUPdEL8y1cA",
  "pip:anchor_domain": "floksipet.com",
  "pip:sent_at":       "2026-07-11T03:44:12Z",
  "changed": [
    { "pid": "2dUrRxgLAE1ffg66", "feed_hash": "sha256:6bc953..." }
  ],
  "pip:signature": "base64url:Pgk4wVnFfkj-..."
}
```

> Це рівно те, що надсилає `send_webhook()` у пілоті. Отримувач уже знає `pip:feed_url` для
> цього `pip:owner_pubkey` зі своєї підписки, тож у тіло webhook'а воно не входить. Реалізація
> MAY додати `pip:feed_url` і `pip:webhook_version` для forward-compat.

**Правила:**
- `changed[]` MUST містити лише PID-и, чий `pip:feed_hash` змінився з моменту попередньої
  публікації фіду (порівняння роблю на боці виробника, до відправки — не задача отримувача).
- `pip:signature` — Ed25519 підпис над `canonical_json(payload \ {pip:signature})`, тим самим
  ключем бренду, яким підписано сам продуктовий фід. Той самий алгоритм, що §23.3–23.4.
- Отримувач MUST верифікувати підпис (Крок 2 з §23.4) ПЕРЕД будь-якою дією. Невалідний
  підпис → 401, запит ігнорується.
- Отримувач MUST перевірити, що `pip:owner_pubkey` — вже відомий ключ (пов'язаний із чинною
  підпискою хоча б одного дилера на цей PID). Невідомий ключ, що просто "постукав" webhook'ом,
  НЕ отримує автоматичної довіри лише через факт валідного підпису — підпис доводить лише
  "цей ключ відправив це", не "цьому ключу варто довіряти".
- Отримувач відповідає швидко (запит лише позначає підписку "due" для найближчого polling
  circle — не виконує сам fetch+verify+sync синхронно в тілі HTTP-відповіді).

**Референсний код:** `pilot/floksipet/build.py` (`diff_changed_pids()`, `send_webhook()`) —
виробник. У SaaS PForm — `api/pip-webhook.php` (приймач, лише позначає) +
`cron/pip-poll.php` (реальний trust boundary: фетч, `Pip::verifyFeed()`, застосування за
sync_policy, TTL 1 година незалежно від webhook).

---

<a name="14"></a>
## 14. Підписка дилера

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

| Режим | Поведінка |
|-------|-----------|
| `always` | Автооновлення при кожній новій версії |
| `manual` | Показати що є оновлення, дилер вирішує |
| `never` | Ніколи не брати від виробника |

Дефолт для нових полів: `manual`.

---

<a name="15"></a>
## 15. Локалізація

```
source: "manufacturer"   → надано виробником, canonical
source: "ai_generated"   → AI переклад, не canonical, перегенеровується
source: "dealer"         → надано дилером для цього лістингу
```

AI-генеровані переклади MUST NOT вважатись canonical фізичними даними.

### 15.1 Локалізація і підпис (узгоджено зі світовою практикою)

Як у W3C Verifiable Credentials, C2PA і ЄС DPP — **видавець підписує весь свій заявлений
контент**. Тому:

- **`localized` у підписаному фіді виробника MUST мати `source: "manufacturer"`** і
  **входить у `signing_payload`** (підписується, §23.3) — це власні назви/описи/зображення
  виробника, їх цілісність гарантована.
- **Переклади дилера** (`source: "dealer"`) — НЕ у фіді виробника, а в dealer listing
  (`local_overrides`, §10).
- **AI-переклади** (`source: "ai_generated"`) — генеруються індексом/споживачем на льоту,
  НЕ зберігаються у фіді виробника як canonical і НЕ підписуються виробником.

Так PIP лишається **надбудовою**, що не суперечить Schema.org (`name`/`description` —
звичайні поля) і GMC (дилер додає власний `title` в offer): підпис — додатковий шар
цілісності поверх стандартних полів.

---

<a name="16"></a>
## 16. Web Trust Signal

### 16.1 Концепція

Довіра не зберігається числом. Обчислюється з публічних мережевих сигналів. Аналогія — PageRank для PIDs.

**Головне правило:** PIDs що не пройшли `verify(pid, pubkey, nonce)` не беруть участі у рейтингу. Вони існують але невидимі. Як Schema.org поля що Google ігнорує — присутні в HTML але не впливають на видачу.

### 16.2 П'ять сигналів (від сильнішого до слабшого)

**Сигнал 1 (35%): DNS TXT запис**

Виробник публікує у своєму DNS запис `_pip.<domain>` — **формат у §18.1**. Верифікація без будь-якого сервера:
```bash
dig TXT _pip.yourdomain.com
```
Це найсильніший сигнал — DNS під контролем власника домену, не підробляється ззовні. Аналог DKIM/SPF для email.

**Сигнал 2 (25%): .well-known на домені**
```
GET https://yourdomain.com/.well-known/pip/2QMbLiwWmfnoLDHB.json
→ підписаний фід, верифікується Ed25519 + verify(pid, pubkey, nonce)
```

**Сигнал 3 (20%): Schema.org веб-присутність**

Кількість авторитетних сайтів що використовують цей PID у структурованих даних:
```html
<script type="application/ld+json">
{ "@type": "Product", "pip:pid": "2QMbLiwWmfnoLDHB", ... }
</script>
```
Ваговий коефіцієнт кожного сайту — за Domain Authority (DA/PageRank).

**Сигнал 4 (12%): Авторитетні зовнішні джерела**

Вікіпедія, державні реєстри (ЄДРПОУ, ДПА), GS1, офіційні торговельні реєстри що посилаються на PID або brand_owner.

**Сигнал 5 (8%): Dealer listings count**

Кількість незалежних дилерів що прив'язали лістинги до цього PID.

### 16.3 Формула

```
WebTrust(pid) =
  0.35 * dns_txt_verified(pid)                    // 0 або 1, бінарно
  0.25 * wellknown_verified(pid)                  // 0 або 1
  0.20 * Σ norm_da(site_i) / max_sites_cap        // сума нормалізованих DA
  0.12 * authority_mentions(pid)                  // 0..1, логарифмічна шкала
  0.08 * min(dealer_count / 50, 1.0)              // насичується при 50+ дилерах

norm_da(site) = DA(site) / 100                   // DA: 0-100 (Moz/Ahrefs)
max_sites_cap = обмеження щоб 1000 сайтів з DA=1 не перевищували 1 сайт DA=50
```

Конкретні ваги = відкрите питання для ітерації. Версія формули вказується в `pip:web_trust_version`.

### 16.4 Кешування

```
Новий PID (< 30 днів):       перераховувати щодня
Активний PID (30-180 днів):  перераховувати раз на 3 дні
Зрілий PID (> 180 днів):     перераховувати раз на тиждень
```

### 16.5 Bootstrapping нових PIDs

Новий PID = нуль Web Trust. Щоб бути видимим до появи органічної веб-присутності:

```
1. Виробник додає PID у свій DNS TXT → сигнал 1 (0.35) одразу
2. Розміщує .well-known → сигнал 2 (0.25) одразу
3. Додає structured data на свій сайт → частина сигналу 3

Разом: до 0.62 без жодного зовнішнього сайту
```

openpip.org MAY індексувати PID після подачі заявки (як Google Search Console) для початкової видимості.

### 16.6 Anti-gaming

- DNS TXT не накручується (потрібен контроль над доменом)
- .well-known не накручується (потрібен контроль над сервером)
- Schema.org DA-зважено (100 сайтів з DA=1 < 1 сайт з DA=50)
- Dealer listings cap (насичується) — не лінійно

Низькоякісні spam-сайти мають DA ≈ 0 → практично нульовий внесок.

---

<a name="17"></a>
## 17. Access Level — права в реєстрі

### 17.1 Різниця між Access Level і Web Trust

```
Access Level (stored):   права в реєстрі (хто може редагувати, ліміти API)
Web Trust Signal:        видимість у пошуку (ринкова довіра)
```

Це незалежні виміри. Виробник може мати Access Level 1 але Web Trust 0.8 (якщо великий, але не верифікований через реєстр). І навпаки.

### 17.2 Три рівні Access Level

| Level | Ім'я | Вимога | API limit | Права |
|-------|------|--------|-----------|-------|
| 1 | Unverified | Email підтверджений | 100 PIDs/день | Базова реєстрація |
| 2 | Domain-verified | DNS TXT `_pip.domain` або `.well-known` | 10 000 PIDs/день | Пріоритет при dispute |
| 3 | Entity-verified | ЄДРПОУ / GS1 / LEI | Необмежено | Brand protection |

Access Level призначається автоматично при верифікації — не адміністратором вручну.

### 17.3 Верифікація рівня 2 (автоматична)

```
Виробник публікує DNS TXT у формі §18.1 (один запис на ключ).

Система перевіряє:
1. dig TXT _pip.{domain} → отримує записи
2. Чи є серед них pubkey, що дорівнює pip:pubkey фіду?   (I-030)
3. Якщо так → Access Level = 2 автоматично
```

Без адміністратора. Без платежу (опційно — може бути з платежем для фінансування інфраструктури). Без очікування.

---

<a name="18"></a>
## 18. Захист брендів через DNS TXT

### 18.1 Заміна centralized brand registry

Замість таблиці `verified_brands` адміністрованої централізовано, власник домену публікує
свій публічний ключ у власному DNS.

**Цей підрозділ — єдине нормативне джерело формату запису `_pip.<domain>`.** §16.2, §17.3,
§34.1, ADR-R03, A.4 і D.8 посилаються сюди і MUST NOT повторювати формат.

```
_pip.<domain>.  IN  TXT  "pip1 k=<alg> pubkey=<base64url-raw>"

pip1     версія формату. Парсер MUST ігнорувати рядки з іншим першим токеном.
k=       алгоритм ключа. Зараз єдине допустиме значення: ed25519.
pubkey=  публічний ключ, base64url без padding і БЕЗ префікса "base64url:".
         Для ed25519 — рівно 43 символи.

Невідомі токени MUST ігноруватись (forward-compat).
Порядок токенів НЕ визначений — парсер MUST приймати будь-який.
```

**Один запис на КЛЮЧ, а не на товар.** Авторство товару вже доводить підпис фіду (§23.4);
DNS відповідає лише на питання «чи належить цей ключ домену». Так само влаштований DKIM,
який §2.2 називає взірцем: один запис підписує необмежену кількість повідомлень і ніколи
не робиться per-message. Форма з `pid=`/`nonce=` до того ж не масштабується — каталог на
661 товар дає ≈ 66 КБ в одному RRset, тоді як відповідь DNS без EDNS0 обмежена 512 байтами
(з EDNS0 типово 1232–4096, більше повертається обрізаним з переходом на TCP).

Верифікація бренду:
1. Хтось публікує фід, у якому `brand_owner_id` (§8.2) є доменом — напр. `dronex.ua`
2. Система перевіряє `dig TXT _pip.dronex.ua`
3. Знаходить `pubkey` у DNS → порівнює з `pip:pubkey` фіду
4. Збіг → авторизований. Не збіг → `pip:brand_status: "unverified"`

Якщо `brand_owner_id` не є доменом (напр. `EDRPOU:12345678`), цей шлях доменного
підтвердження не дає — підтвердження сутності відбувається за Access Level 3 (§17.2).

### 18.2 GTIN конфлікт (оновлене правило)

**ВИДАЛЕНО:** "однаковий GTIN → автоматичне злиття/заморожування"

**НОВЕ правило:**
```
Два PIDs з однаковим GTIN від різних brand_owner_id:
→ обидва отримують pip:gtin_conflict: true
→ жоден не заморожується автоматично
→ адміністратор (openpip.org) отримує notification
→ обидва власники отримують email
→ адміністратор вирішує за 48 годин
```

### 18.3 Напрямок перевірки: фід → домен → DNS

**Якірний домен** обчислюється з ПІДПИСАНОЇ частини фіду:

```
anchor := brand_owner_id            якщо is_domain(brand_owner_id)   (§8.2)
          pip:anchor_domain         інакше
```

Тобто при доменному `brand_owner_id` поле `pip:anchor_domain` **не читається взагалі** —
верифікація лишається детермінованою навіть для фіду, що порушив правило §6.2. Видавцеві
це поле у такому разі емітити MUST NOT; верифікатору — просто нема потреби на нього дивитись.

Прив'язка перевіряється рівно чотирма кроками:

```
1. Перевірити підпис фіду (§23.4).            → доводить: фід підписано ключем K
2. Обчислити anchor (вище) з ПІДПИСАНОЇ частини.  → домен D
3. dig TXT _pip.D  →  чи є серед записів pubkey = K?   (формат — §18.1)
4. Так → фід справді від власника домену D.
   Ні  → фід валідний, але доменного підтвердження не має.
```

**Чому напрямок саме такий.** Публічний ключ — не секрет: переписати його до свого DNS може
будь-хто. Тому запис сам собою не доводить нічого і набуває сенсу винятково як **відповідь на
запитання, поставлене підписаним фідом**.

Зворотний порядок («знайшов файл на домені B → значить власник B») ламається тривіально:
зловмисник бере чужий підписаний фід, кладе до себе і публікує `_pip.evil.com` з **чужим
публічним ключем**. Верифікатор, що визначає власника з місця розміщення, бачить збіг і
приймає дзеркало за оригінал. Жодне підписане поле при цьому не змінене — вражена не
цілісність даних, а **атрибуція**. Дзеркалення лишається дозволеним (§21.1) і працює як
задумано: копія чесно повідомляє справжнього власника.

Якщо `anchor` не визначений (`brand_owner_id` не домен і `pip:anchor_domain` відсутній) —
доменного підтвердження немає, Web Trust сигнали 1 і 2 (§16.2) дорівнюють 0. Це не помилка
фіду, а відома системна нерівність: сигнал прив'язаний до **формату поля ідентичності**, а не
до фактичного володіння доменом. Див. ROADMAP **RM-4** — це та сама проблема, не нова.

---

<a name="19"></a>
## 19. LPN і трекінг посилок

### 19.1 Scope PIP щодо відправок

**PIP є протоколом ідентичності товару, не системою управління замовленнями.**

PIP ShipmentEvents відстежують що сталось з ФІЗИЧНОЮ ОДИНИЦЕЮ (LPN) — не хто замовив і не куди відправили.

**Дані клієнтів** (ім'я отримувача, телефон, адреса) — це відповідальність системи дилера (їхній CRM/ERP, їхня інтеграція з Nova Poshta API). PIP не обробляє і не зберігає PII клієнтів.

### 19.2 LPN формат

```
{CARRIER_PREFIX}-{WAYBILL_NUMBER}

NP-59000123456789    → Nova Poshta
UP-0509123456789     → Укрпошта
DHL-1234567890       → DHL
```

LPN є публічним трекінговим номером. Це не персональні дані — будь-хто може відстежити посилку за TTH Nova Poshta.

### 19.3 Автоматичне і ручне маркування

**Автомаркування:**
```
Дилер вибирає "відправити через Nova Poshta", вводить TTH: 59000123456789
→ LPN = "NP-59000123456789" генерується автоматично
→ QR-код = "{PID}:{LPN}" для наклейки
```

**Ручне маркування:** дилер MAY встановити LPN вручну (нестандартний перевізник, власна логістика).

**Важливо:** LPN присвоюється після створення накладної в системі перевізника. До цього shipment event не має LPN.

### 19.4 ShipmentEvent — мінімальний payload

```json
{
  "event_type": "ShipmentCreated",
  "pid":        "2QMbLiwWmfnoLDHB",
  "vid":        1,
  "lpn":        "NP-59000123456789",
  "timestamp":  "2026-06-12T14:00:00Z"
}
```

Лише: pid, vid, lpn, timestamp. Без жодних PII.

### 19.5 QR-код формат

```
{PID}:{LPN}
2QMbLiwWmfnoLDHB:NP-59000123456789
```

Сканування показує: що всередині (через PID) + де знаходиться (через LPN → carrier API).

---

<a name="20"></a>
## 20. Реєстр перевізників

```sql
CREATE TABLE carrier_registry (
  prefix       VARCHAR(8)   PRIMARY KEY,
  carrier_name VARCHAR(100) NOT NULL,
  api_endpoint VARCHAR(500),
  track_url    VARCHAR(500),
  country_code CHAR(2),
  is_verified  TINYINT(1) DEFAULT 0
);
INSERT INTO carrier_registry VALUES
  ('NP',   'Nova Poshta', 'https://api.novaposhta.ua/v2.0/json/', 'https://novaposhta.ua/tracking/?cargo_number=', 'UA', 1),
  ('UP',   'Укрпошта',    'https://api.ukrposhta.ua/statuses/',   'https://ukrposhta.ua/stezhennya', 'UA', 1),
  ('DHL',  'DHL',         'https://api.dhl.com/track/shipments',  'https://www.dhl.com/track', NULL, 1),
  ('MIST', 'MistExpress', NULL,                                   'https://mistexpress.com.ua/', 'UA', 0),
  ('UPS',  'UPS',         'https://onlinetools.ups.com/api/track/', 'https://www.ups.com/track', NULL, 1);
```

Еволюція: стане відкритим файлом на GitHub, доповнюється через Pull Request.

---

<a name="21"></a>
## 21. Децентралізація

### 21.1 Дві незалежних осі децентралізації

```
Вісь 1: ІДЕНТИЧНІСТЬ (реєстр)
  PID унікальний математично (без центрального реєстру)
  openpip.org = ПЕРШИЙ ІНДЕКС, не єдиний авторитет
  Будь-хто може підняти новий індекс з публічного snapshot

Вісь 2: ДАНІ (фіди)
  Підписаний фід самодостатній — валідний де завгодно
  Може жити на:  domain.com/.well-known/pip/{pid}.json
                 GitHub Pages
                 IPFS: ipfs://Qm...
                 Дзеркало будь-якого PIP-сумісного сервера
```

### 21.2 π-константа як корінь

```
Старий корінь:  сервер openpip.org (може зникнути)
Новий корінь:   PIP_CONSTANT = "3.14159265358979323846264338327950288"
```

Константа вбудована в специфікацію. Специфікація відкрита. Специфікація не може "закритися".

Будь-хто хто реалізує `verify(pid, pubkey, nonce)` з цією константою — є PIP-сумісним. Незалежно від того чи у нього є договір з openpip.org.

### 21.3 openpip.org як CA (Certificate Authority), не як DNS root

```
openpip.org:
  підтверджує:    "pubkey X верифікований через {domain/registry}"
  НЕ підписує:    самі фіди (виробник підписує сам)
  НЕ контролює:   дані (виробник зберігає де хоче)
  НАДАЄ:          індекс для пошуку PIDs

Верифікатор:
  1. openpip.org підтвердив що pubkey X = {domain Y}  
  2. Фід підписаний pubkey X + verify(pid, pubkey, nonce) = TRUE
  → PID від verified entity Y
```

### 21.4 Self-hosted PID без openpip.org

Виробник може повністю обійтись без openpip.org:
- Генерує PID локально (алгоритм з розділу 4)
- Публікує фід на своєму домені
- Публікує DNS TXT

Що це дає: повна самосуверенність, Ed25519 підпис валідний.
Чого не дає: видимість в глобальному пошуку poки не доданий у будь-який публічний індекс.

### 21.5 Namespace для multi-server

```
Короткий PID:    2QMbLiwWmfnoLDHB              (в межах одного індексу)
Повний URL PID:  https://openpip.org/p/2QMbLiwWmfnoLDHB  (глобально унікальний)
Self-hosted:     https://maria-studio.ua/.well-known/pip/2QMbLiwWmfnoLDHB.json
```

При передачі між серверами MUST використовуватись повний URL. Короткий PID — для зручності у межах одного контексту.

### 21.6 Резервування публічного реєстру

```
Щоденний снепшот:
  mysqldump pip_index | gzip → S3 (EU) + S3 (UA) + GitHub (public)

Щомісячний публічний снепшот:
  https://openpip.org/snapshots/pip-index-2026-06.json.gz
  Підписаний Ed25519 ключем openpip.org
  Будь-хто завантажує і піднімає новий індекс

При закритті openpip.org:
  30-денний notice
  Фінальний snapshot
  Виробники мають GET /export/{owner} для повного вивантаження
```

---

<a name="22"></a>
## 22. Публічний API

### Endpoints

| Method | Path | Опис |
|--------|------|------|
| `GET` | `/p/{pid}` | Schema.org JSON-LD товару |
| `GET` | `/verify/{pid}?pubkey={key}&nonce={nonce}` | Алгоритмічна верифікація PID |
| `GET` | `/p/{pid}/trust` | Поточний Web Trust Signal (кешований) |
| `GET` | `/p/{pid}/diff?from_vid={n}` | Що змінилось від версії N |
| `GET` | `/p/{pid}/lpn/{lpn}` | Товар + поточний статус посилки |
| `GET` | `/p/{pid}/history` | Всі версії фіду (seq) |
| `GET` | `/feed/{brand_owner_id}` | Atom feed всіх PID власника |
| `GET` | `/export/{owner_id}` | Повний ZIP архів для міграції |
| `GET` | `/api/v1/carrier/{prefix}` | Інформація про перевізника |
| `GET` | `/search?q={query}` | Повнотекстовий пошук PIDs |
| `GET` | `/snapshots/{year}-{month}.json.gz` | Публічний місячний snapshot |
| **`POST`** | **`/register/ping`** | **Bootstrap: notify про новий/оновлений фід** |
| `POST` | `/register/challenge` | Запит на зміну brand_owner (→ Розділ 29) |
| `POST` | `/p/{pid}/transfer/offer` | Ініціювати TransferOffer (→ Розділ 31) |
| `POST` | `/p/{pid}/transfer/accept` | Прийняти передачу (Receiver) |
| `POST` | `/p/{pid}/transfer/reject` | Відхилити передачу (Receiver) |
| `DELETE` | `/p/{pid}/transfer/{offer_id}` | Скасувати offer (Sender) |
| `GET` | `/p/{pid}/transfer/pending` | Поточний pending offer (→ Розділ 31) |

### POST /register/ping — Bootstrap endpoint

**Призначення:** Виробник (або оператор self-hosted індексу) повідомляє openpip.org про новий або оновлений підписаний фід. Без цього endpoint — нові self-hosted фіди стають видимими в індексі лише після планового кравлу (до 24 годин).

**Request:**
```http
POST /register/ping
Content-Type: application/json

{
  "feed_url": "https://maria-studio.ua/.well-known/pip/2QMbLiwWmfnoLDHB.json"
}
```

**Обробка (асинхронна — не блокує відповідь):**
```
1. Завантажити feed_url (timeout: 10s, max size: 512 KB)
2. Верифікувати Ed25519 підпис
3. verify(pip:pid, pip:pubkey_hex, pip:product_nonce) == TRUE?
4. Якщо так → поставити в чергу індексування (пріоритетна черга)
5. Відповісти 200 негайно (не чекати індексування)
```

**Response 200 (успіх):**
```json
{
  "status": "queued",
  "pid": "2QMbLiwWmfnoLDHB",
  "estimated_index_seconds": 60,
  "message": "Фід прийнято до верифікації"
}
```

**Response 400 (фід не пройшов верифікацію):**
```json
{
  "error": "feed_verification_failed",
  "code": 400,
  "detail": "Ed25519 signature invalid",
  "feed_url": "https://maria-studio.ua/.well-known/pip/2QMbLiwWmfnoLDHB.json"
}
```

**Rate limiting:**
```
Без авторизації:    10 ping/год per IP
З API-Key:         1000 ping/год per key
Один і той самий feed_url: 1 ping/год (дедублікація)
```

**Self-hosted індекс** (mirror сервер) може також використовувати цей endpoint для синхронізації зі знайомими фідами. Це не є обов'язковим.

---

### Стандартний формат помилок API

**Всі помилкові відповіді MUST мати Content-Type: application/json і відповідати схемі:**

```json
{
  "error":  "machine_readable_code",
  "code":   400,
  "detail": "Людиночитабельне пояснення",
  "field":  "опційно — яке поле спричинило помилку",
  "docs":   "https://openpip.org/docs/errors#machine_readable_code"
}
```

**Таблиця кодів помилок:**

| HTTP | error | Коли виникає |
|------|-------|--------------|
| 400 | `invalid_pid_format` | PID не відповідає Base58[16] формату |
| 400 | `invalid_pubkey_format` | pubkey не є hex(64) і не є base64url(43-44) |
| 400 | `feed_verification_failed` | Ed25519 підпис або verify() не пройшли |
| 400 | `feed_unreachable` | feed_url не відповів за 10s |
| 400 | `feed_too_large` | Розмір фіду > 512 KB |
| 400 | `missing_required_field` | Відсутнє обов'язкове поле (pip:pid, pip:pubkey тощо) |
| 404 | `not_found` | PID не знайдений в індексі |
| 409 | `gtin_conflict` | GTIN вже зареєстрований іншим brand_owner_id |
| 410 | `pid_archived` | PID soft-deleted (archived_at заповнений) |
| 422 | `invariant_conflict` | Dealer намагається перевизначити invariant поле |
| 429 | `rate_limit` | Перевищено ліміт запитів |
| 500 | `internal_error` | Серверна помилка (логується, SLA відповіді: 72h) |

**Приклад 404:**
```json
{
  "error":  "not_found",
  "code":   404,
  "detail": "PID 2QMbLiwWmfnoLDHB не знайдений в індексі openpip.org. Можливо, він зареєстрований на іншому PIP-сумісному індексі.",
  "docs":   "https://openpip.org/docs/errors#not_found"
}
```

**Приклад 409 (GTIN conflict):**
```json
{
  "error":  "gtin_conflict",
  "code":   409,
  "field":  "gtin",
  "detail": "GTIN 4820123456789 вже використовується PID AB82KD91XQ2Wp7Hk (brand_owner: keramika.ua). Зверніться до адміністратора або надайте документальне підтвердження.",
  "conflicting_pid": "AB82KD91XQ2Wp7Hk",
  "docs":   "https://openpip.org/docs/errors#gtin_conflict"
}
```

```
GET /verify/2QMbLiwWmfnoLDHB?pubkey=O2onvM62...&nonce=handmade-zucchini-red-2026

Response:
{
  "pid":               "2QMbLiwWmfnoLDHB",
  "valid":             true,
  "formula":           "Base58(SHA256(PIP_CONSTANT + pubkey_hex + nonce))[0:16]",
  "expected":          "2QMbLiwWmfnoLDHB",
  "pubkey_format_used": "base64url",
  "pubkey_hex_used":   "3b6a27bcceb6a42d62a3a8d02a6f0d73..."
}
```

**Автодетекція формату pubkey у параметрі `?pubkey=`:**
```
Довжина 64 символи → hex (lowercase)
Довжина 43-44 символи → base64url (без padding)
Починається з "base64url:" → base64url (видалити префікс)
Інакше → REJECT з error: "invalid_pubkey_format"
```

Конверсія: `base64url → bytes → hex` виконується автоматично перед підстановкою у формулу.

Цей endpoint MUST бути stateless. Без БД. Тільки обчислення.

### Заголовки відповіді

```
Content-Type:             application/ld+json
Access-Control-Allow-Origin: *
Cache-Control:            public, max-age=3600
ETag:                     "vid-1-a3f82c1d"
X-PIP-Version:            2.2
X-PIP-Verified:           true/false
```

---

<a name="22z"></a>
## Розділ 22.z: /search — Формат відповіді

### GET /search?q={query}&lang={lang}&limit={n}&offset={n}

**Параметри:**
```
q:      пошуковий запит (обов'язковий, мін 2 символи)
lang:   мова для локалізованих назв (default: uk)
limit:  максимум результатів (default: 20, max: 100)
offset: пагінація (default: 0)
status: фільтр статусу (default: active; active|deprecated|all)
```

**Response 200:**
```json
{
  "query":   "глиняний кабачок",
  "lang":    "uk",
  "total":   3,
  "limit":   20,
  "offset":  0,
  "results": [
    {
      "pid":          "2QMbLiwWmfnoLDHB",
      "name":         "Глиняний кабачок",
      "brand_owner_id":  "maria-studio.ua",
      "web_trust":    0.73,
      "status":       "active",
      "thumbnail":    "https://maria-studio.ua/images/zucchini.jpg",
      "pip_url":      "https://openpip.org/p/2QMbLiwWmfnoLDHB",
      "feed_url":     "https://maria-studio.ua/.well-known/pip/2QMbLiwWmfnoLDHB.json",
      "gtin":         null,
      "verified_dns": true,
      "updated_at":   "2026-06-10T08:00:00Z"
    }
  ]
}
```

**Пошук по полях (в порядку пріоритету):**
```
1. pip:pid (точний збіг) — найвищий пріоритет
2. gtin (точний збіг)
3. name (invariant) — повнотекстовий
4. localized.uk.name — повнотекстовий
5. brand_owner_id — точний збіг
6. mpn — точний збіг
```

**Ранжування результатів:**
```
score = fulltext_relevance × 0.5 + web_trust × 0.3 + recency × 0.2
```

**Response 400 (занадто короткий запит):**
```json
{
  "error":  "query_too_short",
  "code":   400,
  "detail": "Мінімальна довжина запиту: 2 символи"
}
```

---


<a name="22w"></a>
## Розділ 22.w: Snapshot Format

### GET /snapshots/{YYYY}-{MM}.json.gz

Публічний місячний snapshot всіх активних PIDs у стислому JSON.
Дозволяє third-party аналіз, резервне копіювання, федеративну синхронізацію.

**Формат файлу (NDJSON — один JSON рядок = один PID):**
```
{"pid":"2QMbLiwWmfnoLDHB","name":"Глиняний кабачок","brand_owner_id":"maria-studio.ua","web_trust":0.73,"status":"active","gtin":null,"updated_at":"2026-06-10"}
{"pid":"AB82KD91XQ2Wp7Hk","name":"Дрон Mavic X","brand_owner_id":"dronex.ua","web_trust":0.91,"status":"active","gtin":"4820123456789","updated_at":"2026-06-11"}
```

**Метадані snapshot:**
```json
// Перший рядок файлу (службовий)
{"_type":"pip_snapshot","version":"2.2","created":"2026-06-01T00:00:00Z","total_pids":1234,"includes":"active+deprecated","excludes":"archived+draft"}
```

**Доступність:**
- Публічний, без авторизації
- Зберігається 12 місяців
- Генерується 1-го числа кожного місяця о 00:00 UTC
- Content-Type: `application/x-ndjson` (стиснутий gzip)

**Розмір:** ~500 bytes per PID → 1M PIDs ≈ 500 MB до стиснення, ~50 MB gzip

---

<a name="23"></a>
## 23. Криптографічний підпис фіду

### 23.1 Алгоритми (без змін)

| Компонент | Алгоритм |
|-----------|----------|
| Підпис | Ed25519 (RFC 8032) |
| Хеш фіду | SHA-256 |
| Canonical JSON | RFC 8785 (JCS) |
| Кодування ключів | Base64url без padding |

### 23.2 Структура підписаного фіду

```json
{
  "pip:protocol_id":   "pip/1.0/db8dc559",
  "pip:pid":           "2QMbLiwWmfnoLDHB",
  "pip:pubkey":        "base64url:O2onvM62...",
  "pip:product_nonce": "handmade-zucchini-red-2026",
  "pip:vid":           1,
  "pip:seq":           1,
  "pip:prev_hash":     "sha256:0000000000000000000000000000000000000000000000000000000000000000",
  "pip:signature":     "base64url:...",
  "pip:signed_at":     "2026-06-12T10:00:00Z",
  "pip:feed_hash":     "sha256:...",
  "pip:feed_url":      "https://maria-studio.ua/.well-known/pip/2QMbLiwWmfnoLDHB.json",

  "invariant": { ... },
  "localized":  { ... }
}
```

`pip:protocol_id` MUST бути присутнім. Верифікатор MUST відхилити фід з невідомим значенням.

Як обчислюється `pip:protocol_id`:
```
π_string    = "3.14159265358979323846264338327950288"
protocol_id = "pip/1.0/" + SHA256(π_string)[:8]
            = "pip/1.0/db8dc559"
```

Верифікація незалежно від специфікації:
```bash
echo -n "3.14159265358979323846264338327950288" | sha256sum
# → db8dc55940e6d40593c7003309b2b16d3dc34e03715d1e86a3ddcf951c863b90
```

### 23.3 Що входить у підпис (canonical JSON)

```json
{
  "invariant":            { ... },
  "localized":            { ... },
  "commerce":             { ... },
  "pip:pid":              "2QMbLiwWmfnoLDHB",
  "pip:prev_hash":        "sha256:0000...",
  "pip:product_nonce":    "handmade-zucchini-red-2026",
  "pip:protocol_id":      "pip/1.0/db8dc559",
  "pip:pubkey":           "base64url:O2onvM62...",
  "pip:seq":              1,
  "pip:vid":              1
}
```

**Що підписується.** Ed25519-підпис обчислюється над **UTF-8 байтами canonical JSON
рядка** наведеного payload (RFC 8032 — підписується саме повідомлення, а НЕ його хеш):

```
S             = canonical_json(signing_payload)        # рядок (§A.5, D.3)
pip:signature = "base64url:" + Ed25519.sign(UTF8(S), privkey)
```

**`signing_payload`** — це запис товару БЕЗ полів зовнішніх метаданих і презентації
(нижче). Усе решта **підписується** — `invariant`, `localized`, `commerce`, `sku_variants`
та `pip:`-ядро. Правило єдине (whitelist-через-blacklist): `signing_payload = record \ SIGNING_EXCLUDED`.
Producer додає поза підписом ЛИШЕ ключі з цього списку, тож верифікатор відтворює підписані
байти один-в-один. Вони MUST NOT входити в підпис:

| Виключене поле | Чому виключене |
|----------------|----------------|
| `pip:signature` | сам підпис (інакше рекурсія) |
| `pip:signed_at` | timestamp публікації, не частина даних товару |
| `pip:feed_hash` | похідне ВІД payload (див. §23.5) |
| `pip:feed_url` | місце розміщення фіду, не дані |
| `pip:transfer_from` | архівна позначка передачі власності |
| `pip:roles` | заявлена роль видавця (creator/manufacturer/dealer) — транспорт |
| `offers` | Schema.org-офер дилера (фактична ціна/наявність продажу) — §6.3/§10, не підписане виробником |

**Чому `pip:protocol_id` у підписі:** верифікатор v1.1 не може прийняти підпис від v2.0 як валідний для v1.1. Версія протоколу прив'язана до підпису математично, а не декларативно.

### 23.4 Алгоритм верифікації фіду

Позначення: `S = canonical_json(signing_payload)` — той самий рядок, що підписувався (§23.3).

```
Крок 1 (PID):       verify(pip:pid, pip:pubkey, pip:product_nonce) == TRUE?
                    НІ → REJECT: "PID derivation failed — not a valid PIP v2 PID"

Крок 2 (підпис):    Ed25519.verify( UTF8(S), pip:signature, pip:pubkey ) == TRUE?
                    НІ → REJECT: "invalid signature"
                    # Підпис перевіряється НАД S напряму, НЕ над його хешем (RFC 8032).

Крок 3 (feed_hash): pip:feed_hash == "sha256:" + SHA256( UTF8(S) )?
                    НІ → REJECT: "feed_hash mismatch"
                    # feed_hash — хеш ТИХ САМИХ байтів S, що й підпис.

Крок 4 (replay):    pip:seq > last_known_seq[pid]?
                    НІ → REJECT: "replay attack"

Крок 5 (ланцюг):    pip:prev_hash == stored_feed_hash[pid][seq-1]?
                    НІ → REJECT: "broken feed chain"

ACCEPT ✓ — математично верифікований фід
```

**Чому підпис і feed_hash — різні артефакти.** Підпис (Крок 2) доводить *авторство і
цілісність*. feed_hash (Крок 3) — публічний відбиток підписаних даних, який наступний фід
вкладає у `pip:prev_hash`, утворюючи незмінний ланцюг (§23.5). Обидва беруться над одним
рядком `S`, тому не можуть розійтися. *(Поширена помилка — перевіряти підпис «над
feed_hash»: це порушує RFC 8032 і несумісне з реалізаціями, що підписують повідомлення.)*

### 23.5 Hash chain — захист історії

`pip:feed_hash` фіду = `"sha256:" + SHA256(canonical_json(signing_payload))` — відбиток
підписаних даних саме цього фіду. Наступний фід вкладає це значення у `pip:prev_hash`:

```
seq=1: prev_hash = "sha256:" + "0"×64                         # genesis (§D.5)
seq=2: prev_hash = feed_hash(seq=1) = "sha256:"+SHA256(canonical_json(signing_payload₁))
seq=N: prev_hash = feed_hash(seq=N−1)
```

Прихована зміна будь-якої минулої версії змінює її feed_hash → розриває ланцюг (Крок 5
у §23.4) → виявляється автоматично. Так товар отримує незмінну, перевірювану історію.

---

<a name="24"></a>
## 24. Захист від спаму

### 24.1 Математичний захист (основний)

**PIDs що не проходять `verify()` ігноруються індексом.** Це головний антиспам.

Спамер може генерувати мільйони PIDs (це дешево) але:
- Без відповідного pubkey/nonce → verify() = FALSE → не в індексі
- З правильним алгоритмом але без веб-присутності → Web Trust ≈ 0 → невидимі

### 24.2 Rate limits за Access Level

| Access Level | PIDs / день | Вимога |
|-------------|-------------|--------|
| 1 (Unverified) | 100 | email підтверджений |
| 2 (Domain-verified) | 10 000 | DNS TXT або .well-known |
| 3 (Entity-verified) | необмежено | ЄДРПОУ / GS1 / LEI |

### 24.3 ZOMBIE PID

PID отримує статус `ZOMBIE` якщо:
- Access Level = 1
- `invariant` порожній або тільки назва
- Неактивний 30+ днів

ZOMBIE → видаляється через 7 днів (email попередження).

### 24.4 Behavioral detection

```
> 50 PIDs за 10 хвилин → rate limit
> 90% PIDs без invariant → quality_warning
1 IP реєструє > 10 акаунтів → abuse_suspected
```

### 24.5 Decentralized Deny Lists

**Концепція.** Аналог DNSBL (DNS Blocklists) для email-спаму. Відкриті публічні реєстри pubkeys і доменів зловмисників, які будь-який PIP-сумісний індекс може підписатись для автоматичного відхилення спам-трафіку.

**Формат deny list (GitHub-hosted JSON):**

```json
{
  "version": "1.0",
  "updated": "2026-06-12T00:00:00Z",
  "maintainer": "pip-protocol/deny-lists",
  "entries": [
    {
      "type": "pubkey",
      "value": "base64url:SPAMMER_PUBKEY_HERE",
      "reason": "mass_registration_abuse",
      "added": "2026-06-01",
      "expires": null
    },
    {
      "type": "domain",
      "value": "spam-feeds.example.com",
      "reason": "fake_products_feed",
      "added": "2026-06-02",
      "expires": "2026-12-02"
    },
    {
      "type": "pid_pattern",
      "value": "prefix:AAAA",
      "reason": "systematic_collision_attack",
      "added": "2026-06-05",
      "expires": null
    }
  ]
}
```

**Офіційний список:** `https://raw.githubusercontent.com/pip-protocol/deny-lists/main/global.json`

Підписаний Ed25519 ключем pip-protocol GitHub organization. Верифікація підпису обов'язкова перед застосуванням.

DENY_LIST_PUBKEY = "base64url:{БУДЕ_ЗАФІКСОВАНО_ПРИ_ПЕРШОМУ_ДЕПЛОЇ}"
> Публічний ключ pip-protocol org фіксується одноразово при першому деплої і є частиною специфікації.
> Зміна ключа = нова мінорна версія специфікації. Реалізації MUST верифікувати підпис deny list проти цього ключа.

> **📌 Статус: механізм зарезервовано, активується у Фазі 2.**
> Станом на v2.2 репозиторію `pip-protocol/deny-lists` ще не створено, а `DENY_LIST_PUBKEY`
> лишається плейсхолдером. Тому реалізація MUST NOT вважати недоступність deny list помилкою:
> за відсутності списку індекс працює так, ніби список порожній (fail-open), і це коректна
> поведінка до Фази 2.
> Причина відкладення навмисна: оскільки зміна `DENY_LIST_PUBKEY` тягне нову мінорну версію
> специфікації, ключ генерується **один раз**, коли з'явиться перший реальний випадок
> зловживання — а не наперед. Блокувати поки нікого.

**Правила застосування:**

```
1. Deny list завантажується кожні 6 годин (cron)
2. Підпис верифікується перед оновленням локальної копії
3. PID від заблокованого pubkey → не індексується, Web Trust = 0
4. Ping від заблокованого домену → відхиляється з 403
5. Локальний override: оператор індексу MAY мати власний allow-list
   який перекриває глобальний deny list для своїх довірених партнерів

Важливо: Deny list впливає на ІНДЕКСУВАННЯ, не на криптографію.
PID залишається математично валідним. Він просто не з'являється
у пошуку публічного індексу.
```

**Подати запит на додавання до deny list:**
```
GitHub Issues: pip-protocol/deny-lists/issues
Заявка MUST містити:
  - pubkey або домен
  - докази зловживання (скрипти, логи, timestamp)
  - очікуваний термін блокування
SLA розгляду: 48 годин для критичних, 7 днів для звичайних.
```

**I-037** Deny list MUST застосовуватись до нових ping/реєстрацій. Вже проіндексовані PIDs видаляються з індексу протягом наступного планового перерахунку Web Trust (TTL).

---

<a name="25"></a>
## 25. Ієрархія SKU / артикулів та варіанти

### sku_source ієрархія

| Рівень | Значення | Формат | Пріоритет |
|--------|----------|--------|-----------|
| `auto` | Системний | `A000042` | найнижчий |
| `manual` | Від продавця | довільний | вищий |
| `gtin` | Зі штрихкоду | `4820...` | ще вищий |
| `gid` | З глобального PIP реєстру | `G8Y2...` | найвищий |

Auto-SKU: `'A' + LPAD(id, 6, '0')` — генерується після INSERT.

---

### 25.1 Variant / ProductGroup модель

#### Концепція

PIP підтримує дворівневу ієрархію через `invariant.parent_pid`:

```
ProductGroup PID  ← батьківський (абстрактний товар)
    ↓ parent_pid
Variant PID       ← дочірній (конкретна варіація: розмір, колір, комплектація)
```

Приклад: футболка у трьох розмірах:

```json
// Батьківський PID — абстрактна група
{
  "pip:pid": "ShirtGroupX1mN4q",
  "invariant": { "material": "COTTON", "color": "RED" }
}

// Дочірні PIDs — конкретні варіації
{
  "pip:pid": "ShirtRedSmXXq2Tb",
  "invariant": { "parent_pid": "ShirtGroupX1mN4q", "material": "COTTON", "color": "RED", "size_code": "S", "gtin": "4820000000001" }
}
{
  "pip:pid": "ShirtRedMedXr3Vc",
  "invariant": { "parent_pid": "ShirtGroupX1mN4q", "material": "COTTON", "color": "RED", "size_code": "M", "gtin": "4820000000002" }
}
```

#### Правила (MUST / MUST NOT)

**I-038 Успадкування invariant.**
Дочірній PID MUST містити всі invariant поля батьківського PID з тими самими або сумісними значеннями. Конфлікт (батько: `color: RED`, дитина: `color: BLUE`) → `pip:variant_conflict: true` + адміністративне сповіщення.

**I-039 parent_pid MUST існувати.**
Реєстрація PID з непорожнім `parent_pid` → індекс MUST підтвердити існування батьківського PID. Якщо батько відсутній → `error: "parent_not_found"`. Циклічні посилання (A → B → A) MUST NOT бути прийняті.

**I-040 brand_owner_id успадковується.**
Дочірній PID MUST мати той самий `brand_owner_id` що і батьківський, АБО містити `pip:variant_brand_override: true`, підписаний privkey батьківського brand_owner.

**I-041 GTIN у варіантах.**
Кожна варіація SHOULD мати окремий GTIN (оскільки розміри/конфігурації відрізняються). Батьківська група MAY не мати GTIN. Наявність GTIN у варіанта не конфліктує з відсутністю у батька.

**I-042 Дилер і варіанти.**
Дилер MAY посилатись на конкретний дочірній PID (пріоритетно) або на батьківський PID (означає "продаю всю групу, конкретний варіант вибирається при замовленні"). У другому випадку dealer listing MUST містити `pip:variant_selector: ["ShirtRedSmXXq2Tb", "ShirtRedMedXr3Vc"]`.

**I-043 Максимальна глибина = 2.**
Варіант не може мати своїх варіантів. Якщо потрібна складніша ієрархія (group → colorway → size) — використовувати `additionalProperty`, не вкладені `parent_pid`.

#### Schema.org відображення

```json
// Батьківська група → @type: ProductGroup
{
  "@type": "ProductGroup",
  "@id": "https://openpip.org/p/ShirtGroupX1mN4q",
  "pip:pid": "ShirtGroupX1mN4q",
  "name": "Червона бавовняна футболка",
  "variesBy": ["size"],
  "hasVariant": [
    { "@id": "https://openpip.org/p/ShirtRedSmXXq2Tb" },
    { "@id": "https://openpip.org/p/ShirtRedMedXr3Vc" }
  ]
}

// Дочірня варіація → @type: Product
{
  "@type": "Product",
  "@id": "https://openpip.org/p/ShirtRedSmXXq2Tb",
  "pip:pid": "ShirtRedSmXXq2Tb",
  "name": "Червона бавовняна футболка (S)",
  "isVariantOf": { "@id": "https://openpip.org/p/ShirtGroupX1mN4q" },
  "size": "S",
  "gtin13": "4820000000001"
}
```

#### GET /p/{group_pid} для ProductGroup

Відповідь MUST містити масив `hasVariant` з URL-посиланнями на всі індексовані дочірні PIDs. Варіанти повертаються тільки як посилання (не вбудовано) — окремий GET для кожного.

```json
{
  "@type": "ProductGroup",
  "pip:pid": "ShirtGroupX1mN4q",
  "pip:variant_count": 3,
  "hasVariant": [
    "https://openpip.org/p/ShirtRedSmXXq2Tb",
    "https://openpip.org/p/ShirtRedMedXr3Vc",
    "https://openpip.org/p/ShirtRedLrgXs4Wd"
  ]
}
```

---

<a name="26"></a>
## 26. Architecture Decision Records

### ADR-R01: PID виводиться з pubkey через π-константу

**Рішення:** `pid = Base58(SHA256(PIP_CONSTANT + pubkey_hex + nonce))[0:16]`  
**Причина:** математична гарантія унікальності без центральної реєстрації; π-константа доводить відсутність бекдору; будь-хто верифікує без сервера  
**Відхилено:** UUIDv7 (вимагає реєстр для гарантії унікальності)

### ADR-R02: Web Trust Signal замість Trust Score

**Рішення:** WebTrust обчислюється на льоту з DNS + .well-known + веб-присутності  
**Причина:** не вимагає адміністратора; не купується; природній відбір  
**Відхилено:** stored Trust Score (centralization, gameable by admin)  
**Збережено:** Access Level (stored) для прав у реєстрі — окремо від Web Trust

### ADR-R03: DNS TXT замість centralized brand registry

**Рішення:** `_pip.{domain} TXT "pip1 k=ed25519 pubkey=<base64url-raw>"` (формат — §18.1)  
**Причина:** DNS під контролем власника; верифікується без центру; аналог DKIM/SPF  
**Відхилено:** таблиця verified_brands (single point of trust)

### ADR-015: GTIN collision = флаг, не автозлиття

**Рішення:** `pip:gtin_conflict: true` на обох + admin notification  
**Причина:** (1) abuse — будь-хто вставляє чужий GTIN щоб заморозити; (2) легітимні клони

### ADR-016: Три ролі власності

**Рішення:** `registered_by` + `manufacturer_id` + `brand_owner_id`  
**Причина:** один `owner_id` змішував три різних концепти

### ADR-017: DealerListing як перша class entity

**Рішення:** явна JSON схема з `@type: "pip:DealerListing"`  
**Причина:** dealer listing потребує чіткого lifecycle і validation rules

### ADR-018: LPN є публічним tracking номером, не PII

**Рішення:** PIP events містять pid + lpn + timestamp. Без PII клієнтів.  
**Причина:** PIP = product identity protocol, не order management. PII клієнтів — відповідальність дилера в їхній власній системі.

### ADR-019: Data Portability як обов'язковий інваріант

**Рішення:** I-029 — `GET /export/{owner_id}` MUST бути доступний завжди  
**Причина:** без цього "відкритий протокол" = vendor lock-in з відкритим лейблом

### ADR-020: Schema.org = публічний формат, invariant/localized = внутрішній

**Рішення:** публічний API завжди повертає Schema.org JSON-LD  
**Причина:** Google і маркетплейси не розуміють `invariant`/`localized` — нестандартні об'єкти

### ADR-021: Access Level ≠ Web Trust

**Рішення:** два незалежних виміри  
**Причина:** права в реєстрі (Access Level) і ринкова довіра (Web Trust) — різні речі; змішування перетворює права в купований актив

### ADR-022: openpip.org = CA + Index, не DNS Root

**Рішення:** openpip.org підтверджує ключі, надає індекс, але не є єдиним авторитетом  
**Причина:** π-константа як корінь дозволяє будь-кому підняти новий індекс

### ADR-023: Challenge проти сильних брендів вимагає документів

**Рішення:** Challenge проти `brand_owner` з Web Trust > 0.8 приймається тільки з документарними доказами  
**Причина:** захист від harassment-атак; ринковий сигнал = презумпція легітимності  
**Відхилено:** однакові правила для всіх незалежно від Web Trust Score

---

<a name="27"></a>
## 27. Інваріанти системи

```
I-001  PID незмінний після першої публікації підписаного фіду.
I-002  VID незмінний після використання в shipment або order.
I-003  LPN незмінний після присвоєння.
I-004  Events: тільки INSERT. Ніяких UPDATE або DELETE.
I-005  registered_by незмінний після першої реєстрації.
I-006  Shipments прив'язані до VID (product_version), не до PID напряму.
I-007  PIP не зберігає PII клієнтів. ShipmentEvents: pid + lpn + timestamp тільки.
       PII клієнтів — виключна відповідальність системи дилера.
       Конкретний список що MUST NOT з'являтись у підписаному payload:
         - ім'я отримувача
         - номер телефону
         - адреса доставки (вулиця, будинок, квартира)
         - email отримувача
         - IP адреса покупця
       В payload: тільки анонімний shipment_ref. PII в окремій таблиці —
       обнулюється без руйнування hash chain при GDPR erasure request.
I-008  Tenant не читає чужі product_pairs, statistics, inventory.
I-009  Global Products читаються публічно через GET /p/{pid}.
I-010  Canonical = PID з найвищим WebTrust серед verify()=TRUE PIDs для цього товару.
I-011  GTIN є matching SIGNAL. Collision = pip:gtin_conflict flag.
       Автоматичного злиття або заморожування MUST NOT бути.
I-012  Видалення = soft delete (archived_at). Дані зберігаються 90+ днів ПІСЛЯ архівації
       (окрема величина від 180-денного вікна deprecated→archived у §32.2).
       GET /export/{owner_id} доступний завжди — навіть при архівованому акаунті.
I-013  Публічний GET /p/{pid} MUST повертати Schema.org JSON-LD.
       Внутрішній формат (invariant/localized) MUST NOT з'являтися в публічній відповіді.
I-014  feed_version = SHA256[:8] від canonical_json internal format.
I-015  LPN = {CARRIER_PREFIX}-{WAYBILL}. Prefix реєструється в carrier_registry.
I-016  invariant поля не локалізуються. localized не є canonical фізичними даними.
I-017  AI-генеровані переклади: source="ai_generated". Не canonical. Перегенеровуються.
I-018  Web Trust = обчислюється з сигналів. Не зберігається фінальним числом.
       Зберігається: кешоване значення з TTL і timestamp обчислення.
I-019  pip:protocol_id MUST бути присутнім у кожному підписаному payload.
       Значення: "pip/1.0/" + SHA256("3.14159265358979323846264338327950288")[:8]
               = "pip/1.0/db8dc559"
       Верифікатор MUST відхилити фід з невідомим або відсутнім protocol_id.
       Це дозволяє v1 і v2 верифікаторам співіснувати без конфліктів.
I-020  Canonical JSON для підпису: RFC 8785 (JCS). Ключі лексикографічно.
I-021  pip:prev_hash незмінний після публікації. Розрив ланцюга = відхилення.
I-022  pip:seq монотонно зростає для кожного pid. Рівний або менший = replay = відхилення.
I-023  Публічний ключ: в реєстрі + опційно .well-known/pip-pubkey.json.
I-024  KeyRotation: підписується старим privkey. Якщо старий privkey недоступний —
       процедура відновлення через DNS TXT challenge (→ Розділ 30).
       Фіди підписані старим ключем залишаються валідними до явного відкликання
       (pip:key_revoked: true підписаний новим ключем після верифікації).
I-025  Dealer listing = окрема сутність. Зміни не модифікують PID record.
I-026  Dealer MUST NOT перевизначати invariant поля. Конфлікт = публічне попередження.
I-027  Auto-SKU = 'A' + LPAD(id, 6, '0'). Генерується після INSERT якщо sku NULL.
I-028  ZOMBIE PID (Access Level 1 + порожній invariant + 30+ днів неактивний) →
       видаляється через 7 днів після email попередження.
I-029  Будь-яка PIP-сумісна реалізація MUST надавати GET /export/{owner_id}
       що повертає повний Schema.org JSON-LD архів придатний для міграції.
       Доступний навіть при заблокованому акаунті.
I-030  DNS TXT _pip.{domain} верифікується при Access Level 2.
       Збіг pubkey в DNS і в pip:pubkey = верифікація пройдена автоматично.
I-031  Signing key реєструється під brand_owner_id.
       registered_by не надає підписного права якщо brand_owner_id відрізняється.
I-032  PID v2 MUST бути верифікований: Base58(SHA256(PIP_CONSTANT+pubkey_hex+nonce))[:16]==pid.
       Legacy PIDs (v1.x) не проходять цю перевірку, мають pip:pid_version="legacy".
I-033  PIDs що не проходять verify() ігноруються пошуковим індексом.
       Вони існують в реєстрі але Web Trust = 0, не відображаються в пошуку.
I-034  Dealer підписує свій listing окремою Ed25519 key парою (рекомендовано).
       Якщо dealer_key відсутній — listing прийнятий але позначений "unsigned listing".
       Для Access Level 2+ дилерів — підпис listing SHOULD (не MUST) бути присутнім.
I-035  Web Trust TTL за стадією зрілості PID:
       < 30 днів (новий):      перераховувати щодня
       30–180 днів (активний): перераховувати раз на 3 дні
       > 180 днів (зрілий):    перераховувати раз на тиждень
       Кешована версія завжди подається — без блокування запиту на live crawl.
I-036  Кодування pubkey:
       У підписаному фіді та API: base64url без padding, з префіксом "base64url:"
       У формулі derive_pid() і verify(): lowercase hex (64 символи)
       Конверсія: base64url → bytes(32) → hex — MUST виконуватись перед хешуванням.
       /verify endpoint: спершу зняти необов'язковий префікс "base64url:", далі
       автодетекція за довжиною решти (64=hex, 43-44=base64url) — §22, D.4b.
       У DNS TXT префікс заборонений: там кодування задає k= (§18.1).
I-037  Deny list перевіряється при кожному POST /register/ping і при індексуванні фіду.
       Deny list завантажується кожні 6 годин. Підпис deny list MUST бути верифікований.
I-038  Дочірній PID MUST містити всі invariant поля батьківського PID.
       Конфлікт → pip:variant_conflict: true.
I-039  parent_pid MUST посилатись на існуючий PID в індексі. Циклів MUST NOT бути.
I-040  Дочірній PID MUST мати той самий brand_owner_id що і батьківський,
       або pip:variant_brand_override: true підписаний батьківським privkey.
I-041  Варіанти SHOULD мати власний GTIN. Батьківська група MAY не мати GTIN.
I-042  Dealer listing на батьківський PID MUST містити pip:variant_selector.
I-043  Максимальна глибина ієрархії parent_pid: 2 рівні (group → variant).
       Варіант не може мати своїх варіантів.
I-044  /verify endpoint rate limit:
       100 req/хвилину per IP без auth
       10 000 req/хвилину з API-Key
       Stateless — кешування verify результату заборонено
       (verify завжди детерміністичний, але replay attack можливий без rate limit)

I-045  Fork detection (два фіди з однаковим seq від одного ключа):
       Якщо індекс бачить seq=N підписаний тим самим ключем двічі з різним вмістом:
         → зберігає обидва як "fork candidates"
         → вибирає фід з більшим feed_hash (лексикографічно, для детермінізму)
         → pub: pip:fork_detected: true
         → Admin notification: потенційна атака або помилка виробника
       Примітка: легітимний fork неможливий якщо privkey не скомпрометований.
       Fork = сигнал про компрометацію ключа → автоматичний запит KeyRotation.

I-046  Dealer notification при TransferComplete: публікується у Atom feed старого власника.

I-047  pip:status є частиною підписаного payload.

I-048  Перехід archived → active заборонений автоматично.

I-049  Кожен індивідуальний фід підписується окремо незалежно від структури файлів.

I-050  Crawler перевіряє /.well-known/pip/index.json при першому відвіданні домену з DNS TXT.

I-051  Коли контейнер заявляє власника (pip:owner_pubkey — §33 Варіанти B і C,
       §34 discovery_index), усі вкладені фіди MUST бути підписані саме цим
       ключем. Mismatch → фід ігнорується.
       Для pip:feed_type = "aggregate" (§33 Варіант D) власник не заявлений,
       тож правило не має до чого застосовуватись.

I-052  suggested_price/price_currency живуть в окремому ПІДПИСАНОМУ об'єкті `commerce`
       (сиблінг invariant/localized), а НЕ в invariant. Підписані → цілісність MSRP гарантована,
       АЛЕ оновлювані штатно (новий pip:seq, той самий pip:vid) — на відміну від invariant (§6.4).
       Орієнтир, НЕ зобов'язання. Фактична ціна продажу — завжди offers.price дилера.
       priceType мапиться на https://schema.org/MSRP.

I-053  Розширюваність: PID, pip:signature і feed_hash не залежать від набору полів. Нові поля
       додаються або в Field Registry (§3), або через additionalProperty з propertyID (URI).
       Додавання полів MUST NOT змінювати ядро чи версію протоколу.

I-054  Якірний домен = brand_owner_id, коли is_domain(brand_owner_id) (§8.2);
       інакше = pip:anchor_domain. Видавець MUST NOT емітити pip:anchor_domain,
       коли brand_owner_id уже є доменом — дублікат заборонений за побудовою.
       Верифікатор у цьому разі pip:anchor_domain НЕ читає, тож порушення
       правила не робить перевірку недетермінованою.
       Якщо якір не визначений — Web Trust сигнали 1 і 2 (§16.2) = 0
       (відома нерівність, ROADMAP RM-4; не дефект фіду).

I-055  Верифікатор MUST брати якірний домен ВИКЛЮЧНО з підписаної частини фіду.
       Значення з шапки бандла, з HTTP-заголовків, з pip:feed_url або з адреси,
       за якою файл знайдено, MUST бути проігноровані.

I-056  Верифікатор MUST NOT робити висновок про власника з того, ЗА ЯКОЮ АДРЕСОЮ
       знайдено файл. DNS TXT довільного домену не надає жодних прав: він лише
       відповідає на запитання, поставлене ПІДПИСАНИМ фідом.
       Напрямок завжди: фід → домен → DNS. Ніколи навпаки (§18.3).

I-057  pip:feed_type = "aggregate" (§33 Варіант D) — збірка фідів від РІЗНИХ
       власників (маркетплейс, дилерський каталог, дзеркало індексу).
       pip:owner_pubkey у шапці ВІДСУТНІЙ, тому I-051 не застосовується.
       Кожен вкладений фід MUST верифікуватись незалежно (§23.4) і сам
       повідомляє свого власника.
       Збирач MAY підписати ПЕРЕЛІК (pids + feed_hash) власним ключем — це
       засвідчує лише «я склав цей список» і прав на вміст не надає.
       Верифікатор MUST NOT приписувати авторство вмісту ключу збирача.

I-058  Шапка контейнера (§33 Варіанти B, C, D; §34 index.json) НЕ є авторитетною.
       Її значення MAY використовуватись лише як обмеження, що звіряється з
       підписаними даними, і MUST NOT — як джерело факту. Підписувати шапку не
       потрібно: усе, що в ній є, кожен вкладений фід повідомляє про себе сам.
```

---

<a name="28"></a>
## 28. Дорожня карта

### Фаза 0: Фундамент (✓ реалізовано в v1.x)
```
✓ PID генерація (legacy UUIDv7)
✓ Schema.org endpoint GET /p/{pid}
✓ Auto-SKU (sku_source ієрархія)
✓ Ed25519 підпис фіду
✓ Hash chain
```

### Фаза 1: π-модель (поточна)
```
□ Новий PID generation algorithm (v2, pubkey-derived)
□ verify() endpoint — stateless алгоритмічна перевірка
□ POST /register/ping — bootstrap endpoint
□ DNS TXT верифікація (Access Level 2 автоматично)
□ Web Trust Signal — перша версія (DNS + .well-known тільки)
□ Schema.org публічний API (трансляція з invariant/localized)
□ Три ролі власності (registered_by / manufacturer_id / brand_owner_id)
□ DealerListing formal schema
□ GET /export/{owner_id}
□ Legacy PID migration path
□ Deny Lists v1 (GitHub-hosted)
□ Variant/ProductGroup підтримка
□ Стандартний формат помилок API
□ Voluntary Ownership Transfer (Розділ 31)
□ PID Lifecycle States (Розділ 32)
□ Feed file structure / discovery (Розділи 33, 34)
□ Fork detection (I-045)
□ Search API — повний формат відповіді (Розділ 22.z)
□ Snapshot API format (Розділ 22.w)
```

### Фаза 2: Web Trust повна (2-4 місяці)
```
□ Crawling для Schema.org web presence сигналу
□ Wikipedia mention detection
□ DA/PageRank інтеграція
□ Web Trust TTL кешування
□ LPN автогенерація + QR-код
□ Carrier Registry відкритий GitHub repo
□ Challenge mechanism (brand_owner change) — Розділ 29
□ KeyRotation з DNS TXT fallback — Розділ 30
□ Web Trust calibration (перші реальні дані → уточнення ваг)
```

### Фаза 3: Відкритий стандарт (6-12 місяців)
```
□ Специфікація на openpip.org/spec
□ Публічний snapshot реєстру (щомісяця)
□ IPFS hosting для фідів
□ OpenAPI 3.0 специфікація
□ Партнерство GS1 Ukraine
□ ISO/W3C submission (DID або пов'язаний стандарт)
```

### Фаза 4: Екосистема (1-3 роки)
```
□ Інші SaaS реалізують протокол
□ Federated index — кілька рівноправних індексів
□ Відокремлення реєстру як NGO / кооператив
```

---

<a name="29"></a>
## 29. Challenge Mechanism

### 29.1 Призначення

Challenge механізм дозволяє легітимному власнику бренду або виробнику передати `brand_owner_id` від поточного власника до себе. Це необхідно в сценаріях:

- Дилер зареєстрував PID першим (`registered_by = dealer_x`), але реальний виробник хоче взяти контроль
- Бренд змінив власника внаслідок угоди або реорганізації
- Перший реєстратор втратив доступ або більше не активний

### 29.2 Три рівні challenge

**Рівень 1: DNS Challenge (автоматичний, для Access Level 2)**

Виробник публікує спеціальний DNS TXT запис що підтверджує претензію:

```
_pip-claim.yourdomain.com  TXT  "pip1-claim pid=AB82KD91XQ2Wp7Hk claimant_pubkey=BASE64URL_PUBKEY reason=manufacturer_verified"
```

Система автоматично:
1. Виявляє DNS TXT запис з `pip1-claim`
2. verify(pid, claimant_pubkey, підходящий nonce) == TRUE?
3. Перевіряє що `claimant_pubkey` не є поточним `pip:pubkey` (тобто інша сторона)
4. Порівнює Domain Authority заявника (поточний власник) і претендента
5. Якщо Web Trust претендента > Web Trust поточного власника → **автоматичний transfer**
6. Якщо рівні або нижчі → **escalate to Level 2**

SLA: перевіряється протягом 24 годин.

---

**Рівень 2: Документарний challenge (ручний, SLA 7 днів)**

```
POST /register/challenge
Content-Type: application/json
Authorization: Bearer {API_KEY}

{
  "pid":              "AB82KD91XQ2Wp7Hk",
  "claim_type":       "brand_owner",
  "claimant_id":      "keramika.ua",
  "claimant_pubkey":  "base64url:NEW_OWNER_PUBKEY",
  "evidence_type":    "gtin_gs1",
  "evidence_url":     "https://www.gs1.org/services/verified-by-gs1?gtin=...",
  "evidence_note":    "GS1 підтверджує що GTIN 4820... належить keramika.ua",
  "dns_claim_record": "_pip-claim.keramika.ua TXT pip1-claim pid=AB82KD91XQ2Wp7Hk ..."
}
```

Прийнятні типи доказів (`evidence_type`):
| Тип | Опис | Вага |
|-----|------|------|
| `gtin_gs1` | GS1 Verified підтверджує GTIN | Висока |
| `edrpou_match` | ЄДРПОУ збігається з brand_owner_id | Середня |
| `trademark_cert` | Свідоцтво на торговельну марку | Висока |
| `court_order` | Судове рішення | Найвища |
| `manufacturer_letter` | Офіційний лист від виробника | Середня |

**Відповідь на challenge:**
```json
{
  "challenge_id": "CHG-2026-001234",
  "status":       "pending_review",
  "pid":          "AB82KD91XQ2Wp7Hk",
  "sla_deadline":  "2026-06-19T10:00:00Z",
  "reviewer":     "admin@openpip.org",
  "current_owner_notified": true
}
```

Поточний власник отримує email із запрошенням надати заперечення протягом 48 годин.

---

**Рівень 3: Арбітраж (SLA 30 днів)**

Якщо обидві сторони надали документи і рішення не очевидне:
- Справа передається до незалежної арбітражної комісії (буде створена на Фазі 3)
- До Фази 3: рішення ухвалює openpip.org admin з публічним обґрунтуванням
- Обидві сторони MAY апелювати протягом 14 днів

### 29.3 Результати challenge

```
APPROVED → brand_owner_id змінюється на claimant_id
           Старий власник отримує 7 днів grace period
           pip:ownership_transferred_at зафіксовано в events

REJECTED → pip:challenge_rejected_at + публічна причина
           Претендент може подати апеляцію

WITHDRAWN → претендент відкликав заявку
```

### 29.4 Захист від abuse

- Один PID: максимум 3 відкриті challenge одночасно
- Невдалий challenge без доказів → тимчасовий ban претендента на 30 днів
- Challenge на чужий бренд без доказів → флаг abuse_suspected
- ADR-023: Challenge не може бути ініційований проти brand_owner з Web Trust > 0.8 без документарних доказів

---

<a name="30"></a>
## 30. KeyRotation Procedure

### 30.1 Нормальна ротація (старий ключ доступний)

**Крок 1:** Виробник генерує нову Ed25519 ключову пару.

**Крок 2:** Виробник створює `KeyRotation` event і підписує його СТАРИМ privkey:

```json
{
  "pip:event_type":   "KeyRotation",
  "pip:pid":          "2QMbLiwWmfnoLDHB",
  "pip:old_pubkey":   "base64url:O2onvM62...",
  "pip:new_pubkey":   "base64url:NEW_PUBKEY_HERE",
  "pip:rotated_at":   "2026-06-12T15:00:00Z",
  "pip:seq":          2,
  "pip:prev_hash":    "sha256:HASH_OF_SEQ_1",
  "pip:reason":       "scheduled_rotation",
  "pip:signature":    "base64url:SIG_BY_OLD_KEY"
}
```

**Крок 3:** Виробник публікує оновлений фід підписаний НОВИМ privkey (seq=3).

**Крок 4:** POST /register/ping — індекс отримує обидва документи і верифікує ланцюг.

**Крок 5:** Всі майбутні фіди підписуються новим privkey. Dealer listings отримують сигнал про зміну ключа (підписний орган змінився).

**Підтримка старих фідів:** Фіди підписані старим ключем залишаються валідними як архівні записи. Поточний канонічний фід — тільки той що підписаний новим ключем.

---

### 30.2 Emergency ротація (старий ключ ВТРАЧЕНИЙ або скомпрометований)

Це критична ситуація. Без старого privkey автоматична ротація неможлива. Використовується DNS TXT fallback.

**Крок 1: Публікація DNS emergency claim**

```
_pip-emergency.yourdomain.com  TXT  "pip1-emergency pid=2QMbLiwWmfnoLDHB new_pubkey=BASE64URL_NEW_PUBKEY reason=key_lost timestamp=2026-06-12T15:00:00Z"
```

**Крок 2: Повідомлення реєстру**

```
POST /register/key-emergency
{
  "pid":             "2QMbLiwWmfnoLDHB",
  "new_pubkey":      "base64url:NEW_PUBKEY",
  "dns_domain":      "maria-studio.ua",
  "reason":          "key_lost",
  "contact_email":   "admin@maria-studio.ua"
}
```

**Крок 3: Верифікація індексом (автоматична)**

```
1. dig TXT _pip-emergency.maria-studio.ua
2. Знаходить запис з новим pubkey
3. Перевіряє чи домен maria-studio.ua == ЯКІРНИЙ ДОМЕН останнього валідного
   фіду цього PID, обчислений за §18.3 з його ПІДПИСАНОЇ частини.
   MUST NOT братися з pip:feed_url, з шапки бандла чи з адреси розміщення (I-055).
4. Якщо так → 24-годинний "cooling period" (захист від race attack)
5. Поточний власник отримує email з попередженням
6. Якщо протягом 24 годин не надійшло заперечення → нові фіди приймаються з новим ключем
7. Старі фіди маркуються: pip:key_rotation_emergency: true
```

**Крок 4: Повторна верифікація**

Після emergency ротації виробник SHOULD пройти повторну верифікацію Access Level (DNS TXT або документарну) протягом 30 днів.

---

### 30.3 SLA і відповідальність

| Подія | SLA | Відповідальний |
|-------|-----|----------------|
| Нормальна ротація (підтверджена старим ключем) | Негайно | Автоматично |
| Emergency ротація (DNS fallback) | 24 годинний cooling period | Автоматично |
| Emergency ротація (без DNS) | 7 днів manual review | openpip.org admin |
| Скомпрометований ключ (зловмисник вже підписує) | Пріоритетний manual review 48h | admin + challenge |

**Захист від атаки під час emergency ротації:**

Якщо зловмисник намагається провести emergency ротацію на свій ключ:
- Він MUST контролювати DNS домен виробника → інакше підтвердження неможливе
- Контроль DNS домену = те саме що контролювати сайт виробника → прийнятний доказ

Єдиний вектор атаки: зловмисник заволодів і DNS доменом, і хоче замінити PIP ключ. Захист: поточний власник отримує email і має 24 години на заперечення.

### 30.4 KeyRotation events у SQL

```sql
CREATE TABLE key_rotation_events (
  id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  pid             CHAR(16)        NOT NULL,
  old_pubkey      VARCHAR(128)    NOT NULL,
  new_pubkey      VARCHAR(128)    NOT NULL,
  rotation_type   ENUM('normal','emergency_dns','emergency_manual') NOT NULL,
  signed_by       ENUM('old_key','dns_verification','admin') NOT NULL,
  reason          VARCHAR(255)    NULL,
  cooling_until   DATETIME(3)     NULL,
  completed_at    DATETIME(3)     NULL,
  created_at      DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  KEY idx_pid (pid)
) ENGINE=InnoDB;
```

---

<a name="nft"></a>
## NFT-аналогія (передмова до Розділу 31: передача власності)

### Як працювали NFT (ERC-721)

```
ownerOf(tokenId)             → хто власник зараз
transferFrom(from, to, id)   → передача (атомарна, on-chain)
approve(to, id)              → дозвіл третьому передати
getApproved(id)              → хто має право передати зараз
```

Ключова властивість: передача = транзакція підписана поточним власником,
записана в незмінний блокчейн, верифікована смарт-контрактом.
Новий власник отримує токен автоматично (без згоди).

### Що PIP бере від NFT

```
PID            = tokenId      (унікальний ідентифікатор)
privkey/pubkey = wallet keys  (контроль: доказ права підписувати)
brand_owner_id = людиночитабельна назва власника (НЕ адреса — §8.2)
hash chain     = blockchain   (незмінна історія подій)
ownerOf()      = GET /p/{pid} (хто brand_owner_id зараз)
```

### Чим PIP відрізняється від NFT (і чому)

| | ERC-721 | PIP |
|---|---------|-----|
| Передача | Атомарна (on-chain) | Двокрокова (offer+accept) |
| Посередник | Смарт-контракт | Індекс (опційно) |
| Приймач мусить погодитись | Ні | **Так** (захист від спам-передач) |
| Незмінна istorія | Блокчейн | Hash chain у фіді |
| Вартість передачі | Gas fee | Безкоштовно |
| Глобальна відповідь на "хто власник" | Блокчейн (єдина правда) | Math: підпис + hash chain |

**Чому двокрокова передача:**
- NFT можна надіслати на будь-яку адресу без дозволу → власник отримує чужі токени
- PIP: якщо передача без згоди — будь-хто може "передати" твій PID
  небажаному власнику → потрібен TransferAccept
- Плюс: вікно очікування (`offer_expires`, типово 30 днів — §31.5) дає час на перевірку
  легітимності. («escrow» — лише за аналогією: актив не блокується в депозит.)

---

<a name="31"></a>
## Розділ 31: Voluntary Ownership Transfer

### 31.1 Призначення

Добровільна передача `brand_owner_id` від поточного власника новому.
Ініціюється поточним власником, потребує згоди нового власника.

Сценарії:
- Майстер продає бренд або лінійку продуктів
- Виробник передає марку дистриб'ютору
- Компанія реорганізується, змінює юридичну особу
- PForm передає PIDs клієнту при відключенні

**Відмінність від Challenge (Розділ 29):**
- Challenge = примусова передача на основі доказів (adversarial)
- Transfer = добровільна кооперативна передача обома сторонами

---

### 31.2 Учасники і ролі

```
Sender   = поточний brand_owner (має privkey)
Receiver = новий власник (має свою Ed25519 key pair)
Index    = опційний фасилітатор (не обов'язковий для математики)
```

---

### 31.3 Протокол передачі (3 кроки)

#### Крок 1: TransferOffer (підписаний Sender)

Sender публікує `TransferOffer` event у своєму фіді:

```json
{
  "pip:event_type":       "TransferOffer",
  "pip:pid":              "2QMbLiwWmfnoLDHB",
  "pip:sender_pubkey":    "base64url:CURRENT_OWNER_PUBKEY",
  "pip:receiver_pubkey":  "base64url:NEW_OWNER_PUBKEY",
  "pip:offer_id":         "xfer-2QMbLiwWmfnoLDHB-20260612-001",
  "pip:offer_expires":    "2026-07-12T00:00:00Z",
  "pip:transfer_note":    "Передача бренду Майстерня Марії → Кераміка Нова",
  "pip:seq":              5,
  "pip:prev_hash":        "sha256:...",
  "pip:protocol_id":      "pip/1.0/db8dc559",
  "pip:pubkey":           "base64url:CURRENT_OWNER_PUBKEY",
  "pip:signature":        "base64url:SIG_BY_SENDER_PRIVKEY"
}
```

Після публікації: PID переходить у стан `pip:status: "pending_transfer"`.

**Що може Sender під час pending_transfer:**
- ✅ Публікувати нові фіди (оновлення product data)
- ✅ Скасувати offer: `TransferCancel` event
- ❌ Ініціювати іншу передачу (до вирішення поточної)

**Що може Receiver під час pending_transfer:**
- ✅ Прийняти: `TransferAccept`
- ✅ Відхилити: `TransferReject`
- ❌ Публікувати фіди для цього PID (ще не власник)

---

#### Крок 2: TransferAccept (підписаний Receiver)

Receiver публікує `TransferAccept` у своєму фіді (або надсилає через API):

```json
{
  "pip:event_type":       "TransferAccept",
  "pip:pid":              "2QMbLiwWmfnoLDHB",
  "pip:offer_id":         "xfer-2QMbLiwWmfnoLDHB-20260612-001",
  "pip:receiver_pubkey":  "base64url:NEW_OWNER_PUBKEY",
  "pip:sender_pubkey":    "base64url:CURRENT_OWNER_PUBKEY",
  "pip:accepted_at":      "2026-06-15T10:00:00Z",
  "pip:new_feed_url":     "https://keramika-nova.ua/.well-known/pip/2QMbLiwWmfnoLDHB.json",
  "pip:seq":              1,
  "pip:protocol_id":      "pip/1.0/db8dc559",
  "pip:pubkey":           "base64url:NEW_OWNER_PUBKEY",
  "pip:signature":        "base64url:SIG_BY_RECEIVER_PRIVKEY"
}
```

**Верифікація Accept (індекс перевіряє автоматично):**
```
1. offer_id знайдений і ще active?
2. pip:receiver_pubkey у Accept === pip:receiver_pubkey у Offer?
3. Ed25519 підпис Accept валідний?
4. Offer ще не expired?
→ Якщо всі 4 = TRUE → transfer виконується
```

---

#### Крок 3: Completion (індекс або самоверифікація)

```
brand_owner_id    → оновлюється до brand_owner_id нового власника (стабільний рядок)
pip:pubkey        → оновлюється до receiver_pubkey (base64url) — новий контролюючий ключ
pip:status        → "active"
pip:transfer_from → зберігається як архівний запис
feed_url          → оновлюється до pip:new_feed_url з Accept

Подія записується:
pip:event_type:   "TransferComplete"
pip:transferred_at: "2026-06-15T10:01:00Z"
pip:offer_id:     "xfer-2QMbLiwWmfnoLDHB-20260612-001"
```

**Без індексу (peer-to-peer верифікація):**
Будь-хто може верифікувати передачу математично:
```
verify(pid, sender_pubkey, nonce) == TRUE → Sender мав право
Ed25519.verify(offer_payload, sender_sig, sender_pubkey) == TRUE → Offer легітимний
Ed25519.verify(accept_payload, receiver_sig, receiver_pubkey) == TRUE → Accept легітимний
offer_id у Offer === offer_id у Accept → це відповідь на конкретний Offer
→ Передача математично доведена, без потреби в індексі
```

---

### 31.4 TransferCancel і TransferReject

**TransferCancel** — Sender скасовує пропозицію до Accept:
```json
{
  "pip:event_type": "TransferCancel",
  "pip:offer_id":   "xfer-2QMbLiwWmfnoLDHB-20260612-001",
  "pip:pid":        "2QMbLiwWmfnoLDHB",
  "pip:pubkey":     "base64url:CURRENT_OWNER_PUBKEY",
  "pip:signature":  "base64url:SIG"
}
```

**TransferReject** — Receiver відхиляє пропозицію:
```json
{
  "pip:event_type":  "TransferReject",
  "pip:offer_id":    "xfer-2QMbLiwWmfnoLDHB-20260612-001",
  "pip:pid":         "2QMbLiwWmfnoLDHB",
  "pip:pubkey":      "base64url:NEW_OWNER_PUBKEY",
  "pip:reject_reason": "не наш бренд",
  "pip:signature":   "base64url:SIG"
}
```

Після Cancel або Reject: PID повертається до `pip:status: "active"` у попередного власника.

---

### 31.5 Expired offer

Якщо `pip:offer_expires` настав без Accept/Reject:
```
pip:status повертається до "active"
pip:offer_expired_at: "2026-07-12T00:00:00Z"
Новий Offer можна ініціювати одразу
```

---

### 31.6 Dealer notification при transfer

**I-046:** При завершенні TransferComplete індекс MUST опублікувати подію у Atom feed власника:

```xml
<entry>
  <id>pip:transfer:2QMbLiwWmfnoLDHB:20260615</id>
  <title>PID 2QMbLiwWmfnoLDHB transferred to new owner</title>
  <updated>2026-06-15T10:01:00Z</updated>
  <pip:event_type>TransferComplete</pip:event_type>
  <pip:pid>2QMbLiwWmfnoLDHB</pip:pid>
  <pip:old_brand_owner>maria-studio.ua</pip:old_brand_owner>
  <pip:new_brand_owner>keramika-nova.ua</pip:new_brand_owner>
  <pip:new_feed_url>https://keramika-nova.ua/.well-known/pip/2QMbLiwWmfnoLDHB.json</pip:new_feed_url>
</entry>
```

Дилери що підписались на feed/{old_brand_owner} автоматично отримують сповіщення.
Їх existing dealer listings залишаються валідними (посилаються на PID, не на brand_owner).
Dealer listings SHOULD бути оновлені новим власником протягом 30 днів.

---

### 31.7 SQL для transfer events

```sql
CREATE TABLE pip_transfer_events (
  id               BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  offer_id         VARCHAR(128)    NOT NULL UNIQUE,
  pid              CHAR(16)        NOT NULL,
  sender_pubkey    VARCHAR(128)    NOT NULL,
  receiver_pubkey  VARCHAR(128)    NOT NULL,
  status           ENUM('pending','completed','cancelled','rejected','expired')
                   NOT NULL DEFAULT 'pending',
  offer_note       VARCHAR(512)    NULL,
  offer_created_at DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  offer_expires    DATETIME(3)     NOT NULL,
  completed_at     DATETIME(3)     NULL,
  cancelled_at     DATETIME(3)     NULL,
  rejected_at      DATETIME(3)     NULL,
  reject_reason    VARCHAR(256)    NULL,
  new_feed_url     VARCHAR(500)    NULL,
  KEY idx_pid     (pid),
  KEY idx_status  (status),
  KEY idx_expires (offer_expires)
) ENGINE=InnoDB;
```

---

### 31.8 API endpoints для Transfer

| Method | Path | Опис |
|--------|------|------|
| `POST` | `/p/{pid}/transfer/offer` | Ініціювати TransferOffer |
| `POST` | `/p/{pid}/transfer/accept` | Прийняти (Receiver) |
| `POST` | `/p/{pid}/transfer/reject` | Відхилити (Receiver) |
| `DELETE` | `/p/{pid}/transfer/{offer_id}` | Скасувати (Sender) |
| `GET` | `/p/{pid}/transfer/pending` | Поточний pending offer (якщо є) |

---

<a name="32"></a>
## Розділ 32: PID Lifecycle States

### 32.1 Стани і переходи

```
[draft] → [active] → [deprecated] → [archived]
                ↓
          [pending_transfer] → [active] (новий власник)
                            → [active] (старий, якщо cancel/reject/expire)
```

| Стан | pip:status | Хто бачить | Можна редагувати | Dealer listing |
|------|-----------|------------|-----------------|----------------|
| `draft` | `"draft"` | Тільки owner через API | ✅ | ❌ |
| `active` | `"active"` | Всі | ✅ | ✅ |
| `pending_transfer` | `"pending_transfer"` | Всі (read only) | ❌ sender | ❌ новий |
| `deprecated` | `"deprecated"` | Всі (з банером) | ⚠️ (тільки successor_pid) | ❌ нові |
| `archived` | `"archived"` | API + прямий URL | ❌ | ❌ |

### 32.2 Правила переходів

**draft → active:**
- Власник підписує фід з `pip:status: "active"`
- Індекс індексує публічно

**active → deprecated:**
- Власник підписує фід з:
  ```json
  "pip:status": "deprecated",
  "pip:deprecated_at": "2026-06-12T00:00:00Z",
  "pip:deprecation_reason": "replaced_by_new_model",
  "pip:successor_pid": "NewModelPIDXYt5p"
  ```
- PID залишається доступним у пошуку з банером "Цей товар застарів. Новий варіант: `NewModelPIDXYt5p`"
- Dealer listings для deprecated PID можуть залишатись (дилер продає залишки)

**deprecated → archived:**
- Автоматично: через 180 днів після deprecated_at без дилерських замовлень (вікно ДО
  архівації; строк зберігання даних ПІСЛЯ архівації — окремо, I-012)
- Або вручну: власник підписує `pip:status: "archived"`
- Archived PID: виключається з пошуку, але GET /p/{pid} повертає дані зі статусом 410

**active → archived (прямо):**
- Тільки для ZOMBIE cleanup (I-028) або за заявкою власника
- Для захисту від DoS: archived PID не можна "відродити" без manual review

**Deleted (не є станом, але важливо):**
- PID НІКОЛИ не видаляється з hash chain — це порушить ланцюг
- "Видалення" = archived_at заповнений + GET /p/{pid} → 410 Gone

### 32.3 pip:status у підписаному фіді

```json
{
  "pip:pid":    "2QMbLiwWmfnoLDHB",
  "pip:status": "active",
  "pip:seq":    1
}
```

Допустимі значення: `"draft"`, `"active"`, `"pending_transfer"`, `"deprecated"`, `"archived"`

**I-047:** `pip:status` є частиною підписаного payload (включається в canonical JSON перед підписом).
**I-048:** Перехід `archived → active` ЗАБОРОНЕНИЙ автоматично. Тільки через manual review + новий pip:seq.

### 32.4 Дві РІЗНІ машини станів — не плутати

PIP оперує двома незалежними станами на різних рівнях. Вони НЕ взаємозамінні:

| Вимір | Поле | Значення | Рівень | У підписаному фіді? |
|-------|------|----------|--------|---------------------|
| Стан **PID** (товар як сутність) | `pip:status` | lowercase: `draft` / `active` / `pending_transfer` / `deprecated` / `archived` | протокол (§32) | ✅ так (I-047) |
| Стан **версії** (VID — набір фізданих) | `product_versions.state` | UPPERCASE: `DRAFT` / `READY` / `ACTIVE` / `ARCHIVED` | внутрішня БД реалізації (Додаток B) | ❌ ні |

- **`pip:status`** описує життєвий цикл *самого PID* у мережі/індексі. Канонічний,
  публічний, підписується, верифікується.
- **`product_versions.state`** описує, як *конкретна версія* фізичних характеристик (VID,
  §12) готується всередині системи виробника. `READY` = версія підготовлена, але ще не
  опублікована як активна. Це деталь реалізації — у фід і підпис НЕ входить, на
  верифікацію PID не впливає.

**Правило іменування (щоб не плутати):** `pip:status` — завжди lowercase і лише п'ять
значень із §32.3; `product_versions.state` — завжди UPPERCASE. Збіг слів
(`active` / `ACTIVE`) випадковий — це різні домени значень на різних рівнях.

---

<a name="33"></a>
## Розділ 33: Feed File Structure

### 33.1 Питання: один файл чи кілька?

**Відповідь:** Обидва варіанти підтримуються:

**Варіант A: Один файл = один PID (рекомендовано)**
```
/.well-known/pip/2QMbLiwWmfnoLDHB.json   ← один підписаний фід
/.well-known/pip/AB82KD91XQ2Wp7Hk.json   ← ще один
```
Простіший, незалежний ланцюг для кожного PID.

**Варіант B: Owner feed — один файл для всіх PIDs власника**
```
/.well-known/pip/owner.json        ← список всіх PIDs цього ключа
```
```json
{
  "pip:feed_type":  "owner_index",
  "pip:pubkey":     "base64url:OWNER_PUBKEY",
  "pip:pids": [
    {
      "pid":      "2QMbLiwWmfnoLDHB",
      "feed_url": "https://domain.com/.well-known/pip/2QMbLiwWmfnoLDHB.json",
      "updated":  "2026-06-12T00:00:00Z"
    },
    {
      "pid":      "AB82KD91XQ2Wp7Hk",
      "feed_url": "https://domain.com/.well-known/pip/AB82KD91XQ2Wp7Hk.json",
      "updated":  "2026-06-11T12:00:00Z"
    }
  ],
  "pip:signature": "base64url:SIG_OF_CANONICAL_LIST"
}
```

**Варіант C: Один файл = всі PIDs власника (bundled)**
```
/.well-known/pip/owner-bundle.json ← всі підписані фіди в масиві
```
```json
{
  "pip:feed_type": "bundle",
  "pip:pubkey":    "base64url:OWNER_PUBKEY",
  "pip:feeds": [
    { /* повний підписаний фід для 2QMbLiwWmfnoLDHB */ },
    { /* повний підписаний фід для AB82KD91XQ2Wp7Hk */ }
  ]
}
```

**Варіант D: Aggregate — фіди від РІЗНИХ власників**
```
/catalog/aggregate.json            ← маркетплейс, дилерський каталог, дзеркало індексу
```
```json
{
  "pip:feed_type": "aggregate",
  "pip:feeds": [
    { /* повний підписаний фід власника А — pip:pubkey власника А */ },
    { /* повний підписаний фід власника Б — pip:pubkey власника Б */ }
  ]
}
```

Варіанти B і C — це каталог **одного** ключа, і I-051 вимагає від них однорідності. Варіант D
покриває збірку з товарами кількох виробників, яка інакше відхилялась би за I-051, а не за
математикою.

**Відмінність — рівно одна: у Варіанті D `pip:owner_pubkey` ВІДСУТНІЙ.** Саме заявлений
власник і робить I-051 застосовним; там, де ніхто себе власником не оголосив, немає й
розбіжності, яку можна порушити. Тому `aggregate` не потребує послаблення I-051 — він просто
не потрапляє в його дію.

Правила (I-057):
- Кожен вкладений фід верифікується **незалежно** (§23.4) і сам повідомляє свого власника
  через `pip:pubkey` і `brand_owner_id`.
- Збирач MAY підписати **перелік** (`pids` + `feed_hash`) власним ключем. Це засвідчує рівно
  одне: «я склав цей список». Прав на вміст воно не надає ніколи.
- Верифікатор MUST NOT приписувати авторство вмісту ключу збирача; UI MUST показувати
  справжнього власника кожної позиції.

**Чому це не діра.** Копіювання чужого підписаного запису до своєї збірки дозволене і не є
атакою: запис назавжди лишається підписаним чужим ключем і при перевірці показує справжнього
власника. Привласнити його не можна — PID виводиться з ключа (§4.2), тож підміна ключа дає
**інший** PID.

**Рекомендація:** Варіант A для < 10 PIDs. Варіант B + A для > 10 PIDs.
Варіант C тільки для batch upload/sync. Варіант D — лише для збірок від різних власників.

**I-049:** Незалежно від варіанту, підписується кожний індивідуальний фід окремо. Список у Варіанті B підписаний окремо і є довідковим, не авторитетним.

**Шапка контейнера — довідкова, не авторитетна (I-058).** Ані у Варіанті C, ані в D шапка не
підписана, і підписувати її не потрібно: усе, що в ній є, кожен вкладений фід уже повідомляє
про себе сам. Тому будь-яке значення з шапки MAY використовуватись **лише як обмеження, яке
звіряється з підписаними даними** — і ніколи як джерело факту. Так уже влаштований I-051:
`pip:owner_pubkey` у шапці не *встановлює* власника, а задає умову, якій підписані фіди
мусять відповідати; невідповідні ігноруються. Довіряти шапці як факту — це рівно та помилка
атрибуції, що описана в §18.3.

---

<a name="34"></a>
## Розділ 34: Feed Discovery (без ping)

### 34.1 Три шляхи потрапити в індекс

**Шлях 1: POST /register/ping (активний, рекомендовано)**
Виробник сам повідомляє. Найшвидший (< 1 хвилина до індексування).

**Шлях 2: DNS TXT crawl (пасивний)**
Індекс краулить DNS TXT `_pip.*` для популярних доменів (> DA 20) раз на тиждень.
Запис (§18.1) містить лише ключ — ні PID, ні `feed_url` у ньому немає. Знайшовши запис,
краулер переходить до Шляху 3 і бере PID-и з `index.json` (I-050).

**Шлях 3: /.well-known/pip/index.json (пасивний, для self-hosted)**

Файл `index.json` у `.well-known/pip/` повідомляє кравлеру про всі PIDs домену:

```json
{
  "pip:feed_type":    "discovery_index",
  "pip:domain":       "maria-studio.ua",
  "pip:pubkey":       "base64url:OWNER_PUBKEY",
  "pip:index_updated": "2026-06-12T00:00:00Z",
  "pip:pids": [
    "2QMbLiwWmfnoLDHB",
    "AB82KD91XQ2Wp7Hk"
  ],
  "pip:feed_base_url": "https://maria-studio.ua/.well-known/pip/",
  "pip:signature":    "base64url:SIG"
}
```

Кравлер читає `https://{domain}/.well-known/pip/index.json` для кожного нового домену що трапляється (з web crawl, зворотніх посилань, тощо).

**I-050:** Crawler MUST перевіряти `index.json` при першому відвіданні будь-якого домену де є `_pip.` DNS TXT запис.
**I-051:** `index.json` підписується тим самим ключем що й окремі PIDs. Mismatch pubkey → ігнорується.
Це стосується структур, які **заявляють власника**: `discovery_index` (§34), `owner_index`
(§33 Варіант B), `bundle` (§33 Варіант C). Для `aggregate` (§33 Варіант D) власник не
заявлений, тож правило не діє — кожен фід перевіряється окремо (I-057).

### 34.2 Crawler TTL

```
Новий PID (< 7 днів):    crawl кожні 6 годин
Активний (7–180 днів):   crawl раз на день
Зрілий (> 180 днів):     crawl раз на тиждень
Deprecated:              crawl раз на місяць (тільки для архіву)
Archived:                не crawl (статичний запис)
```

---

## Відкриті питання (Open — v2.2)

Порівняно з v2.0.1 всі критичні прогалини закриті. Залишаються тільки питання що потребують реальних даних:

**[OPEN-1] Ваги Web Trust формули**
Поточні значення (35%/25%/20%/12%/8%) — v1.0-alpha апроксимація. Після 3+ місяців роботи системи будуть відкалібровані на реальних даних. Версія формули: `pip:web_trust_version: "1.0-alpha"`. Процес калібрування: публічний GitHub Discussion, консенсус серед перших 10 операторів індексів.

**[OPEN-2] Namespace для self-hosted PIDs — зафіксовано**
Повний URL формат: `https://{domain}/.well-known/pip/{pid}.json` — основний. DID формат (`did:pip:{domain}:{pid}`) — розглядається для W3C submission в Фазі 3, не обов'язковий.

**[CLOSED-3] feed_hash у D.4 — зафіксовано**
```
feed_hash canonical test vector D.4 = "sha256:" + SHA256(canonical_json(signing_payload)):
sha256:72e03ec42e333fa29fce0b6df10b9923ad2a6a065cad4215ba9eb084ba9b3c6c
```
Обчислено еталонною реалізацією (`reference/python/pip_core.py` → `compute_feed_hash`) і
закріплено машиночитабельним вектором `test-vectors/pip-test-vectors.json` (suite
`D.4.payload`, case `D.4.1`). Усі реалізації MUST відтворювати цей хеш (рівно 64 hex-символи).

---

<a name="A"></a>
## Додаток A: Тест-вектори

Всі реалізації MUST пройти всі вектори. Вектори є частиною специфікації — провал будь-якого = неповна реалізація.

### A.1 PIP_CONSTANT верифікація

```
PIP_CONSTANT = "3.14159265358979323846264338327950288"
```

Будь-яка реалізація що використовує іншу константу — несумісна.

### A.2 Нові PID derivation вектори (v2 алгоритм)

```
Test pubkey (hex):
3b6a27bcceb6a42d62a3a8d02a6f0d73653215771de243a63ac048a18b59da29

Test pubkey (base64url):
O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik
```

| nonce | SHA256(PIP_CONSTANT + pubkey_hex + nonce) | PID |
|-------|-------------------------------------------|-----|
| `product:001` | `49ad9adafe8767ef34f596316c7c92c395476ceb966bd9ae7eb4f2f3e0dbd9be` | `5xcJLpHK3zUgNkT6` |
| `product:002` | `2d7a5dca1c906d892f2aabfe2dab62015943b3a207e57177b29b43ea79eb795f` | `44XZwC2i2u6BRShw` |
| `handmade-zucchini-red-2026` | `14d7543d747c2b1168b4c219abb6f440fb87088b48560b88be069aade772cdf5` | `2QMbLiwWmfnoLDHB` |

### A.3 verify() функція — тест-вектори

```python
assert verify("5xcJLpHK3zUgNkT6", pubkey_hex, "product:001") == True
assert verify("44XZwC2i2u6BRShw", pubkey_hex, "product:002") == True
assert verify("2QMbLiwWmfnoLDHB", pubkey_hex, "handmade-zucchini-red-2026") == True
assert verify("2QMbLiwWmfnoLDHB", pubkey_hex, "wrong-nonce") == False
assert verify("2QMbLiwWmfnoLDHB", "a"*64,     "handmade-zucchini-red-2026") == False
```

### A.4 DNS TXT формат

Нормативний формат — **§18.1**.

```
_pip.yourdomain.com  TXT  "pip1 k=ed25519 pubkey=O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik"
```

Парсер MUST розпізнавати `pip1` і токени `k`, `pubkey`; невідомі токени MUST ігнорувати.

### A.5 Canonical JSON (RFC 8785) — без змін від v1.x

```
Input:  {"b": 2, "a": 1}     Output: {"a":1,"b":2}
Input:  {"z": "hi", "a": {"c": 3, "b": 2}}   Output: {"a":{"b":2,"c":3},"z":"hi"}
Input:  {"name": "Дрон"}     Output: {"name":"Дрон"}   (не escaping unicode)
```

### A.6 Auto-SKU

```
id=1       → "A000001"
id=42      → "A000042"
id=999999  → "A999999"
```

### A.7 Мінімальний підписаний payload (для hash chain)

```
Genesis prev_hash: "sha256:" + "0"*64
```

---

<a name="B"></a>
## Додаток B: SQL схема (MySQL 8.4+)

```sql
-- ── Core PID table ────────────────────────────────────────────────────────
ALTER TABLE shop_products
  ADD COLUMN pid              CHAR(16)         NOT NULL UNIQUE   AFTER id,
  ADD COLUMN pid_version      ENUM('v2','legacy') NOT NULL DEFAULT 'v2',
  ADD COLUMN pubkey           VARCHAR(128)     NULL,
  ADD COLUMN product_nonce    VARCHAR(256)     NULL,
  ADD COLUMN registered_by    VARCHAR(64)      NULL,
  ADD COLUMN manufacturer_id  VARCHAR(64)      NULL,
  ADD COLUMN brand_owner_id   VARCHAR(64)      NULL,
  ADD COLUMN feed_url         VARCHAR(500)     NULL,
  ADD COLUMN feed_last_check  DATETIME         NULL,
  ADD COLUMN gtin             CHAR(14)         NULL,
  ADD COLUMN gtin_conflict    TINYINT(1)       DEFAULT 0,
  ADD COLUMN mpn              VARCHAR(64)      NULL,
  ADD COLUMN country_of_origin CHAR(2)         NULL,
  ADD COLUMN sku_source       ENUM('auto','manual','gtin','gid') NOT NULL DEFAULT 'auto',
  ADD COLUMN weight_g         INT UNSIGNED     NULL,
  ADD COLUMN length_mm        SMALLINT UNSIGNED NULL,
  ADD COLUMN width_mm         SMALLINT UNSIGNED NULL,
  ADD COLUMN height_mm        SMALLINT UNSIGNED NULL,
  ADD COLUMN hs_code          VARCHAR(10)      NULL,
  ADD COLUMN brand               VARCHAR(120)  NULL,
  ADD COLUMN size                VARCHAR(32)   NULL,
  ADD COLUMN pattern             VARCHAR(48)   NULL,
  ADD COLUMN age_group           VARCHAR(16)   NULL,
  ADD COLUMN gender              VARCHAR(8)    NULL,
  ADD COLUMN country_of_assembly CHAR(2)       NULL,
  ADD COLUMN suggested_price     DECIMAL(12,2) NULL,
  ADD COLUMN price_currency      CHAR(3)       NULL,
  ADD COLUMN energy_class        VARCHAR(8)    NULL,
  ADD COLUMN certifications      JSON          NULL,
  ADD COLUMN extensions          JSON          NULL,
  ADD COLUMN web_trust_score  DECIMAL(4,3)     NULL,
  ADD COLUMN web_trust_cached DATETIME         NULL,
  ADD COLUMN access_level     TINYINT UNSIGNED NOT NULL DEFAULT 1,
  ADD COLUMN pip_status       ENUM('draft','active','pending_transfer','deprecated','archived')
                              NOT NULL DEFAULT 'active';

-- ── Clients / Producers ───────────────────────────────────────────────────
ALTER TABLE clients
  ADD COLUMN pubkey           VARCHAR(128)     NULL,
  ADD COLUMN dns_verified     TINYINT(1)       DEFAULT 0,
  ADD COLUMN dns_domain       VARCHAR(253)     NULL,
  ADD COLUMN wellknown_verified TINYINT(1)     DEFAULT 0,
  ADD COLUMN access_level     TINYINT UNSIGNED NOT NULL DEFAULT 1,
  ADD COLUMN entity_registry  VARCHAR(32)      NULL,
  ADD COLUMN entity_id        VARCHAR(64)      NULL;

-- ── Producer keys ─────────────────────────────────────────────────────────
CREATE TABLE producer_keys (
  id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  owner_id        VARCHAR(64)  NOT NULL,
  pubkey_id       VARCHAR(64)  NOT NULL UNIQUE,
  pubkey          VARCHAR(128) NOT NULL,
  valid_from      DATETIME(3)  NOT NULL,
  valid_until     DATETIME(3)  NULL,
  registered_at   DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  KEY idx_owner (owner_id)
) ENGINE=InnoDB;

-- ── Authorized distributors ───────────────────────────────────────────────
CREATE TABLE authorized_distributors (
  pid             CHAR(16)     NOT NULL,
  distributor_id  VARCHAR(64)  NOT NULL,
  granted_by      VARCHAR(64)  NOT NULL,
  granted_at      DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (pid, distributor_id)
) ENGINE=InnoDB;

-- ── Dealer listings ───────────────────────────────────────────────────────
CREATE TABLE dealer_listings (
  id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  pid             CHAR(16)        NOT NULL,
  dealer_id       VARCHAR(64)     NOT NULL,
  dealer_pubkey   VARCHAR(128)    NULL,
  dealer_sig      VARCHAR(256)    NULL,
  subscribed_vid  SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  sync_policy     JSON            NULL,
  local_overrides JSON            NULL,
  dealer_fields   JSON            NOT NULL,
  conflict_data   JSON            NULL,
  linked_at       DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  updated_at      DATETIME(3)     ON UPDATE CURRENT_TIMESTAMP(3),
  UNIQUE KEY uk_pid_dealer (pid, dealer_id),
  KEY idx_dealer (dealer_id)
) ENGINE=InnoDB;

-- ── Web Trust Signal cache ────────────────────────────────────────────────
CREATE TABLE web_trust_cache (
  pid             CHAR(16)        NOT NULL PRIMARY KEY,
  web_trust       DECIMAL(4,3)    NOT NULL,
  dns_verified    TINYINT(1)      DEFAULT 0,
  wellknown_ok    TINYINT(1)      DEFAULT 0,
  schema_score    DECIMAL(4,3)    DEFAULT 0,
  authority_score DECIMAL(4,3)    DEFAULT 0,
  dealer_score    DECIMAL(4,3)    DEFAULT 0,
  computed_at     DATETIME(3)     NOT NULL,
  next_check      DATETIME(3)     NOT NULL
) ENGINE=InnoDB;

-- ── Product versions (VID) ────────────────────────────────────────────────
CREATE TABLE product_versions (
  id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  product_id      BIGINT UNSIGNED NOT NULL,
  vid             SMALLINT UNSIGNED NOT NULL,
  weight_g        INT UNSIGNED NULL,
  length_mm       SMALLINT UNSIGNED NULL,
  width_mm        SMALLINT UNSIGNED NULL,
  height_mm       SMALLINT UNSIGNED NULL,
  gtin            CHAR(14) NULL,
  mpn             VARCHAR(64) NULL,
  -- Внутрішній стан версії (НЕ pip:status; у фід/підпис не входить). READY = підготовлена. Див. §32.4
  state           ENUM('DRAFT','READY','ACTIVE','ARCHIVED') DEFAULT 'DRAFT',
  created_at      DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  UNIQUE KEY uk_product_vid (product_id, vid)
) ENGINE=InnoDB;

-- ── Events (immutable log) ────────────────────────────────────────────────
CREATE TABLE product_events (
  id          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  tenant_id   VARCHAR(64)     NOT NULL,
  product_id  BIGINT UNSIGNED NOT NULL,
  event_type  VARCHAR(80)     NOT NULL,
  actor_type  ENUM('USER','SYSTEM','API') NOT NULL DEFAULT 'USER',
  actor_id    BIGINT UNSIGNED NULL,
  payload     JSON            NOT NULL,
  created_at  DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  KEY idx_product (product_id),
  KEY idx_tenant_event (tenant_id, event_type)
) ENGINE=InnoDB;

-- ── LPN (inventory items) ─────────────────────────────────────────────────
CREATE TABLE inventory_items (
  id                 BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  product_version_id BIGINT UNSIGNED NOT NULL,
  tenant_id          VARCHAR(64)     NOT NULL,
  lpn                VARCHAR(32)     NOT NULL UNIQUE,
  carrier_prefix     VARCHAR(8)      NULL,
  status             ENUM('AVAILABLE','RESERVED','SHIPPED','DELIVERED','RETURNED','DAMAGED','LOST') NOT NULL DEFAULT 'AVAILABLE',
  created_at         DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  KEY idx_tenant (tenant_id)
) ENGINE=InnoDB;

-- ── Carrier registry ──────────────────────────────────────────────────────
CREATE TABLE carrier_registry (
  prefix        VARCHAR(8)   NOT NULL PRIMARY KEY,
  carrier_name  VARCHAR(100) NOT NULL,
  api_endpoint  VARCHAR(500) NULL,
  track_url     VARCHAR(500) NULL,
  country_code  CHAR(2)      NULL,
  is_verified   TINYINT(1)   DEFAULT 0
) ENGINE=InnoDB;
```

---

<a name="C"></a>
## Додаток C: Field Registry

### Canonical color values

| Canonical | Aliases |
|-----------|---------|
| `BLACK` | black, чорний, matt black |
| `WHITE` | white, білий |
| `RED` | red, червоний |
| `BLUE` | blue, синій |
| `GREEN` | green, зелений |
| `GRAY` | gray, grey, сірий |
| `SILVER` | silver, срібний |
| `GOLD` | gold, золотий |
| `TRANSPARENT` | transparent, прозорий, clear |

### Canonical material values

| Canonical | Опис |
|-----------|------|
| `PLASTIC_ABS` | ABS-пластик |
| `PLASTIC_PC` | Полікарбонат |
| `ALUMINUM` | Алюміній |
| `STEEL` | Сталь |
| `CARBON_FIBER` | Карбон |
| `CERAMIC` | Кераміка |
| `COTTON` | Бавовна |
| `LEATHER` | Шкіра натуральна |
| `LEATHER_PU` | Шкіра штучна |
| `RUBBER` | Гума |
| `SILICONE` | Силікон |
| `WOOD` | Дерево |
| `GLASS` | Скло |

Повний реєстр: openpip.org/field-registry

---

<a name="D"></a>
## Додаток D: Reconciled Test Vectors (v2.2)

Всі реалізації MUST пройти всі вектори. Відхилення = несумісна реалізація.
Цей додаток узгоджує вектори з pip_2_0.md та README.md в єдиний канонічний набір.
**v2.1 додає:** вектори для pubkey конверсії (base64url→hex) і bootstrap ping.

### D.1 protocol_id

```
Input (UTF-8):
"3.14159265358979323846264338327950288"

SHA-256:
db8dc55940e6d40593c7003309b2b16d3dc34e03715d1e86a3ddcf951c863b90

protocol_id:
"pip/1.0/db8dc559"
```

```bash
echo -n "3.14159265358979323846264338327950288" | sha256sum
# → db8dc55940e6d40593c7003309b2b16d3dc34e03715d1e86a3ddcf951c863b90
```

```python
import hashlib
s = "3.14159265358979323846264338327950288"
assert hashlib.sha256(s.encode()).hexdigest()[:8] == "db8dc559"
```

### D.2 PID Derivation (v2 algorithm)

```
PIP_CONSTANT = "3.14159265358979323846264338327950288"

Test pubkey (hex):
3b6a27bcceb6a42d62a3a8d02a6f0d73653215771de243a63ac048a18b59da29

Test pubkey (base64url):
O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik
```

| nonce | PID |
|-------|-----|
| `product:001` | `5xcJLpHK3zUgNkT6` |
| `product:002` | `44XZwC2i2u6BRShw` |
| `handmade-zucchini-red-2026` | `2QMbLiwWmfnoLDHB` |

```python
assert verify("5xcJLpHK3zUgNkT6", pubkey_hex, "product:001") == True
assert verify("44XZwC2i2u6BRShw", pubkey_hex, "product:002") == True
assert verify("2QMbLiwWmfnoLDHB", pubkey_hex, "handmade-zucchini-red-2026") == True
assert verify("2QMbLiwWmfnoLDHB", pubkey_hex, "wrong-nonce") == False
assert verify("2QMbLiwWmfnoLDHB", "a"*64,    "handmade-zucchini-red-2026") == False
```

### D.3 Canonical JSON (RFC 8785)

```
{"b": 2, "a": 1}                      → {"a":1,"b":2}
{"z": "hi", "a": {"c": 3, "b": 2}}   → {"a":{"b":2,"c":3},"z":"hi"}
{"n": 1.50, "x": 1.0}                 → {"n":1.5,"x":1}
{"arr": [3, 1, 2]}                    → {"arr":[3,1,2]}
{"name": "Дрон"}                      → {"name":"Дрон"}  (НЕ unicode escape)
```

### D.4 Канонічний приклад: feed_hash genesis-фіду (seq=1)

**Що це.** Мінімальний фід першої публікації, на якому реалізація звіряє канонікалізацію
і обчислення `pip:feed_hash`. Відтворюється без приватного ключа.

**Крок 1 — `signing_payload`** (поля, що входять у підпис; без зовнішніх метаданих, §23.3):

```json
{
  "invariant": {
    "gtin": "12345678901234",
    "height_mm": 120,
    "length_mm": 280,
    "weight_g": 1200,
    "width_mm": 260
  },
  "pip:pid":           "5xcJLpHK3zUgNkT6",
  "pip:prev_hash":     "sha256:0000000000000000000000000000000000000000000000000000000000000000",
  "pip:product_nonce": "product:001",
  "pip:protocol_id":   "pip/1.0/db8dc559",
  "pip:pubkey":        "base64url:O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik",
  "pip:seq":           1,
  "pip:vid":           1
}
```

**Крок 2 — Канонічний рядок** `S = canonical_json(signing_payload)` (RFC 8785: ключі за
code point, без пробілів, Unicode не екранується). Реалізація MUST відтворити байт-у-байт:

```
{"invariant":{"gtin":"12345678901234","height_mm":120,"length_mm":280,"weight_g":1200,"width_mm":260},"pip:pid":"5xcJLpHK3zUgNkT6","pip:prev_hash":"sha256:0000000000000000000000000000000000000000000000000000000000000000","pip:product_nonce":"product:001","pip:protocol_id":"pip/1.0/db8dc559","pip:pubkey":"base64url:O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik","pip:seq":1,"pip:vid":1}
```

**Крок 3 — `pip:feed_hash`** `= "sha256:" + SHA256(UTF8(S))`:

```
sha256:72e03ec42e333fa29fce0b6df10b9923ad2a6a065cad4215ba9eb084ba9b3c6c
```

**Чому саме так.** feed_hash береться над тими самими байтами `S`, що й підпис (§23.4), тож
`prev_hash` наступного фіду гарантує цілісність *підписаних* даних. Рівно 64 hex-символи.
Машиночитабельний вектор: `test-vectors/pip-test-vectors.json` → suite `D.4.payload`,
case `D.4.1`.

### D.4b Pubkey конверсія (I-036) — нові вектори

```
Input (base64url): O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik
Output (hex):      3b6a27bcceb6a42d62a3a8d02a6f0d73653215771de243a63ac048a18b59da29
Length (hex):      64 символи

Крок 1: base64url → bytes (raw Ed25519 pubkey, 32 bytes)
  bytes = base64.urlsafe_b64decode("O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik" + "=")
  → b'\x3b\x6a\x27\xbc...' (32 bytes)

Крок 2: bytes → hex
  hex = bytes.hex()
  → "3b6a27bcceb6a42d62a3a8d02a6f0d73653215771de243a63ac048a18b59da29"

Крок 3: hex використовується у формулі derive_pid()
  payload = PIP_CONSTANT + "3b6a27bcceb6a42d..." + "product:001"
  → PID = "5xcJLpHK3zUgNkT6"
```

Автодетекція формату у /verify?pubkey= параметрі (нормативне джерело — §22):
```
Починається з "base64url:" → зняти префікс, далі за довжиною решти
Довжина 64  → трактувати як hex (lowercase)
Довжина 43  → трактувати як base64url (без padding)
Довжина 44  → трактувати як base64url (з padding =)
Інша        → error: invalid_pubkey_format
```

**Чому префікс приймається.** I-036 задає `"base64url:"` саме як форму зберігання pubkey
**у підписаному фіді та в API**. Отже значення, скопійоване з фіду напряму в `?pubkey=`,
приходить із префіксом — відхиляти його означало б відхиляти власний канонічний формат.
Раніше цей рядок був відсутній тут і присутній у §22, через що специфікація суперечила сама
собі; тепер обидва місця збігаються, а нормативним лишається §22.

> Це стосується **лише** query-параметра. У DNS TXT префікс заборонений (§18.1): там немає
> ні поля, ні API — сама форма запису задає кодування через `k=ed25519`, а 10 зайвих байтів
> у TXT-записі не безкоштовні.

### D.5 Genesis prev_hash

Перший фід кожного pid (seq=1) MUST мати:
```
pip:prev_hash = "sha256:" + "0" * 64
```

### D.6 Auto-SKU

```
id=1       → "A000001"
id=42      → "A000042"
id=1000    → "A001000"
id=999999  → "A999999"
```

### D.7 LPN формат

```
Nova Poshta TTN: 59000123456789  → LPN: "NP-59000123456789"
Укрпошта:        0509123456789   → LPN: "UP-0509123456789"
DHL:             1234567890      → LPN: "DHL-1234567890"
```

QR-код формат: `{PID}:{LPN}` → `"2QMbLiwWmfnoLDHB:NP-59000123456789"`

### D.8 DNS TXT формат

Нормативний формат — **§18.1**.

```
_pip.yourdomain.com  TXT  "pip1 k=ed25519 pubkey=O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik"
```

| Вхід | Очікуване |
|---|---|
| `pip1 k=ed25519 pubkey=<43 симв.>` | `{alg: "ed25519", pubkey: <43>}` |
| `pip1 pubkey=<43 симв.> future=xyz k=ed25519` | те саме — порядок довільний, невідомі токени ігноруються |
| `pip1 k=ed25519 pubkey=base64url:<43 симв.>` | **відхилити** — у DNS лише сира форма |
| перший токен не `pip1` (напр. `v=spf1 …`) | не PIP-запис — ігнорувати |

Довжина `pubkey` для ed25519 — рівно 43 символи base64url без padding (32 байти; конверсія — D.4b).

### D.9 Python повний test suite

```python
import hashlib, json, base64

BASE58_ALPHABET = b"123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
PIP_CONSTANT = "3.14159265358979323846264338327950288"
π_string = "3.14159265358979323846264338327950288"
PUBKEY_HEX = "3b6a27bcceb6a42d62a3a8d02a6f0d73653215771de243a63ac048a18b59da29"

def base58_encode(b: bytes) -> str:
    n = int.from_bytes(b, 'big')
    result = []
    while n:
        n, r = divmod(n, 58)
        result.append(BASE58_ALPHABET[r:r+1])
    return b''.join(reversed(result)).decode()

def derive_pid(pubkey_hex: str, nonce: str) -> str:
    payload = PIP_CONSTANT + pubkey_hex + nonce
    h = hashlib.sha256(payload.encode('utf-8')).digest()
    return base58_encode(h)[:16]

def verify(pid: str, pubkey_hex: str, nonce: str) -> bool:
    return derive_pid(pubkey_hex, nonce) == pid

def canonical_json(data) -> str:
    return json.dumps(data, sort_keys=True, separators=(',', ':'), ensure_ascii=False)

# D.1: protocol_id
assert hashlib.sha256(π_string.encode()).hexdigest()[:8] == "db8dc559"
print("✓ D.1: protocol_id")

# D.2: PID derivation
assert verify("5xcJLpHK3zUgNkT6", PUBKEY_HEX, "product:001") == True
assert verify("44XZwC2i2u6BRShw", PUBKEY_HEX, "product:002") == True
assert verify("2QMbLiwWmfnoLDHB", PUBKEY_HEX, "handmade-zucchini-red-2026") == True
assert verify("2QMbLiwWmfnoLDHB", PUBKEY_HEX, "wrong-nonce") == False
print("✓ D.2: PID derivation")

# D.3: Canonical JSON
assert canonical_json({"b": 2, "a": 1}) == '{"a":1,"b":2}'
assert canonical_json({"name": "Дрон"}) == '{"name":"Дрон"}'
print("✓ D.3: Canonical JSON")

# D.4b: pubkey conversion (I-036)
PUBKEY_B64URL = "O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik"
pubkey_bytes = base64.urlsafe_b64decode(PUBKEY_B64URL + "=")
assert len(pubkey_bytes) == 32, "Ed25519 pubkey must be 32 bytes"
assert pubkey_bytes.hex() == PUBKEY_HEX, "base64url→hex conversion failed"
# Verify that derive_pid works identically from both formats
pid_from_hex = derive_pid(PUBKEY_HEX, "product:001")
pid_from_b64 = derive_pid(pubkey_bytes.hex(), "product:001")
assert pid_from_hex == pid_from_b64 == "5xcJLpHK3zUgNkT6"
print("✓ D.4b: pubkey base64url→hex conversion (I-036)")

# D.5: Genesis prev_hash
genesis = "sha256:" + "0" * 64
assert len(genesis) == 71
print("✓ D.5: Genesis prev_hash")

# D.6: Auto-SKU
auto_sku = lambda id: f"A{id:06d}"
assert auto_sku(1) == "A000001"
assert auto_sku(42) == "A000042"
assert auto_sku(999999) == "A999999"
print("✓ D.6: Auto-SKU")

# D.7: LPN format
def make_lpn(carrier_prefix: str, waybill: str) -> str:
    return f"{carrier_prefix}-{waybill}"
assert make_lpn("NP",  "59000123456789") == "NP-59000123456789"
assert make_lpn("DHL", "1234567890")     == "DHL-1234567890"
print("✓ D.7: LPN format")

print("\nAll vectors passed ✓")
```

---

<a name="E"></a>
## Додаток E: Тест-вектори нових розділів

### E.1 TransferOffer → Accept — verify chain

```python
# Дано:
SENDER_PRIVKEY   = "..." # Ed25519
RECEIVER_PRIVKEY = "..." # Ed25519
PID              = "2QMbLiwWmfnoLDHB"
OFFER_ID         = "xfer-2QMbLiwWmfnoLDHB-20260612-001"

# Крок 1: Sender створює offer payload (canonical JSON)
offer_payload = canonical_json({
    "pip:event_type":      "TransferOffer",
    "pip:offer_expires":   "2026-07-12T00:00:00Z",
    "pip:offer_id":        OFFER_ID,
    "pip:pid":             PID,
    "pip:protocol_id":     "pip/1.0/db8dc559",
    "pip:receiver_pubkey": RECEIVER_PUBKEY_B64,
    "pip:sender_pubkey":   SENDER_PUBKEY_B64,
})

offer_sig = Ed25519.sign(SENDER_PRIVKEY, offer_payload)

# Крок 2: Receiver верифікує і приймає
assert Ed25519.verify(SENDER_PUBKEY, offer_payload, offer_sig) == True

accept_payload = canonical_json({
    "pip:accepted_at":     "2026-06-15T10:00:00Z",
    "pip:event_type":      "TransferAccept",
    "pip:new_feed_url":    "https://keramika-nova.ua/.well-known/pip/2QMbLiwWmfnoLDHB.json",
    "pip:offer_id":        OFFER_ID,
    "pip:pid":             PID,
    "pip:protocol_id":     "pip/1.0/db8dc559",
    "pip:receiver_pubkey": RECEIVER_PUBKEY_B64,
    "pip:sender_pubkey":   SENDER_PUBKEY_B64,
})

accept_sig = Ed25519.sign(RECEIVER_PRIVKEY, accept_payload)

# Крок 3: Будь-хто верифікує передачу без індексу
assert Ed25519.verify(SENDER_PUBKEY, offer_payload, offer_sig)    == True
assert Ed25519.verify(RECEIVER_PUBKEY, accept_payload, accept_sig) == True
# offer_id збігається → передача математично доведена
assert json.loads(offer_payload)["pip:offer_id"] == \
       json.loads(accept_payload)["pip:offer_id"]
print("✓ E.1: TransferOffer + Accept chain verified")
```

### E.2 PID lifecycle state machine

```python
VALID_TRANSITIONS = {
    "draft":            ["active"],
    "active":           ["deprecated", "archived", "pending_transfer"],
    "pending_transfer": ["active"],  # після cancel/reject/expire або complete
    "deprecated":       ["archived"],
    "archived":         [],  # термінальний стан (тільки manual review)
}

def assert_valid_transition(from_state, to_state):
    assert to_state in VALID_TRANSITIONS[from_state], \
           f"Invalid: {from_state} → {to_state}"

assert_valid_transition("draft", "active")          # ✓
assert_valid_transition("active", "deprecated")     # ✓
assert_valid_transition("active", "archived")       # ✓
try:
    assert_valid_transition("archived", "active")   # MUST raise
    assert False, "Should have raised"
except AssertionError as e:
    if "Invalid" in str(e): print("✓ E.2: archived→active blocked")
```

---

*PIP Specification v2.2 — 2026-06-12.*  
*Ліцензія: **CC BY 4.0** (специфікація і документація); код і машиночитані контракти — **Apache-2.0**; тест-вектори — **CC0**. Повний текст: `LICENSE`.*  
*Корінь: π-константа в цій специфікації.*  
*Зміни відносно v2.1: розділи 31, 32, 33, 34, 22.z, 22.w, I-044–I-051, Додаток E.*  
*Специфікація повна для початку реалізації. Відкриті питання: калібрування ваг Web Trust.*