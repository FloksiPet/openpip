# PIP Protocol — Governance

**Як розвивається протокол. Хто вирішує. Як брати участь.**

> English version below — [Jump to English](#english)

---

## Принцип

PIP — відкритий протокол. Його корінь — математична константа, не компанія і не сервер. Це означає: жодна організація не може «закрити» або «захопити» протокол. Але це ж означає що потрібен чіткий процес для змін — щоб протокол розвивався передбачувано і довіра до нього зростала.

Одне правило понад усе: **специфікація — це закон. Не сервер. Не адміністратор.**

---

## Версії і сумісність

```
MAJOR.MINOR

2.2  ← поточна
│ │
│ └── MINOR: нові можливості, зворотньо сумісні
└──── MAJOR: зміни що ламають сумісність (дуже рідко)
```

**MINOR-версія** (2.2 → 2.3):
- Нові розділи і endpoints
- Нові інваріанти (I-xxx)
- Нові тест-вектори
- Роз'яснення неоднозначних місць
- Реалізації v2.2 MUST залишатись сумісними з v2.3

**MAJOR-версія** (2.x → 3.0):
- Зміна формули derive_pid()
- Зміна PIP_CONSTANT
- Зміна алгоритму підпису
- Вимагає явного шляху міграції
- Мінімум 12 місяців попередження

**Patch** (документальні виправлення):
- Виправлення опечаток
- Уточнення без зміни поведінки
- Не змінює номер версії

---

## Як запропонувати зміну

### Крок 1 — Discussion

Відкрийте GitHub Discussion у категорії `Protocol Changes` з:
- Назвою проблеми яку вирішує зміна
- Чому поточна специфікація не вирішує це
- Приблизним рішенням

Обговорення відкрите для всіх.

### Крок 2 — PIP Request for Comments (PRC)

Якщо Discussion набирає підтримку → оформлюється як PRC:

```
PRC-{number}: {Short title}
Status: Draft | Review | Accepted | Rejected | Withdrawn
Author: {GitHub handle}
Created: {YYYY-MM-DD}
Spec version: 2.x
```

Шаблон: `/prc/PRC-TEMPLATE.md`

PRC MUST містити:
- Проблему
- Рішення (конкретні зміни у специфікації у форматі «до/після»)
- Вплив на існуючі реалізації
- Тест-вектори для нового поводження

### Крок 3 — Review period

| Тип зміни | Мінімальний review | Хто вирішує |
|-----------|-------------------|-------------|
| Editorial (виправлення) | 7 днів | Core maintainer |
| MINOR новий розділ | 21 день | Core maintainers (більшість) |
| MINOR breaking-adjacent | 30 днів | Core maintainers + community vote |
| MAJOR | 90 днів | Загальний консенсус |

### Крок 4 — Merge

Прийнятий PRC → Pull Request у `spec/v{next}/` → merge → новий реліз.

---

## Core Maintainers

Core Maintainers — люди з правом merge у специфікацію. Вони:
- Несуть відповідальність за технічну коректність
- Не є «власниками» протоколу — вони «охоронці специфікації»
- Можуть бути замінені через community vote

**Поточні Core Maintainers:**

| Handle | Роль |
|--------|------|
| @pip-protocol | Початковий автор специфікації |

*Список оновлюється при додаванні нових maintainers.*

### Як стати Core Maintainer

1. Мінімум 3 прийнятих PRC
2. Активна участь в Reviews протягом 6+ місяців
3. Номінація будь-яким існуючим Core Maintainer
4. Відсутність заперечень протягом 14 днів

---

## Deny List Governance

Deny List (`deny-lists/global.json`) — окремий процес від специфікації.

**Додавання до Deny List:**
- GitHub Issue в `pip-protocol/deny-lists`
- Обов'язкові докази (логи, скрипти, timestamps)
- Review протягом 48 годин (критичне) або 7 днів (звичайне)
- Рішення Core Maintainer або більшістю maintainers

**Видалення з Deny List:**
- GitHub Issue з доказами виправлення ситуації
- Review 7 днів
- Автоматично після `expires` дати (якщо вказана)

**Публічний ключ Deny List:**
```
DENY_LIST_SIGNING_PUBKEY=base64url:{ФІКСУЄТЬСЯ_ПРИ_ПЕРШОМУ_ДЕПЛОЇ}
```
Зміна ключа = нова MINOR-версія специфікації.

---

## Форк протоколу

PIP — відкритий. Будь-хто може форкнути специфікацію.

Якщо ви форкаєте PIP:
- **MUST** змінити `PIP_CONSTANT` (PIDs не повинні перетинатися)
- **MUST** змінити `PROTOCOL_ID` відповідно
- **SHOULD** чітко назвати форк інакше ніж «PIP»
- **MAY** зберегти Schema.org сумісність

Форк що зберігає `PIP_CONSTANT` = несумісна реалізація, не форк.

---

## Мовна політика

Специфікація офіційно існує двома мовами:
- 🇺🇦 Українська — первинна
- 🇬🇧 English — обов'язковий переклад

При розбіжності — українська версія є авторитетною.

PRC можна писати будь-якою мовою. Прийнятий PRC перекладається maintainers.

---

## Вирішення конфліктів

Якщо Core Maintainers не можуть досягти консенсусу:
- **Фаза 1 (до 30 днів):** розширене обговорення в GitHub Discussion
- **Фаза 2 (до 60 днів):** голосування серед зареєстрованих реалізаторів (один голос на реалізацію)
- **Фаза 3:** арбітражна комісія (формується у Фазі 3 дорожньої карти)

---

## Що НІКОЛИ не може бути змінено через PRC

Це незмінні константи протоколу. Їх зміна = нова MAJOR-версія з 12+ місяцями попередження:

```
PIP_CONSTANT = "3.14159265358979323846264338327950288"
BASE58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZ..."
Алгоритм Ed25519 (RFC 8032)
Canonical JSON (RFC 8785)
```

---

<a name="english"></a>

---

# PIP Protocol — Governance (English)

**How the protocol evolves. Who decides. How to participate.**

---

## Principle

PIP is an open protocol. Its root is a mathematical constant, not a company or a server. This means no organization can "shut down" or "capture" the protocol. But it also means there must be a clear process for changes — so the protocol evolves predictably and trust grows over time.

One rule above all: **the specification is the law. Not the server. Not the administrator.**

---

## Versions and compatibility

```
MAJOR.MINOR

2.2  ← current
│ │
│ └── MINOR: new features, backwards compatible
└──── MAJOR: breaking changes (very rare)
```

**MINOR version** (2.2 → 2.3):
- New sections and endpoints
- New invariants (I-xxx)
- New test vectors
- Clarification of ambiguous language
- v2.2 implementations MUST remain compatible with v2.3

**MAJOR version** (2.x → 3.0):
- Change to derive_pid() formula
- Change to PIP_CONSTANT
- Change to signing algorithm
- Requires explicit migration path
- Minimum 12 months notice

**Patch** (documentation fixes only):
- Typo corrections
- Clarifications without behavior change
- Does not change version number

---

## How to propose a change

### Step 1 — Discussion

Open a GitHub Discussion in the `Protocol Changes` category with:
- The name of the problem the change addresses
- Why the current specification doesn't solve it
- A rough proposed solution

Discussions are open to everyone.

### Step 2 — PIP Request for Comments (PRC)

If a Discussion gains support → it becomes a formal PRC:

```
PRC-{number}: {Short title}
Status: Draft | Review | Accepted | Rejected | Withdrawn
Author: {GitHub handle}
Created: {YYYY-MM-DD}
Spec version: 2.x
```

Template: `/prc/PRC-TEMPLATE.md`

A PRC MUST include:
- The problem
- The solution (specific before/after changes to the spec)
- Impact on existing implementations
- Test vectors for the new behavior

### Step 3 — Review period

| Change type | Minimum review | Who decides |
|-------------|---------------|-------------|
| Editorial (fixes) | 7 days | Core maintainer |
| MINOR new section | 21 days | Core maintainers (majority) |
| MINOR breaking-adjacent | 30 days | Core maintainers + community vote |
| MAJOR | 90 days | General consensus |

### Step 4 — Merge

Accepted PRC → Pull Request to `spec/v{next}/` → merge → new release.

---

## Core Maintainers

Core Maintainers are people with merge rights to the specification. They:
- Are responsible for technical correctness
- Are NOT "owners" of the protocol — they are "guardians of the specification"
- Can be replaced through community vote

**Current Core Maintainers:**

| Handle | Role |
|--------|------|
| @pip-protocol | Original specification author |

*List updated as maintainers are added.*

### How to become a Core Maintainer

1. At least 3 accepted PRCs
2. Active participation in Reviews for 6+ months
3. Nomination by any existing Core Maintainer
4. No objections within 14 days

---

## Deny List Governance

The Deny List (`deny-lists/global.json`) follows a separate process from the specification.

**Adding to the Deny List:**
- GitHub Issue in `pip-protocol/deny-lists`
- Evidence required (logs, scripts, timestamps)
- Review within 48 hours (critical) or 7 days (standard)
- Decision by Core Maintainer or majority of maintainers

**Removal from the Deny List:**
- GitHub Issue with evidence of remediation
- 7-day review period
- Automatic after the `expires` date (if set)

**Deny List signing public key:**
```
DENY_LIST_SIGNING_PUBKEY=base64url:{FIXED_AT_FIRST_DEPLOY}
```
Changing this key = new MINOR version of the specification.

---

## Forking the protocol

PIP is open. Anyone can fork the specification.

If you fork PIP:
- **MUST** change `PIP_CONSTANT` (PIDs must not collide)
- **MUST** change `PROTOCOL_ID` accordingly
- **SHOULD** name the fork something other than "PIP"
- **MAY** retain Schema.org compatibility

A fork that keeps the same `PIP_CONSTANT` = an incompatible implementation, not a fork.

---

## Language policy

The specification officially exists in two languages:
- 🇺🇦 Ukrainian — primary
- 🇬🇧 English — required translation

In case of discrepancy — the Ukrainian version is authoritative.

PRCs may be written in any language. Accepted PRCs are translated by maintainers.

---

## Conflict resolution

If Core Maintainers cannot reach consensus:
- **Phase 1 (up to 30 days):** extended discussion in GitHub Discussion
- **Phase 2 (up to 60 days):** vote among registered implementors (one vote per implementation)
- **Phase 3:** arbitration committee (established in Roadmap Phase 3)

---

## What can NEVER be changed via PRC

These are immutable protocol constants. Changing them = new MAJOR version with 12+ months notice:

```
PIP_CONSTANT = "3.14159265358979323846264338327950288"
BASE58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZ..."
Ed25519 algorithm (RFC 8032)
Canonical JSON (RFC 8785)
```

---

*This document is part of PIP Specification v2.2 — Open Protocol — openpip.org*
