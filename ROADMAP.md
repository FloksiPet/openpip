# PIP Protocol — Roadmap

**Куди ми рухаємось і в якому порядку.**

> Статус у специфікації: Розділ 28. Цей файл — розширена версія з контекстом і мотивацією.  
> Дати орієнтовні. Пріоритети визначаються першими реалізаціями і feedback.

---

## Поточна версія: v2.2 (червень 2026)

**Що є:**
- Повна математична основа PID (derive_pid, verify, hash chain)
- Ed25519 підписи і Canonical JSON (RFC 8785)
- Публічний API (14 endpoints)
- Voluntary Ownership Transfer (Section 31)
- PID Lifecycle States (Section 32)
- Feed File Structure і Discovery (Sections 33–34)
- Python і JavaScript reference implementations
- JSON Schemas для всіх структур даних
- OpenAPI 3.0 специфікація
- Test vectors з CORE/FULL compliance рівнями

---

## Phase 1 — Core Protocol ✅ (поточна)

**Мета:** Специфікація достатньо повна щоб хтось міг написати першу реалізацію і зареєструвати перший реальний PID.

### Завершено:
- [x] PID derivation algorithm (Section 2)
- [x] Ed25519 signed feeds (Section 12)
- [x] Hash chain / immutable history (Section 13)
- [x] Public API endpoints (Section 22)
- [x] DNS-based verification, Access Levels 1–3 (Section 5)
- [x] Web Trust Score alpha (Section 6)
- [x] Dealer Listings (Section 8)
- [x] SKU variants (Section 25)
- [x] Deny List (Section 24)
- [x] Challenge Mechanism (Section 29)
- [x] KeyRotation Procedure (Section 30)
- [x] Voluntary Ownership Transfer (Section 31)
- [x] PID Lifecycle States (Section 32)
- [x] Feed Discovery / Crawler TTL (Section 34)
- [x] Snapshot Format (Section 22.w)
- [x] Python reference implementation
- [x] JavaScript ESM reference implementation
- [x] Test vectors (42 must_pass cases, CORE + FULL)
- [x] OpenAPI 3.0 spec
- [x] JSON Schemas (feed, dealer listing, transfer events, key rotation, discovery index)

### Відкрито з Phase 1:
- [ ] **OPEN-1:** Deny list governance — хто має право блокувати без апеляції?
- [ ] **OPEN-2:** Web Trust Score ваги — потрібна калібрація на реальних даних
- [ ] **OPEN-3:** Challenge Level 2 арбітраж — поки що openpip.org вирішує вручну

---

## Phase 2 — Trusted Index (Q3–Q4 2026)

**Мета:** Перший production індекс з реальними PIDs. Перші зовнішні реалізації.

### Критичний шлях:
- [ ] **Перший реальний PID** — зареєстрований через pform.org або openpip.org
- [ ] **pform.org інтеграція** — автоматична генерація PIP фідів при реєстрації товару
- [ ] **DNS верифікація Level 2** — automated challenge/verify flow
- [ ] **Web Trust Score v1** — перша стабільна формула ваг
- [ ] **Deny List автоматизація** — GitHub Actions для review → sign → publish
- [ ] **Snapshot endpoint** — production snapshot кожні 6 годин
- [ ] **PRC-0001: did:pip** — подача до W3C DID Working Group (залежить від bandwidth)

### Бажано для Phase 2:
- [ ] **Batch registration** (PRC-0002) — POST /register/batch для 100+ PIDs за раз
- [ ] **GMC feed export** — автоматична конвертація PID даних у Google Merchant Center формат
- [ ] **Перша незалежна реалізація** — будь-якою мовою окрім Python і JS
- [ ] **Перший незалежний індекс** — хтось запускає власний crawler і index

### Метрики успіху Phase 2:
- 100+ реальних PIDs в індексі
- 3+ незалежних реалізацій (CORE або FULL)
- 1+ незалежних індексів
- 0 критичних вразливостей

---

## Phase 3 — Federated Network (2027)

**Мета:** Мережа незалежних індексів. Протокол не залежить від openpip.org для функціонування.

### Технічні завдання:
- [ ] **Index federation protocol** — як незалежні індекси синхронізуються між собою
- [ ] **Fork detection across indexes** — якщо два індекси мають різні дані для одного PID
- [ ] **Arbitration committee** — формальна структура для Challenge Level 3 (OPEN-1)
- [ ] **Web Trust Score v2** — калібровані ваги на основі реальних даних Phase 2
- [ ] **EU Digital Product Passport** — сумісність з DPP регуляцією (якщо PRC-0001 прийнято)
- [ ] **DNSSEC підтримка** — рекомендований але не обов'язковий; документація і tools

### Екосистема:
- [ ] **W3C Community Group** — формальна подача PIP як Community Specification
- [ ] **GS1 partnership exploration** — GTIN → PID bridge для enterprise adoption
- [ ] **Nova Poshta API integration** — офіційна підтримка PIP у NP API (для UA ринку)
- [ ] **Перший EU marketplace** — хоча б один EU магазин читає PIP фіди

### Метрики успіху Phase 3:
- 10,000+ реальних PIDs
- 3+ незалежних індексів у різних країнах
- 1 W3C Community Group submission
- Challenge Level 3 має реальну процедуру (не тільки TODO)

---

## Phase 4 — Global Standard (2028+)

**Мета:** PIP стає де-факто стандартом для ідентифікації товарів у відкритому інтернеті.

### Довгострокові цілі:
- [ ] **10M+ PIDs** — масштаб де PIP стає корисним для пошукових систем
- [ ] **Schema.org extension** — `pip:pid` як офіційна Schema.org властивість
- [ ] **Post-quantum migration** — план переходу з Ed25519 на PQC алгоритм (Kyber/Dilithium) коли квантові загрози стануть практичними
- [ ] **ISO або IETF RFC** — формальна стандартизація через міжнародну організацію
- [ ] **Mobile SDK** — нативні iOS і Android бібліотеки для сканування і верифікації PID
- [ ] **Recall notifications** — механізм сповіщення через PID про відкликання товару (безпека)

### Що визначить успіх:
Якщо будь-який покупець у будь-якій країні може ввести 10-символьний код з упаковки і отримати верифіковані дані від виробника без посередника — це успіх.

---

## Як пропонувати зміни до roadmap

Roadmap — не закон. Він відображає поточне бачення.

- **Нова функція для Phase 1** → PRC процес (GOVERNANCE.md)
- **Зміна пріоритетів Phase 2–4** → GitHub Discussion
- **Партнерство або інтеграція** → dev@openpip.org

---

*Оновлено: червень 2026 — PIP Specification v2.2*
