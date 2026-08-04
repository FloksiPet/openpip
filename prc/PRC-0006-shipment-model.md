---
prc: "0006"
title: "Shipment Model: LPN is a shipment, contents live in a private manifest"
status: Draft
type: Standard
author: "@FloksiPet"
created: 2026-08-04
updated: 2026-08-04
spec-version: "2.2"
discussions-to: "TBD — open a Discussion and put the URL here"
replaces: null
superseded-by: null
---

# PRC-0006: Shipment Model

**Status:** Draft
**Type:** Standard

---

## Abstract / Анотація

Закриває §19–20 остаточно. Одна причина породила всі суперечності: **LPN описано
як ідентифікатор одиниці товару, хоча за форматом це номер відправлення**. PRC
фіксує LPN як відправлення, виносить вміст посилки в окремий `ShipmentManifest`,
робить QR на етикетці таким, що містить лише номер, і робить маніфест
**непублічним** — інакше послідовні номери накладних дозволяли б викачати вміст
чужих посилок оптом. `registry/carriers.json` стає нормативом.

---

## Motivation / Мотивація

### Корінь: одна сутність описана як дві

```
§3   (ядро)   LPN — ідентифікатор фізичної ОДИНИЦІ {CARRIER}-{WAYBILL}
§19.1         ShipmentEvents відстежують ФІЗИЧНУ ОДИНИЦЮ (LPN)
GLOSSARY      LPN (Logistics Package Number) — ідентифікатор ВІДПРАВЛЕННЯ
формат        {CARRIER}-{WAYBILL} — накладна, тобто ВІДПРАВЛЕННЯ
```

Одиниця товару і відправлення — різні сутності. З цього злиття випливає решта.

### Наслідок 1: таблиця складу непрацездатна

```
§19.3        «LPN присвоюється ПІСЛЯ створення накладної.
              До цього shipment event не має LPN.»
Додаток B    lpn VARCHAR(32) NOT NULL UNIQUE
             status ... DEFAULT 'AVAILABLE'
```

`AVAILABLE` означає «лежить на складі, ще не відправлено» — тобто LPN за §19.3
ще не існує. Але колонка `NOT NULL`. **Позицію на складі неможливо створити.**

А `UNIQUE` ламається на найзвичайнішому сценарії: п'ять однакових горняток в
одній накладній отримують один номер.

### Наслідок 2: QR виражає лише монотоварну посилку

§19.5 задає `{PID}:{LPN}` — один товар і одне відправлення. Посилка з двома
різними найменуваннями не виражається взагалі. При цьому §19.5 стверджує, що
скан показує «що всередині» — для змішаної посилки один PID цього не показує.

Спроба вкласти всі PID у код упирається у фізику етикетки:

```
 1 товар   →  34 символи   ок
 5 товарів → 102 символи   ок
20 товарів → 357 символів  щільний, на термоетикетці сканується погано
50 товарів → 867 символів  практично непридатний
```

### Наслідок 3: `shipment_ref` — привид

I-007 вимагає «в payload лише анонімний `shipment_ref`», але payload §19.4
такого поля не має — там `lpn`. Що це, звідки береться і як пов'язане з LPN —
не сказано ніде.

### Наслідок 4: реєстр перевізників розійшовся повністю

```
§20 SQL        prefix · carrier_name · api_endpoint · track_url · country_code · is_verified
carriers.json  code · name{uk,en,ru} · country · active · api_available ·
               tracking_url · waybill_pattern · waybill_length · lpn_example · website

спільних назв полів: 0 із 6
```

Плюс `carrier_name` — рядок у SQL і об'єкт із трьох мов у JSON; `api_endpoint` —
URL у SQL і булеве `api_available` у JSON. §20 каже «стане відкритим файлом на
GitHub» — файл існує з 11 перевізниками. `waybill_pattern` (регекси валідації
ТТН) у специфікації не згадується взагалі.

### Чому зараз

Логістична частина ще ніде не реалізована, тож ціна зміни нульова. Але саме
вона блокує контракт `/p/{pid}/lpn/{lpn}` в OpenAPI: його неможливо описати
чесно, поки незрозуміло, що таке LPN.

---

## Specification / Специфікація

### Зміна 1: LPN — це відправлення

**Розділ:** §3, §19.1, §19.2, GLOSSARY
**Тип:** Зміна визначення

**ДО:** `LPN — ідентифікатор фізичної одиниці {CARRIER}-{WAYBILL}`

**ПІСЛЯ:**

```
LPN (Logistics Parcel Number) — ідентифікатор ВІДПРАВЛЕННЯ (посилки),
формат {CARRIER_PREFIX}-{WAYBILL}. Одна накладна = один LPN, незалежно від
того, скільки товарів і скільки одиниць кожного всередині.

I-066  LPN ідентифікує відправлення, НЕ одиницю товару і НЕ товар.
       Зв'язок «що всередині» виражається виключно через ShipmentManifest
       (Зміна 2). Кілька одиниць і кілька найменувань в одному LPN — норма.

I-067  До створення накладної відправлення ідентифікується внутрішнім
       shipment_ref — непрозорим рядком системи дилера. Після створення
       накладної shipment_ref зіставляється з LPN і далі використовується LPN.
       Це усуває розрив §19.3: подія існує до появи номера накладної.
```

**Пояснення.** Поняття «ідентифікатор фізичної одиниці» прибирається, бо воно
ніколи не було реалізовне: формат від початку був номером накладної. Серійні
номери окремих екземплярів — інша задача, і протокол її поки не описує; за
потреби вона додається окремим PRC без зміни ядра (§6.6).

I-067 заодно пояснює, звідки в I-007 узявся `shipment_ref`: це ідентифікатор
відправлення **до** накладної.

---

### Зміна 2: ShipmentManifest — що всередині

**Розділ:** §19 (новий підрозділ 19.6)
**Тип:** Нова сутність

```json
{
  "@type":      "pip:ShipmentManifest",
  "lpn":        "NP-59000123456789",
  "created_at": "2026-08-04T14:00:00Z",
  "items": [
    { "pid": "2QMbLiwWmfnoLDHB", "vid": 1, "qty": 5 },
    { "pid": "AB82KD91XQ2Wp7Hk", "vid": 2, "qty": 1 }
  ]
}
```

```
I-068  ShipmentManifest MUST NOT містити PII: ані імені, ані телефону, ані
       адреси, ані email, ані IP, ані ціни, ані номера замовлення.
       Дозволені поля: lpn, created_at, items[{pid, vid, qty}]. I-007 лишається
       чинним без змін.

I-069  vid у маніфесті фіксує, ЯКА версія фізичних характеристик поїхала.
       Це виконує I-006 («shipments прив'язані до VID») коректно: прив'язка
       живе в маніфесті, а не в події.
```

**ShipmentEvent спрощується** — подія стосується відправлення, а не товару:

```json
{ "event_type": "ShipmentCreated", "lpn": "NP-59000123456789", "timestamp": "…" }
```

`pid` і `vid` з події прибираються: для змішаної посилки вони були б хибними,
а для монотоварної дублювали б маніфест.

---

### Зміна 3: QR на етикетці — тільки номер

**Розділ:** §19.5, §9.4
**Тип:** Зміна формату

**ДО:** `{PID}:{LPN}` → `2QMbLiwWmfnoLDHB:NP-59000123456789`

**ПІСЛЯ:**

```
QR на посилці = LPN

NP-59000123456789
```

```
I-070  QR-код відправлення MUST містити рівно LPN і нічого більше.
       Вміст посилки MUST NOT кодуватися в QR: він не масштабується
       (20 найменувань ≈ 357 символів — межа читабельності на термоетикетці)
       і розкрив би вміст кожному, хто бачить наклейку.
```

Скан дає:

```
куди / коли        → префікс LPN → carriers.json → tracking_url із підстановкою
що всередині       → ShipmentManifest, за наявності доступу (Зміна 4)
```

Так само працює вся логістика останні сто років: на етикетці — номер, вміст —
у супровідних документах.

---

### Зміна 4: маніфест не є публічним

**Розділ:** §19.7 (новий)
**Тип:** Новий механізм

**Проблема, яку це запобігає.** Номери накладних передбачувані — регекс Нової
Пошти в `carriers.json` це `^59\d{12}$`, номери йдуть послідовно. Публічний
маніфест, що резолвиться за LPN, дозволив би перебрати діапазон і **викачати
вміст чужих посилок оптом**. У поєднанні з публічним трекінгом перевізника
(місто, іноді ініціали) це дає «ця людина у Львові замовила ось це».

```
I-071  ShipmentManifest MUST NOT бути доступним за передбачуваною адресою і
       MUST NOT резолвитися безпосередньо за LPN.

       Адреса виводиться з секрету замовлення:
         manifest_id = Base58( HKDF(order_secret, info="pip-manifest-id") )[:16]
         URL         = {base}/m/{manifest_id}.json

I-072  Вміст маніфесту SHOULD бути зашифрований ключем, виведеним із того ж
       секрету з іншим доменом розділення:
         content_key = HKDF(order_secret, info="pip-manifest-key")
       Конструкція — та сама конвертна схема, що в PRC-0005.

I-073  Перевізник НЕ отримує доступу до ShipmentManifest через PIP.
       Він уже має декларацію вмісту у власній накладній — за законом і за
       власним процесом. Дублювати цей канал означало б створити новий шлях
       витоку без потреби.
```

`order_secret` покупець отримує разом із підтвердженням замовлення. Хто має
код — бачить вміст; хто бачить лише коробку — ні.

**Межа відповідальності.** PIP описує **формат маніфесту і спосіб його
захисту**. Видача `order_secret`, облік замовлень і зв'язок «замовлення →
покупець» лишаються поза протоколом — це система дилера, як і вимагає §19.1.

---

### Зміна 5: Додаток B — розділити склад і відправлення

**Розділ:** Додаток B
**Тип:** Зміна схеми

**ДО:** `inventory_items` із `lpn NOT NULL UNIQUE` — непрацездатна (див.
Наслідок 1).

**ПІСЛЯ:** три таблиці замість однієї, бо сутностей три:

```sql
-- одиниці на складі: існують ДО будь-якої відправки
CREATE TABLE inventory_items (
  id                 BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  product_version_id BIGINT UNSIGNED NOT NULL,      -- VID
  tenant_id          VARCHAR(64)     NOT NULL,
  status             ENUM('AVAILABLE','RESERVED','SHIPPED','DELIVERED',
                          'RETURNED','DAMAGED','LOST') NOT NULL DEFAULT 'AVAILABLE',
  created_at         DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  KEY idx_tenant (tenant_id)
) ENGINE=InnoDB;

-- відправлення: одне на накладну
CREATE TABLE shipments (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  shipment_ref  VARCHAR(64)  NOT NULL UNIQUE,   -- до накладної (I-067)
  lpn           VARCHAR(32)  NULL UNIQUE,       -- після накладної; NULL до неї
  carrier_prefix VARCHAR(8)  NULL,
  tenant_id     VARCHAR(64)  NOT NULL,
  created_at    DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  KEY idx_tenant (tenant_id)
) ENGINE=InnoDB;

-- що саме поїхало: багато-до-багатьох
CREATE TABLE shipment_items (
  shipment_id        BIGINT UNSIGNED NOT NULL,
  product_version_id BIGINT UNSIGNED NOT NULL,
  qty                INT UNSIGNED    NOT NULL DEFAULT 1,
  PRIMARY KEY (shipment_id, product_version_id)
) ENGINE=InnoDB;
```

`lpn` тепер `NULL` до появи накладної (усуває суперечність із §19.3) і
`UNIQUE` на рівні відправлення, а не одиниці (усуває поломку на п'яти
однакових горнятках).

---

### Зміна 6: `carriers.json` — норматив

**Розділ:** §20
**Тип:** Зміна джерела правди

```
I-074  Нормативним реєстром перевізників є registry/carriers.json.
       SQL-таблиця в §20 і Додатку B — ілюстративний приклад реалізації,
       НЕ контракт. За розбіжності переважає JSON.

I-075  Реалізація SHOULD валідувати номер накладної за waybill_pattern
       відповідного перевізника перед формуванням LPN. Це відсікає
       очевидні помилки введення до того, як вони потраплять у подію.

I-076  tracking_url містить підстановку {waybill}. Споживач формує посилання
       заміною, а не конкатенацією — інакше ламаються перевізники, у яких
       номер стоїть не в кінці URL.
```

**Пояснення.** JSON багатший (багатомовні назви, регекси, приклади), реальний,
підключений до CI і містить 11 перевізників. Зворотне узгодження змусило б
викинути `waybill_pattern` і багатомовність. Текст §20 «стане відкритим файлом
на GitHub» замінюється на «є відкритим файлом».

Заодно виправляється мертве посилання: у §20 для Укрпошти вказано
`https://ukrposhta.ua/stezhennya` (404); у JSON коректне
`https://track.ukrposhta.ua/tracking_UA.html?barcode={waybill}`.

---

## Backwards Compatibility / Зворотня сумісність

- [x] Реалізації v2.x **продовжать працювати**
- [ ] Потребують оновлення
- [ ] MAJOR несумісність

**Чому сумісна.** Нічого підписаного не змінюється: LPN, ShipmentEvent і
маніфест лежать **поза** підписаним фідом товару. `pip:pid`, `invariant`,
підпис, ланцюг хешів не зачіпаються. Жоден опублікований фід не стає
невалідним.

Реалізацій логістичної частини наразі не існує, тож ламати нічого.

### Шлях міграції

```
1. Схема БД: inventory_items → inventory_items + shipments + shipment_items
2. Наявні LPN: перенести у shipments.lpn (по одному рядку на накладну)
3. QR: друкувати LPN замість {PID}:{LPN}; старі наклейки лишаються читабельними
   (парсер MAY приймати {PID}:{LPN} як історичну форму)
4. Реєстр перевізників: читати carriers.json замість власної копії таблиці
```

---

## Test Vectors / Тест-вектори

```json
{
  "id": "PRC-0006",
  "name": "Shipment model: LPN is a parcel, manifest carries contents",
  "cases": [
    {
      "id": "PRC-0006.1",
      "description": "One LPN carries several products and several units each",
      "input": { "lpn": "NP-59000123456789",
                 "items": [{"pid":"2QMbLiwWmfnoLDHB","vid":1,"qty":5},
                           {"pid":"AB82KD91XQ2Wp7Hk","vid":2,"qty":1}] },
      "expected": { "valid": true, "unique_violation": false },
      "must_pass": true
    },
    {
      "id": "PRC-0006.2",
      "description": "A stock item may exist with no LPN (not yet shipped)",
      "input": { "status": "AVAILABLE", "lpn": null },
      "expected": { "valid": true },
      "must_pass": true
    },
    {
      "id": "PRC-0006.3",
      "description": "Parcel QR contains the LPN alone",
      "input": { "lpn": "NP-59000123456789" },
      "expected": { "qr_payload": "NP-59000123456789" },
      "must_pass": true
    },
    {
      "id": "PRC-0006.4",
      "description": "A manifest MUST NOT resolve directly from the LPN (I-071)",
      "input": { "url": "https://dealer.example/m/NP-59000123456789.json" },
      "expected": false,
      "must_pass": true
    },
    {
      "id": "PRC-0006.5",
      "description": "A manifest MUST NOT carry PII or price (I-068)",
      "input": { "lpn": "NP-59000123456789", "recipient": "Іван Петренко", "price": 350 },
      "expected": false,
      "must_pass": true
    },
    {
      "id": "PRC-0006.6",
      "description": "Waybill is validated against the carrier's pattern (I-075)",
      "input": { "carrier": "NP", "waybill": "12345", "pattern": "^59\\d{12}$" },
      "expected": { "valid": false, "reason": "waybill_pattern mismatch" },
      "must_pass": true
    },
    {
      "id": "PRC-0006.7",
      "description": "tracking_url is built by substitution, not concatenation (I-076)",
      "input": { "tracking_url": "https://novaposhta.ua/tracking/?en={waybill}",
                 "waybill": "59000123456789" },
      "expected": "https://novaposhta.ua/tracking/?en=59000123456789",
      "must_pass": true
    }
  ]
}
```

---

## Reference Implementation / Референсна реалізація

```python
import json, re
from pathlib import Path

CARRIERS = {c["code"]: c for c in
            json.loads(Path("registry/carriers.json").read_text())["carriers"]
            if not c["code"].startswith("_")}

def make_lpn(carrier_code: str, waybill: str) -> str:
    """Build an LPN, refusing a waybill the carrier would not recognise (I-075)."""
    c = CARRIERS.get(carrier_code)
    if c is None:
        raise ValueError(f"unknown carrier: {carrier_code}")
    if not re.fullmatch(c["waybill_pattern"], waybill):
        raise ValueError(f"waybill {waybill!r} does not match {carrier_code} pattern")
    return f"{carrier_code}-{waybill}"

def tracking_url(lpn: str) -> str:
    """Resolve a parcel to its carrier's tracking page — one scan, any carrier.

    Returns None for carriers that have no tracking page (e.g. MANUAL, used for
    own-delivery). A consumer MUST handle that rather than assume a URL exists.
    """
    code, _, waybill = lpn.partition("-")
    url = CARRIERS[code].get("tracking_url")
    return url.replace("{waybill}", waybill) if url else None   # I-076
```

Перевірено на нормативному реєстрі: **10 з 11** перевізників мають
`tracking_url` із підстановкою і резолвляться автоматично. Виняток —
`MANUAL` (власна доставка), у якого сторінки трекінгу немає за визначенням;
саме тому `tracking_url` є nullable, і споживач MUST це передбачити.

---

## Security Considerations / Міркування безпеки

**Що цей PRC виправляє.** Головне — не допускає публічного маніфесту. Без I-071
послідовні номери накладних дозволили б масово викачати вміст чужих посилок;
це подарунок злодію у відділенні чи під'їзді і пряме порушення приватності
(ліки, медичні вироби, подарунки).

**Що лишається відкритим за побудовою.** Сам LPN публічний — це трекінговий
номер, будь-хто може подивитися статус посилки (ADR-018, і так було завжди).
Публічним лишається факт відправлення і його маршрут; закритим стає вміст.

**Втрата `order_secret`** означає втрату доступу до маніфесту. Це прийнятно:
маніфест — довідкова інформація, а не джерело правди про товар. Дилер завжди
може перевидати його з новим секретом.

**Чого PRC не вирішує.** Кореляція за часом і розміром: спостерігач, що бачить
кілька посилок від одного відправника, робить висновки про обсяг діяльності.
Для цього потрібні заходи рівня перевізника, поза PIP.

---

## Open Questions / Відкриті питання

1. **Чи потрібен ShipmentManifest у ядрі, чи це модуль?** Автор схиляється до
   модуля «logistics», але це окреме рішення про структуру репозиторію
   (обговорюється поза цим PRC).
2. **Серійні номери екземплярів.** Свідомо не вводяться. Потрібні для гарантії
   на конкретний виріб і відкликання партії — окремий PRC, коли з'явиться
   запит.
3. **Формат `order_secret`.** Довжина, кодування, час життя — поки на розсуд
   дилера. Варто зафіксувати мінімум ентропії (напр. 128 біт).
4. **Історичний QR `{PID}:{LPN}`.** Приймати як застарілу форму назавжди чи
   з терміном?

---

## Copyright / Авторські права

Цей PRC ліцензовано на умовах **CC BY 4.0** — див. `LICENSE`.
