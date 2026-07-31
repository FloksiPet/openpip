# Security Policy / Політика безпеки

## Reporting a Vulnerability / Повідомлення про вразливість

---

### 🇺🇦 Українська

**Якщо ви знайшли проблему безпеки — не публікуйте її публічно.**

Надішліть звіт на: **security@openpip.org**

Або через GitHub: [Security Advisories](https://github.com/pip-protocol/pip-protocol/security/advisories/new) (приватно)

**Що включити у звіт:**
- Опис вразливості
- Кроки для відтворення
- Потенційний вплив
- Ваш контакт для зворотнього зв'язку (необов'язково)

**Часові межі відповіді:**

| Тип | SLA відповіді | SLA виправлення |
|-----|--------------|----------------|
| Критична (злам криптографії, підробка підпису) | 24 години | 72 години |
| Висока (обхід verify(), ін'єкція в deny list) | 48 години | 7 днів |
| Середня (API abuse, rate limit bypass) | 7 днів | 30 днів |
| Низька (інформаційна, edge case) | 14 днів | Наступна MINOR версія |

**Відповідальне розкриття:**
- Ми підтверджуємо отримання звіту протягом SLA
- Повідомляємо вас до публічного розкриття
- Вказуємо вас у changelog (якщо хочете)
- Не вживаємо юридичних дій проти сумлінних дослідників

---

### 🇬🇧 English

**If you found a security issue — please do not disclose it publicly.**

Send your report to: **security@openpip.org**

Or via GitHub: [Security Advisories](https://github.com/pip-protocol/pip-protocol/security/advisories/new) (private)

**What to include:**
- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Your contact for follow-up (optional)

**Response timelines:**

| Type | Response SLA | Fix SLA |
|------|-------------|---------|
| Critical (cryptography break, signature forgery) | 24 hours | 72 hours |
| High (verify() bypass, deny list injection) | 48 hours | 7 days |
| Medium (API abuse, rate limit bypass) | 7 days | 30 days |
| Low (informational, edge case) | 14 days | Next MINOR release |

**Responsible disclosure:**
- We acknowledge your report within the SLA
- We notify you before public disclosure
- We credit you in the changelog (if you wish)
- We do not take legal action against good-faith researchers

---

## Scope / Область відповідальності

**In scope (вразливості які нас цікавлять):**

- Обхід `verify(pid, pubkey, nonce)` — будь-який спосіб прийняти невалідний PID
- Підробка підпису Ed25519 фіду
- Атаки на hash chain (`pip:prev_hash` / `pip:seq`)
- Ін'єкція у deny list або підробка підпису deny list
- Обхід rate limits у критичних endpoints
- Витік приватних даних через публічний API
- Атаки на Emergency KeyRotation процедуру
- DNS spoofing що обходить Access Level 2 верифікацію

**Out of scope (не в нашій відповідальності):**

- Соціальна інженерія (phishing проти користувачів)
- DoS через легітимний трафік
- Вразливості в третьосторонніх реалізаціях (звертайтесь до їх maintainers)
- Теоретичні атаки без proof-of-concept
- Слабкість яка вже є у відкритих питаннях (Open — v2.2)

---

## Криптографічні передумови / Cryptographic assumptions

PIP безпека базується на:

- **Ed25519** (RFC 8032) — стійкість до злому поточними комп'ютерами
- **SHA-256** — стійкість до колізій і прообразів
- **Base58** — тільки для кодування, не для безпеки

**Відомі обмеження (не є вразливостями):**

- Квантові комп'ютери достатньої потужності зламають Ed25519. Це загроза для всіх Ed25519-based систем, не специфічна для PIP. Міграція на post-quantum алгоритми = MAJOR версія протоколу коли це стане практичною загрозою.
- Колізії PID (імовірність ~10⁻¹⁸ для двох різних пар pubkey+nonce) математично можливі але практично нереальні при будь-якому реалістичному масштабі.
- DNS-based верифікація (Access Level 2) залежить від безпеки DNS. DNSSEC рекомендується але не обов'язковий для базової функціональності.

---

## Версії що підтримуються / Supported versions

| Версія специфікації | Статус безпеки |
|--------------------|---------------|
| 2.2 (поточна) | ✅ Повна підтримка |
| 2.1 | ⚠️ Тільки критичні виправлення |
| 2.0.x | ❌ Не підтримується |
| 1.x (legacy) | ❌ Не підтримується |

---

*PIP Specification v2.2 — security@openpip.org*
