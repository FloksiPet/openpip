# Changelog

Всі значимі зміни у специфікації PIP документуються тут.  
All notable changes to the PIP Specification are documented here.

Формат: [Keep a Changelog](https://keepachangelog.com/en/1.0.0/)  
Версіонування: `MAJOR.MINOR` — дивись [GOVERNANCE.md](GOVERNANCE.md)

---

## [Unreleased]

Аудит посилальної цілісності документації, 2026-08-05. Специфікація не змінювалася.

### Added
- **`tests/test_reference_integrity.py`** — витягує кожне посилання з кожного публікованого
  документа (`§N`, `I-0xx`, `PRC-NNNN`, id тест-наборів, шляхи до файлів) і резолвить його
  проти артефакту, який його вирішує. У CI, job `check-docs` — на кожен push і PR.
- **AGENTS.md §8, правила 6–8** — кожне посилання MUST резолвитися; `§` без уточнення завжди
  означає майстер-специфікацію, власні розділи пишуться як `AGENTS.md §N`; живий документ
  описує наявний стан, а історія випадку йде сюди.
- **AGENTS.md §5.1–5.2** — умови V1–V4, за яких прогін вважається перевіркою, і вимоги R1–R3
  до самої програми перевірок.
- **`pip_core.parse_dns_txt()`** — парсер запису `_pip.<domain>` за §18.1. Реалізує рівно те,
  що §18.1 задає нормативно: перший токен `pip1`, `k=` алгоритм, `pubkey=` raw base64url без
  префікса, невідомі токени ігноруються, порядок токенів вільний.
- **Ранери для `D.8` і `D.4b.autodetect`** — `KNOWN_UNCOVERED` тепер порожній.
- **`parseDnsTxt()` у `reference/javascript/pip-core.js`** — дзеркало Python-версії, перевірене
  на тих самих семи випадках.
- **Ранери `D.8`, `D.4b.autodetect`, `D.4.payload` у JS-харнесі** і порт вимог R1–R3 туди ж.

### Changed
- **`test-vectors/pip-test-vectors.json`, набір `D.8`** приведено до §18.1: замість двох кейсів,
  що стверджували скасовані форми `pip1 pid=…/nonce=…` і `pip1 brand=… pid=*`, тепер сім, які
  перевіряють канонічну форму, вільний порядок токенів, ігнорування невідомих токенів, заборону
  префікса `base64url:` у DNS, чужий перший токен і непідтримуваний `k=`.
- **Набір `D.4b.autodetect`** переписано з абстрактних довжин на конкретні входи; усі пʼять
  кейсів тепер мають явний `must_pass`. Асиметрія з `D.8` задокументована в описі набору:
  префікс `base64url:` дозволений у `?pubkey=` (§22) і заборонений у DNS (§18.1).
- Через це змінилися числа векторів: було 61 кейс / 41 `must_pass`, стало **66 / 50**,
  і всі 50 виконуються.
- **Шість наборів позначено `"data_only": true`** з причиною: пʼять `I.*` (ліміти запитів,
  TTL, рівні доступу) і `E.2`. Це таблиці параметрів сервера openpip.org, якого ще не існує
  (Фаза 2) — прогоном векторів їх перевірити неможливо. Вони лишаються в FULL, щоб реалізатор
  їх бачив, але харнес називає їх довідковими даними і ніколи не рахує як покриття.

### Fixed
- **JS-харнес мовчки пропускав набори без ранера** (`if (!runner) continue;`) — та сама помилка,
  яку `c55fa6d` прибрав із Python-версії. Він звітував «37 з 37, implementation is PIP-compliant»,
  тоді як обовʼязкових кейсів 50: непоміченими лишалися `D.8` (7), `D.4b.autodetect` (5) і
  `D.4.payload` (1). Тепер обидві реалізації виконують однакові 50 кейсів і однаково звітують
  про обсяг; набір без ранера завершує прогін кодом 1.
- **Три рядки топік-індексу вказували на «Step 3» і «Step 4»** — документа з такою назвою в
  репозиторії ніколи не існувало. Власника двох із них має PRC-0006; третій (розбіжність
  §22 ↔ OpenAPI) лишається без власника, і це тепер сказано прямо.
- **Топік-індекс називав чужі тест-набори своїм покриттям**: життєвий цикл посилався на `E.2`,
  передача власності на `E.1` — навпаки. `E.1` має 10 виконуваних кейсів, `E.2` не має жодного,
  тож передача власності насправді не покрита.
- **PRC-0003 мав статус `Draft`, будучи вмердженим у майстер** (`42b0350`). Через це два waiver-и
  в `reference/python/test_pip.py` посилалися на нього як на чинний блокер; обидва зняті разом
  із написанням ранерів.
- **Застарілі числа прогону векторів** у `AGENTS.md` (36 з 36), `CONTRIBUTING.md` (42 з 42 і
  «17 наборів» замість 20), `impl/python.md` (двічі), `site/TZ.md` (38 з 38 під зеленою галочкою
  «проходить усі вектори»). Замінені на умови, яким результат мусить задовольняти.
- **`site/TZ.md`**: два з трьох критеріїв, зарахованих як виконані, виконані частково —
  підсумок готовності виправлено з 3 на 1.
- **`AGENTS.md §3, §4`** перелічували 5 схем із 6 — бракувало `schemas/feed-bundle.schema.json`.
- **13 самопосилань у `AGENTS.md`** записані як `§N`, хоча цей файл нумерує власні розділи 0–9,
  а майстер — 1–34; прочитати їх було неможливо.

### Removed
- **`esp_printer_audit.md`** — аудит коду принтера PForm, до протоколу PIP стосунку не має,
  містив 18 посилань на приватну кодову базу магазину.
- **`pilot/floksipet/NEXT_CHAT_BRIEF.md`, `pilot/floksipet/PIP_SIGNING_CHECKLIST.md`** виведені
  з-під контролю версій у `.gitignore` — це записки для передачі контексту між сесіями, які
  посилаються на приватну кодову базу.

---

## [2.2] — 2026-06-12

### Added
- **Розділ 31: Voluntary Ownership Transfer** — повний протокол передачі права власності на PID між виробниками. TransferOffer → TransferAccept/Reject → TransferComplete з escrow-periodом 30 днів. SQL: `pip_transfer_events`.
- **Розділ 32: PID Lifecycle States** — п'ять станів (`draft`, `active`, `pending_transfer`, `deprecated`, `archived`) зі строгою матрицею переходів. `archived` — термінальний стан без повернення.
- **Розділ 33: Feed File Structure** — канонічна структура файлу фіду на диску, правила хостингу, CORS вимоги.
- **Розділ 34: Feed Discovery** — алгоритм crawl із TTL за віком PID і статусом lifecycle.
- **Розділ 22.z: /search — Формат відповіді** — повний формат JSON відповіді пошукового endpoint.
- **Розділ 22.w: Snapshot Format** — структура файлу snapshot для федеративних індексів (`.ndjson.gz`).
- **API endpoints** — п'ять нових transfer endpoints: `POST /p/{pid}/transfer/offer`, `POST /p/{pid}/transfer/accept`, `POST /p/{pid}/transfer/reject`, `DELETE /p/{pid}/transfer/{offer_id}`, `GET /p/{pid}/transfer/pending`.
- **Інваріанти I-044 – I-051** — rate limits для `/verify` (I-044), fork detection (I-045), snapshot monotonic counter (I-046), `pip:status` у payload (I-047), `archived` термінальний (I-048), transfer escrow (I-049), feed_url after transfer (I-050), dealer listings validity (I-051).
- **Додаток E: Тест-вектори нових розділів** — E.1 (lifecycle transitions), E.2 (archived block).
- **Дорожня карта Phase 1** — нові пункти: розділи 31–34, fork detection (I-045), Search API, Snapshot API.
- **NFT аналогія** — секція між розділами 30 і 31 з детальним порівнянням PIP Transfer із NFT: що взято (transfer event log, new_owner pubkey, escrow), що відкинуто (блокчейн, газ, спекуляція).

### Fixed
- Виправлено заголовок Додатку D: `(v2.1)` → `(v2.2)`
- Виправлено `power_owner` → `brand_owner` у Розділі 31.6
- Оновлено `X-PIP-Version: 2.0` → `2.2` у прикладах заголовків відповіді
- Розділи 22.z і 22.w додано у Зміст
- Додано SQL колонку `pip_status` до `ALTER TABLE shop_products`
- Оформлено ADR-023 як формальний запис у Розділі 26

---

## [2.1] — 2026-06-01

### Added
- **Розділ 29: Challenge Mechanism** — триступенева система challenge для оскарження права власності на PID. Рівень 1 (самостійне вирішення), Рівень 2 (openpip.org арбітраж), Рівень 3 (майбутній DAO). ADR-023 inline.
- **Розділ 30: KeyRotation Procedure** — планова і аварійна ротація ключів. `KeyRotation` event type. SQL: `key_rotation_events`. Cooldown 30 днів між ротаціями.
- **Додаток D: Reconciled Test Vectors** — об'єднані і звірені тест-вектори D.1–D.9 включно з Python reference implementation (D.9).
- **Інваріанти I-038 – I-043** — Key Rotation cooldown (I-038), unique active key per PID (I-039), seq monotonicity after rotation (I-040), emergency path requirement (I-041), pending_rotation state (I-042), grace period for old key (I-043).
- **ADR-021** — Emergency KeyRotation без cooldown за умови DNS або `.well-known` підтвердження домену.
- **ADR-022** — openpip.org = CA + Index, не DNS Root.

### Fixed
- Уточнено поведінку `verify()` при base64url pubkey: автодетект формату, конвертація до hex перед обчисленням (I-036).
- Виправлено test vector D.4b — розбіжність між hex і base64url результатами.
- Уточнено `pip:prev_hash` для генезис-фіду: рівно 71 символ (7 + 64).

---

## [2.0.1] — 2026-05-15

### Fixed
- Виправлено формат `GENESIS_PREV_HASH`: прибрано пробіли, зафіксовано рівно 64 нулі після префіксу `sha256:`.
- Уточнено Base58 алфавіт: явно виключено символи `0`, `O`, `I`, `l`.
- Виправлено приклад DNS TXT record: відсутній пробіл між полями.
- Уточнено що `pip:seq` починається з `1`, не `0`.
- Додано ADR-R01, ADR-R02, ADR-R03 (retroactive) — рішення прийняті під час розробки v2.0 але не задокументовані.

### Security
- Уточнено що підпис обчислюється до додавання `pip:feed_hash` і `pip:feed_url` — ці поля MUST NOT входити у підписаний payload.

---

## [2.0] — 2026-05-01

### Перший публічний реліз / First public release

- Базова архітектура PID: `derive_pid(pubkey, nonce)` через SHA256 + Base58[0:16]
- `PIP_CONSTANT` і `PROTOCOL_ID` як математичні константи протоколу
- Ed25519 підписи (RFC 8032) для фідів
- Canonical JSON (RFC 8785) як обов'язковий формат перед підписом
- Hash chain (`pip:prev_hash` / `pip:seq`) для незмінності історії
- Публічний API (Розділи 1–22): `/register`, `/p/{pid}`, `/search`, `/verify`, `/export`, `/register/ping`, `/register/challenge`
- DNS-based верифікація і Access Levels 1–3
- Web Trust Score (alpha): DNS, DA, ДРПОУ, Schema.org, ping-activity сигнали
- Dealer Listings: незалежні від brand_owner, LPN-прив'язані
- SKU варіанти і ієрархія артикулів (Розділ 25)
- Deny List з Ed25519 підписом і локальним override (Розділ 24)
- Architecture Decision Records ADR-015 – ADR-020
- Тест-вектори Додатку A і B
- Appendix C: Field Registry

---

## Unreleased / У розробці

- `PRC-0001`: DID-метод `did:pip:{domain}:{pid}` для W3C DID Core compatibility
- `PRC-0002`: Batch PID registration endpoint для виробників рівня 3
- Арбітражна комісія (Roadmap Phase 3)
- Post-quantum signature migration plan

---

*PIP Specification — Open Protocol — openpip.org*  
*Maintainers: @pip-protocol — Contributions via PRC process → [GOVERNANCE.md](GOVERNANCE.md)*
