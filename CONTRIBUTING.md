# Contributing to PIP Protocol

Дякуємо що хочете зробити PIP кращим.  
Thanks for wanting to make PIP better.

---

## Зміст / Contents

- [Типи внесків](#types)
- [Середовище розробки](#setup)
- [Запуск тестів](#tests)
- [Pull Request процес](#pr)
- [Пропонування змін до протоколу (PRC)](#prc)
- [Стиль коду](#style)
- [Переклади](#translations)

---

<a name="types"></a>
## Що можна покращити

| Тип | Що це | Де |
|-----|-------|-----|
| 🐛 Помилка в документі | Опечатка, неточність у spec | Issue → PR |
| 📖 Документація | README, guides, коментарі | Issue → PR |
| 🧪 Тест-вектор | Новий кейс для test-vectors.json | Issue → PR |
| 🚌 Перевізник | Додати до registry/carriers.json | PR |
| ⚙️ Зміна протоколу | Нова функція, нова поведінка | [PRC процес](#prc) |
| 🔐 Вразливість | Проблема безпеки | **НЕ issue** → security@openpip.org |

---

<a name="setup"></a>
## Середовище розробки

### Мінімальні вимоги
- Python 3.11+ (для reference implementation і тестів)
- Node.js 18+ (для JS reference implementation)
- Git

### Клонування

```bash
git clone https://github.com/pip-protocol/pip-protocol.git
cd pip-protocol
```

### Python

```bash
# Переходимо до reference implementation
cd reference/python

# Встановлюємо залежності (їх мінімум — тільки стандартна бібліотека)
# pip_core.py потребує тільки hashlib, json, base64, re — все вбудовано

# Перевіряємо що все працює
python pip_core.py
# Очікувана відповідь: ✅ pip_core self-check passed
```

### Node.js

```bash
cd reference/javascript

# pip-core.js не має зовнішніх залежностей
# Перевіряємо
node --input-type=module <<'EOF'
import { derivePid } from "./pip-core.js";
const pid = await derivePid(
  "3b6a27bcceb6a42d62a3a8d02a6f0d73653215771de243a63ac048a18b59da29",
  "handmade-zucchini-red-2026"
);
console.log(pid === "2QMbLiwWmfnoLDHB" ? "✅ JS self-check passed" : "❌ FAIL: " + pid);
EOF
```

---

<a name="tests"></a>
## Запуск тестів

### Всі тести (Python)

```bash
cd reference/python
python test_pip.py
```

### Конкретний набір

```bash
python test_pip.py D.2           # тільки PID derivation
python test_pip.py E.1           # тільки lifecycle transitions
python test_pip.py D.3.canonical_json
```

### Перевірка рівня сумісності

```bash
python test_pip.py --compliance CORE   # 6 наборів із 20 — базова сумісність
python test_pip.py --compliance FULL   # всі 20 наборів
```

> ⚠️ **Частковий запуск не є результатом.** `--compliance CORE` і запуск одного набору
> перевіряють рівно свій обсяг і нічого поза ним. Для PR зараховується **тільки**
> `--compliance FULL` — див. AGENTS.md §5.1, вимога **V1**.

### Очікуваний результат

**Не звіряйтеся з переписаним сюди виводом.** Переписаний вивід фіксує один момент,
а читається як стала вимога. Звіряйтеся з умовами, яким результат МУСИТЬ задовольняти:

- код виходу `0`;
- кожен `must_pass` кейс або виконано, або він названий у списку непокритих разом із
  причиною та документом, який має його закрити;
- підсумковий рядок сам заявляє свій обсяг покриття, а не лише факт проходження.

Актуальні числа завжди бере `test-vectors/pip-test-vectors.json`, а не цей файл:
станом на 2026-08-05 це 20 наборів / 66 кейсів / 50 `must_pass`.

Якщо щось не пройшло → це або баг у reference implementation, або тест-вектор потребує уточнення. Відкрийте Issue.

---

<a name="pr"></a>
## Pull Request процес

### 1. Fork і гілка

```bash
git checkout -b fix/typo-section-31-6
# або
git checkout -b feat/add-carrier-inpost-pl
```

### 2. Що перевіряємо перед PR

- [ ] `python test_pip.py --compliance FULL` — всі проходять
- [ ] Зміни в spec: відповідний тест-вектор доданий або обновлений
- [ ] Зміни в carriers.json: всі обов'язкові поля заповнені
- [ ] Зміни в spec: CHANGELOG.md оновлений у секції `Unreleased`
- [ ] Переклад: якщо змінено UА — оновлений EN, і навпаки

### 3. Назва PR

```
fix: виправлено power_owner → brand_owner у Section 31.6
feat: додано перевізника InPost Poland
docs: оновлено README_EN аналогія VIN → ISBN
test: додано вектор D.3.cj.<N> для null значень
```

Префікси: `fix:` `feat:` `docs:` `test:` `refactor:` `chore:`

### 4. Що НЕ робимо в PR

- Не змінюємо `PIP_CONSTANT`, `PROTOCOL_ID`, `BASE58_ALPHABET`, алгоритм Ed25519 — це зміни протоколу, вони йдуть через [PRC](#prc)
- Не додаємо залежності до reference implementations
- Не виправляємо "зрозуміло і так" — якщо неоднозначність існує для вас, вона існує для всіх

---

<a name="prc"></a>
## Пропонування змін до протоколу (PRC)

Зміна поведінки протоколу (нові endpoints, нові invariant поля, нові lifecycle стани) — це не PR.  
Це **PRC (PIP Request for Comments)**.

### Алгоритм

```
1. Відкрийте GitHub Discussion у категорії "Protocol Changes"
   Опишіть проблему. НЕ рішення — спочатку проблему.

2. Якщо обговорення набирає підтримку (мінімум 2 коментарі +1):
   Скопіюйте /prc/PRC-TEMPLATE.md → /prc/PRC-XXXX-your-title.md
   Заповніть всі розділи.

3. Відкрийте PR з цим файлом.
   Maintainer позначить як "Review".

4. Review period: 7–90 днів залежно від типу зміни (GOVERNANCE.md).

5. Прийнятий PRC → merge у специфікацію → нова версія.
```

### Шаблон PRC

`/prc/PRC-TEMPLATE.md`

### Приклади хороших і поганих PRC

❌ **Поганий:** "Треба додати підтримку WebSocket"  
✅ **Хороший:** "PRC-0003: Real-time feed update notification via Server-Sent Events для індексів з >1M PIDs"

❌ **Поганий:** "Специфікація незрозуміла"  
✅ **Хороший:** "PRC-0004: Уточнення поведінки verify() при pubkey у форматі 'hex:' prefix"

---

<a name="style"></a>
## Стиль коду

### Python (`pip_core.py`, `test_pip.py`)

- Python 3.11+, тільки стандартна бібліотека
- Type hints обов'язкові для публічних функцій
- Docstring: перший рядок — що робить, потім — алгоритм і посилання на тест-вектори
- Форматування: black-compatible (88 символів на рядок)
- Ніяких f-рядків для canonical JSON — тільки конкатенація

### JavaScript (`pip-core.js`)

- ESM (import/export), без CommonJS
- Async/await для SHA-256 (SubtleCrypto API)
- JSDoc для всіх публічних функцій
- Без зовнішніх залежностей
- Node.js 18+ і browser-compatible

### JSON (schemas, vectors, carriers)

- 2-пробільний indent
- Ключі в порядку: спочатку `_meta`, потім основні дані
- `$comment` і `_comment` для пояснень — не в production полях
- Всі `$ref` — відносні, не абсолютні URL

### Markdown (spec, docs)

- Специфікація — тільки через PRC
- Документи — PR напряму
- Заголовки: `##` для розділів, `###` для підрозділів
- Таблиці для порівнянь, не вкладені списки
- УА першою мовою, EN нижче в тому ж файлі

---

<a name="translations"></a>
## Переклади

Офіційні мови: 🇺🇦 Українська (авторитетна) + 🇬🇧 English (обов'язковий переклад).

Неофіційні переклади (PL, DE, FR тощо):
- Розміщуйте у `/translations/{lang}/`
- Додайте рядок у `IMPLEMENTATIONS.md` у секцію Translations
- Maintainers не гарантують актуальність неофіційних перекладів

---

## Питання?

- **Технічне питання про специфікацію** → GitHub Discussion (Q&A)
- **Баг у коді** → GitHub Issue
- **Вразливість безпеки** → security@openpip.org (не публічно!)
- **Питання про API openpip.org** → api@openpip.org

---

*Дякуємо за внесок у відкриту інфраструктуру для товарів світу.*  
*Thanks for contributing to open product infrastructure for the world.*
