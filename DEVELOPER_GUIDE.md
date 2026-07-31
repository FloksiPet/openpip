# DEVELOPER GUIDE: Що потрібно для розробки openpip.org

**Версія:** 1.0  
**Дата:** 2026-06-12

---

## Коротка відповідь

**ТЗ + специфікація v2.2 = достатньо для початку розробки Фази 0 і Фази 1.**

Але "достатньо почати" ≠ "достатньо щоб закінчити без питань".
Нижче — чесна карта того, що є, чого не вистачає і в якому порядку це матиме значення.

---

## Що у вас вже є (і це добре)

### Специфікація протоколу (PIP_Specification_v2.2.md)
- ✅ Математичне ядро: PID derivation, Ed25519, hash chain — реалізується без питань
- ✅ 51 інваріант — кожен = конкретна перевірка у коді
- ✅ SQL схема (Додаток B) — вставив і запустив міграцію
- ✅ 3 набори тест-векторів (A + D + E) — TDD від першого дня
- ✅ Transfer, Lifecycle, Deny Lists, Challenge, KeyRotation — все описано
- ✅ API формат помилок — розробник знає що повертати на кожну ситуацію

### ТЗ для openpip.org (site/TZ.md)
- ✅ Структура всіх сторінок сайту
- ✅ 14 API endpoints з request/response
- ✅ GitHub репозиторії: файлова структура, README зразки
- ✅ Фазування 0→1→2→3 з Definition of Done чеклістами
- ✅ Docker compose для self-hosted

---

## Чого не вистачає (і коли це стане проблемою)

### Не потрібно для Фази 0–1:

| Що | Коли потрібно | Обхід |
|----|---------------|-------|
| OpenAPI 3.0 YAML | Фаза 2 (зовнішні інтеграції) | Поки достатньо специфікації |
| Webhook format | Фаза 3 | Тільки Atom feed поки що |
| Security audit | Перед публічним лаунчем | Self-review по чеклісту нижче |
| Юридичні документи (ToS, Privacy Policy) | Перед публічним лаунчем | Шаблони є вільні |
| Governance документ | Фаза 3 (NGO/кооператив) | Не блокує розробку |

### Потрібно незабаром (Фаза 1–2):

**1. OpenAPI 3.0 специфікація** (`openapi.yaml`)  
Розробнику достатньо ТЗ. Але як тільки з'являться зовнішні інтегратори — їм потрібен machine-readable API spec. Генерується з наявного ТЗ за 1 день.

**2. Cron job план** (конкретні команди)  
ТЗ каже "cron кожні 6 годин для нових PIDs". Потрібно: `crontab.example` з реальними командами і параметрами. Це 20 рядків, але без них розробник витратить час на проектування.

**3. Конфігурація веб-сервера**  
Nginx/Apache правила для:
- `/.well-known/pip/*` → правильні CORS і Content-Type
- `/p/{pid}` → Content Negotiation (HTML vs JSON-LD)
- Rate limiting на рівні nginx (до PHP)

---

## Порядок розробки: що будувати першим

### День 1–3: Фундамент (нічого не видно, але все від цього залежить)

```
1. pip-protocol/spec репо на GitHub
   → README.md з 30-секундним прикладом
   → PIP_Specification_v2.2.md
   → test-vectors/vectors.json (з Appendix D)

2. pip-protocol/pip-py — Python reference library
   → keygen(), derive_pid(), verify()
   → Запустити всі вектори A + D + E
   → Якщо всі зелені → математика правильна
```

**Чому починати з Python бібліотеки, а не з сайту:**  
Бібліотека — це верифікація специфікації. Якщо вектори не збіглись — специфікація має помилку. Краще знайти це на День 2, а не після того як написаний весь бекенд.

---

### День 4–7: Бекенд ядро

```
3. MySQL міграція (Appendix B SQL)
   → Тести: INSERT → SELECT → verify()

4. PHP core:
   → PidVerifier.php     (verify() з I-036 pubkey conversion)
   → FeedCrawler.php     (завантаження + Ed25519 verify)
   → SchemaMapper.php    (invariant/localized → Schema.org)

5. Перший API endpoint: GET /p/{pid}
   → Тест: curl → JSON-LD з правильним Content-Type
```

---

### День 8–14: Публічна частина

```
6. POST /register/ping  (bootstrap)
7. GET /verify/{pid}    (stateless)
8. Лендінг (статичний HTML, без Next.js поки що)
9. /p/{pid} публічна картка
```

**На цьому етапі Фаза 0 закрита.** Перший PID живе. Кожен може надіслати ping.

---

### Тиждень 3–4: Довіра і пошук

```
10. DNS TXT checker (DnsTxtChecker.php)
11. Web Trust v1 (DNS + .well-known сигнали тільки)
12. GET /search (повнотекст, MySQL FULLTEXT спочатку)
13. ZOMBIE cleanup cron
14. /register wizard (WebCrypto у браузері)
```

---

## Чеклист безпеки (self-review перед публічним лаунчем)

### Криптографія
- [ ] Ed25519 підпис верифікується перед будь-яким записом у БД
- [ ] verify(pid, pubkey, nonce) виконується при кожному ping
- [ ] Canonical JSON (RFC 8785) — sort_keys, ensure_ascii=False, separators=(',',':')
- [ ] base64url → bytes → hex конверсія для pubkey (I-036)
- [ ] Немає своєї крипто — тільки libsodium / PyNaCl / TweetNaCl

### API
- [ ] Rate limiting на /register/ping (10/год per IP)
- [ ] Rate limiting на /verify (100/хв per IP) — I-044
- [ ] Всі POST endpoints валідують Content-Type: application/json
- [ ] Стандартний формат помилок (Розділ 22 spec)
- [ ] CORS: `Access-Control-Allow-Origin: *` для GET endpoints
- [ ] SQL: тільки prepared statements, ніякого string interpolation

### Feed crawling
- [ ] Timeout: 10s для завантаження фіду
- [ ] Max size: 512 KB
- [ ] Deny list перевірка перед записом (I-037)
- [ ] Fork detection (I-045): два фіди seq=N → admin alert
- [ ] Не слідувати redirect більше 2 разів

### Бізнес-логіка
- [ ] Transfer: offer_id унікальний
- [ ] Transfer: один pending transfer на PID
- [ ] Lifecycle: archived → active заборонено (I-048)
- [ ] Challenge: максимум 3 відкриті challenge per PID
- [ ] ZOMBIE: видалення тільки після email + 7 днів очікування

### Інфраструктура
- [ ] HTTPS скрізь (Let's Encrypt)
- [ ] Бекапи БД (щоденно)
- [ ] Логи помилок → моніторинг (не тільки файл)
- [ ] env змінні не в git

---

## Технічні рішення які потрібно прийняти перед стартом

Ці питання не покриті ТЗ навмисно — вони залежать від твоєї інфраструктури:

| Питання | Варіанти | Рекомендація |
|---------|----------|-------------|
| Full-text search | MySQL FULLTEXT / Elasticsearch / Meilisearch | MySQL FULLTEXT спочатку, міграція коли > 100K PIDs |
| Job queue для crawling | Redis Queue / DB-based queue / cron | DB queue (simple_queue таблиця) — менше залежностей |
| CDN для /p/{pid} | Cloudflare / без CDN | Cloudflare free tier (DDoS + cache) |
| Email для notifications | SMTP / Mailgun / SES | Mailgun — 1000 emails/місяць безкоштовно |
| Snapshot storage | S3 / Backblaze B2 / Wasabi | Backblaze B2 — найдешевший |
| Static site | Next.js / Astro / просто HTML | Astro — простіший за Next.js, SSG |

---

## Що можна робити паралельно

```
Трек A (протокол):               Трек B (сайт):
  pip-py бібліотека                Лендінг статичний
  PHP core + API                   /docs/getting-started
  test vectors                     /verify playground
        ↓                                ↓
     GET /p/{pid}            ←→   /p/{pid} картка
```

Трек A і Трек B незалежні. Один розробник може починати з будь-якого.

---

## Відповідь на питання "чи достатньо ТЗ"

**Для Фази 0 (GitHub + лендінг + core API):** Так, повністю достатньо.

**Для Фази 1 (Trust + Search + Register wizard):** Достатньо на 90%. Потрібно дописати:
- `crontab.example` (20 рядків)
- `nginx.conf` з Content Negotiation для `/p/{pid}`
- Конкретні ваги Web Trust (зараз 1.0-alpha, але цього вистачає)

**Для Фази 2 (Open standard + external integrations):** Потрібен OpenAPI 3.0 YAML.
Генерується з наявного ТЗ — не нова робота, а формалізація.

**Для Фази 3 (Ecosystem + NGO):** Потрібні юридичні документи і governance.
Це не технічна документація.

---

## Першочергові дії (завтра вранці)

```
1. git init pip-protocol/spec
   cp PIP_Specification_v2.2.md spec/v2.2/PIP_Specification.md
   cp vectors.json test-vectors/vectors.json

2. pip install pynacl
   python3 -c "from pip_protocol import derive_pid; print(derive_pid('3b6a27bc...', 'product:001'))"
   → повинно вивести: 5xcJLpHK3zUgNkT6

3. Якщо вивело → математика правильна → можна писати PHP
   Якщо не вивело → знайти розбіжність у специфікації до того як писати щось інше
```

---

*DEVELOPER_GUIDE v1.0 — 2026-06-12*
