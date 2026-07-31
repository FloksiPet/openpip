# PIP Protocol — Implementations Registry

Реєстр відомих реалізацій PIP Protocol.  
Registry of known PIP Protocol implementations.

---

## Як зареєструвати свою реалізацію

1. Пройдіть тести: `python test_pip.py --compliance CORE` (мінімум) або `FULL`
2. Відкрийте Pull Request що додає рядок у відповідну таблицю нижче
3. Вкажіть рівень сумісності: `CORE` або `FULL` (чесно)
4. Вказувати `FULL` без проходження всіх 42 тест-кейсів — порушення довіри

---

## Reference Implementations (офіційні)

| Мова | Файл | Автор | Рівень | Версія spec |
|------|------|-------|--------|-------------|
| Python 3.11+ | `reference/python/pip_core.py` | @pip-protocol | FULL | 2.2 |
| JavaScript ESM | `reference/javascript/pip-core.js` | @pip-protocol | FULL | 2.2 |

---

## Community Implementations

*Список порожній — ваша реалізація може бути першою.*

| Мова | Репозиторій | Автор | Рівень | Версія spec | Примітки |
|------|-------------|-------|--------|-------------|----------|
| — | — | — | — | — | — |

### Додати свою реалізацію

Відкрийте PR і додайте рядок у таблицю вище.

Шаблон рядка:
```
| PHP 8.2 | https://github.com/you/pip-php | @you | CORE | 2.2 | Composer package |
```

Обов'язкові поля:
- `Мова/Language` — назва мови і мінімальна версія
- `Репозиторій` — публічний URL
- `Автор` — GitHub handle
- `Рівень` — `CORE` або `FULL` (результат `test_pip.py --compliance`)
- `Версія spec` — версія специфікації проти якої перевірялись

---

## Integrations (платформи що підтримують PIP)

*Список порожній — ваша платформа може бути першою.*

| Платформа | URL | Тип інтеграції | Дата |
|-----------|-----|---------------|------|
| — | — | — | — |

### Типи інтеграцій

- `feed-publisher` — платформа генерує і хостить PIP-сумісні фіди
- `index-reader` — платформа читає PIP фіди і використовує дані
- `full-node` — платформа і публікує, і індексує
- `verify-only` — платформа верифікує PIDs для покупців

---

## Compliance claim format

Якщо ваш продукт підтримує PIP, використовуйте такий рядок:

```
PIP-compatible v2.2 [CORE]
```
або
```
PIP-compatible v2.2 [FULL]
```

У `package.json`:
```json
{
  "keywords": ["pip-protocol", "pip-compatible", "pip-v2.2-core"]
}
```

У README вашої реалізації:
```markdown
[![PIP CORE](https://img.shields.io/badge/PIP-v2.2%20CORE-blue)](https://openpip.org)
```

---

## Translations (неофіційні переклади специфікації)

*Офіційні мови: 🇺🇦 UA (авторитетна) + 🇬🇧 EN. Нижче — неофіційні, community-maintained.*

| Мова | Файл | Перекладач | Версія spec | Актуальність |
|------|------|------------|-------------|--------------|
| — | — | — | — | — |

---

## Відомі індекси (незалежні від openpip.org)

*Кожен може запустити власний PIP індекс використовуючи snapshot API.*

| URL | Оператор | Регіон | Snapshot URL | Запущено |
|-----|---------|--------|-------------|---------|
| https://openpip.org | @pip-protocol | Глобальний | https://openpip.org/api/v1/snapshot | 2026 |

### Як запустити власний індекс

1. Завантажте початковий snapshot: `GET https://openpip.org/api/v1/snapshot`
2. Індексуйте PID фіди з snapshot
3. Налаштуйте crawler за правилами розділу 34.2 специфікації
4. Підключіть deny list верифікацію (Section 24.5)
5. Зареєструйте свій індекс у цьому файлі через PR

---

*Хочете бути в реєстрі першими? Відкрийте PR.*  
*Want to be the first in the registry? Open a PR.*
