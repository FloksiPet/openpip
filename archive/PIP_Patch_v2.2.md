> ⚠️ **АРХІВ.** Цей патч повністю влитий у майстер `spec/v2.2/PIP_Specification_v2_2.md`
> (розділи 31–34, 22.z/22.w, I-044–I-051, NFT-аналогія). Зберігається лише як історія
> розробки. Містить ЗАСТАРІЛІ 10-символьні PID — актуальні 16-символьні значення див. у майстрі.

# PIP Specification — Patch v2.1 → v2.2
## Voluntary Ownership Transfer + Залишкові прогалини

**Дата:** 2026-06-12  
**Базується на:** PIP_Specification_v2.1.md  
**Статус:** Фінальний патч перед початком реалізації

---

## Changelog v2.1 → v2.2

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

---

## NFT аналогія і що ми взяли, що відкинули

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
PID          = tokenId       (унікальний ідентифікатор)
privkey      = wallet key    (доказ права підписувати)
brand_owner  = wallet addr   (виводиться з pubkey)
hash chain   = blockchain    (незмінна історія подій)
ownerOf()    = GET /p/{pid}  (хто brand_owner_id зараз)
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
- Плюс: escrow period (30 днів) дає час на перевірку легітимності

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
  "pip:pid":              "FmJd8YasRz",
  "pip:sender_pubkey":    "base64url:CURRENT_OWNER_PUBKEY",
  "pip:receiver_pubkey":  "base64url:NEW_OWNER_PUBKEY",
  "pip:offer_id":         "xfer-FmJd8YasRz-20260612-001",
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
  "pip:pid":              "FmJd8YasRz",
  "pip:offer_id":         "xfer-FmJd8YasRz-20260612-001",
  "pip:receiver_pubkey":  "base64url:NEW_OWNER_PUBKEY",
  "pip:sender_pubkey":    "base64url:CURRENT_OWNER_PUBKEY",
  "pip:accepted_at":      "2026-06-15T10:00:00Z",
  "pip:new_feed_url":     "https://keramika-nova.ua/.well-known/pip/FmJd8YasRz.json",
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
brand_owner_id    → оновлюється до receiver_pubkey (base64url)
pip:status        → "active"
pip:transfer_from → зберігається як архівний запис
feed_url          → оновлюється до pip:new_feed_url з Accept

Подія записується:
pip:event_type:   "TransferComplete"
pip:transferred_at: "2026-06-15T10:01:00Z"
pip:offer_id:     "xfer-FmJd8YasRz-20260612-001"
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
  "pip:offer_id":   "xfer-FmJd8YasRz-20260612-001",
  "pip:pid":        "FmJd8YasRz",
  "pip:pubkey":     "base64url:CURRENT_OWNER_PUBKEY",
  "pip:signature":  "base64url:SIG"
}
```

**TransferReject** — Receiver відхиляє пропозицію:
```json
{
  "pip:event_type":  "TransferReject",
  "pip:offer_id":    "xfer-FmJd8YasRz-20260612-001",
  "pip:pid":         "FmJd8YasRz",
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
  <id>pip:transfer:FmJd8YasRz:20260615</id>
  <title>PID FmJd8YasRz transferred to new owner</title>
  <updated>2026-06-15T10:01:00Z</updated>
  <pip:event_type>TransferComplete</pip:event_type>
  <pip:pid>FmJd8YasRz</pip:pid>
  <pip:old_brand_owner>maria-studio.ua</pip:old_brand_owner>
  <pip:new_brand_owner>keramika-nova.ua</pip:new_brand_owner>
  <pip:new_feed_url>https://keramika-nova.ua/.well-known/pip/FmJd8YasRz.json</pip:new_feed_url>
</entry>
```

Дилери що підписались на feed/{old_brand_owner} автоматично отримують сповіщення.
Їх existing dealer listings залишаються валідними (посилаються на PID, не на power_owner).
Dealer listings SHOULD бути оновлені новим власником протягом 30 днів.

---

### 31.7 SQL для transfer events

```sql
CREATE TABLE pip_transfer_events (
  id               BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  offer_id         VARCHAR(128)    NOT NULL UNIQUE,
  pid              CHAR(10)        NOT NULL,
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
  "pip:successor_pid": "NewModelPIDXY"
  ```
- PID залишається доступним у пошуку з банером "Цей товар застарів. Новий варіант: `NewModelPIDXY`"
- Dealer listings для deprecated PID можуть залишатись (дилер продає залишки)

**deprecated → archived:**
- Автоматично: через 180 днів після deprecated_at без дилерських замовлень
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
  "pip:pid":    "FmJd8YasRz",
  "pip:status": "active",
  "pip:seq":    1
}
```

Допустимі значення: `"draft"`, `"active"`, `"pending_transfer"`, `"deprecated"`, `"archived"`

**I-047:** `pip:status` є частиною підписаного payload (включається в canonical JSON перед підписом).
**I-048:** Перехід `archived → active` ЗАБОРОНЕНИЙ автоматично. Тільки через manual review + новий pip:seq.

---

<a name="33"></a>
## Розділ 33: Feed File Structure

### 33.1 Питання: один файл чи кілька?

**Відповідь:** Обидва варіанти підтримуються:

**Варіант A: Один файл = один PID (рекомендовано)**
```
/.well-known/pip/FmJd8YasRz.json   ← один підписаний фід
/.well-known/pip/AB82KD91XQ.json   ← ще один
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
      "pid":      "FmJd8YasRz",
      "feed_url": "https://domain.com/.well-known/pip/FmJd8YasRz.json",
      "updated":  "2026-06-12T00:00:00Z"
    },
    {
      "pid":      "AB82KD91XQ",
      "feed_url": "https://domain.com/.well-known/pip/AB82KD91XQ.json",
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
    { /* повний підписаний фід для FmJd8YasRz */ },
    { /* повний підписаний фід для AB82KD91XQ */ }
  ]
}
```

**Рекомендація:** Варіант A для < 10 PIDs. Варіант B + A для > 10 PIDs.
Варіант C тільки для batch upload/sync.

**I-049:** Незалежно від варіанту, підписується кожний індивідуальний фід окремо. Список у Варіанті B підписаний окремо і є довідковим, не авторитетним.

---

<a name="34"></a>
## Розділ 34: Feed Discovery (без ping)

### 34.1 Три шляхи потрапити в індекс

**Шлях 1: POST /register/ping (активний, рекомендовано)**
Виробник сам повідомляє. Найшвидший (< 1 хвилина до індексування).

**Шлях 2: DNS TXT crawl (пасивний)**
Індекс краулить DNS TXT `_pip.*` для популярних доменів (> DA 20) раз на тиждень.
Якщо знаходить `pip1 pid=... feed_url=...` → автоматично завантажує і індексує.

**Шлях 3: /.well-known/pip/index.json (пасивний, для self-hosted)**

Файл `index.json` у `.well-known/pip/` повідомляє кравлеру про всі PIDs домену:

```json
{
  "pip:feed_type":    "discovery_index",
  "pip:domain":       "maria-studio.ua",
  "pip:pubkey":       "base64url:OWNER_PUBKEY",
  "pip:index_updated": "2026-06-12T00:00:00Z",
  "pip:pids": [
    "FmJd8YasRz",
    "AB82KD91XQ"
  ],
  "pip:feed_base_url": "https://maria-studio.ua/.well-known/pip/",
  "pip:signature":    "base64url:SIG"
}
```

Кравлер читає `https://{domain}/.well-known/pip/index.json` для кожного нового домену що трапляється (з web crawl, зворотніх посилань, тощо).

**I-050:** Crawler MUST перевіряти `index.json` при першому відвіданні будь-якого домену де є `_pip.` DNS TXT запис.
**I-051:** `index.json` підписується тим самим ключем що й окремі PIDs. Mismatch pubkey → ігнорується.

### 34.2 Crawler TTL

```
Новий PID (< 7 днів):    crawl кожні 6 годин
Активний (7–180 днів):   crawl раз на день
Зрілий (> 180 днів):     crawl раз на тиждень
Deprecated:              crawl раз на місяць (тільки для архіву)
Archived:                не crawl (статичний запис)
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
      "pid":          "FmJd8YasRz",
      "name":         "Глиняний кабачок",
      "brand_owner":  "maria-studio.ua",
      "web_trust":    0.73,
      "status":       "active",
      "thumbnail":    "https://maria-studio.ua/images/zucchini.jpg",
      "pip_url":      "https://openpip.org/p/FmJd8YasRz",
      "feed_url":     "https://maria-studio.ua/.well-known/pip/FmJd8YasRz.json",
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
{"pid":"FmJd8YasRz","name":"Глиняний кабачок","brand_owner":"maria-studio.ua","web_trust":0.73,"status":"active","gtin":null,"updated_at":"2026-06-10"}
{"pid":"AB82KD91XQ","name":"Дрон Mavic X","brand_owner":"dronex.ua","web_trust":0.91,"status":"active","gtin":"4820123456789","updated_at":"2026-06-11"}
```

**Метадані snapshot:**
```json
// Перший рядок файлу (службовий)
{"_type":"pip_snapshot","version":"2.1","created":"2026-06-01T00:00:00Z","total_pids":1234,"includes":"active+deprecated","excludes":"archived+draft"}
```

**Доступність:**
- Публічний, без авторизації
- Зберігається 12 місяців
- Генерується 1-го числа кожного місяця о 00:00 UTC
- Content-Type: `application/x-ndjson` (стиснутий gzip)

**Розмір:** ~500 bytes per PID → 1M PIDs ≈ 500 MB до стиснення, ~50 MB gzip

---

## Нові інваріанти (I-044 – I-051)

```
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

I-051  index.json і окремі PIDs MUST підписуватись одним ключем. Mismatch → ігнорується.
```

---

## Тест-вектори для нових розділів (Appendix E)

### E.1 TransferOffer → Accept — verify chain

```python
# Дано:
SENDER_PRIVKEY   = "..." # Ed25519
RECEIVER_PRIVKEY = "..." # Ed25519
PID              = "FmJd8YasRz"
OFFER_ID         = "xfer-FmJd8YasRz-20260612-001"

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
    "pip:new_feed_url":    "https://keramika-nova.ua/.well-known/pip/FmJd8YasRz.json",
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

## Підсумок: Повний статус специфікації після v2.2

| Блок | Стан |
|------|------|
| Криптографічне ядро (PID, Ed25519, hash chain) | ✅ Повне |
| Тест-вектори (A + D + E) | ✅ Повне |
| Schema.org mapping | ✅ Повне |
| SQL схема | ✅ Повне |
| Web Trust Signal | ✅ Основа (ваги калібруються на даних) |
| Dealer Listing | ✅ Повне |
| Anti-spam / ZOMBIE / Deny Lists | ✅ Повне |
| GDPR / Data Portability | ✅ Повне |
| Decentralization model | ✅ Повне |
| Challenge mechanism | ✅ Повне (Розділ 29) |
| KeyRotation procedure | ✅ Повне (Розділ 30) |
| Voluntary Transfer | ✅ Повне (Розділ 31) |
| PID Lifecycle states | ✅ Повне (Розділ 32) |
| Feed file structure | ✅ Повне (Розділ 33) |
| Feed discovery | ✅ Повне (Розділ 34) |
| API error format | ✅ Повне |
| Search response format | ✅ Повне |
| Snapshot format | ✅ Повне |
| Variant/ProductGroup | ✅ Повне |
| API rate limits | ✅ Повне |
| Fork detection | ✅ Повне |
| Pubkey encoding | ✅ Повне |
| Dealer notification on transfer | ✅ Повне |

**Залишається відкритим (acceptable, вирішується даними):**
- Ваги Web Trust формули (1.0-alpha → будуть відкалібровані)
- Webhook format (Phase 3)
- DID namespace (Phase 3)

*Patch v2.2 — 2026-06-12.*  
*Після застосування цього патча специфікація є повною для початку реалізації.*
