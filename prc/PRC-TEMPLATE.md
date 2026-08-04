---
prc: 0000
title: "Короткий заголовок англійською / Short English title"
status: Draft
type: Standard | Informational | Process
author: "@github-handle"
created: YYYY-MM-DD
updated: YYYY-MM-DD
spec-version: "2.2"
discussions-to: "https://github.com/pip-protocol/pip-protocol/discussions/{number}"
replaces: null
superseded-by: null
---

<!--
  Інструкція: Скопіюйте цей файл у /prc/PRC-XXXX-short-title.md
  Instructions: Copy this file to /prc/PRC-XXXX-short-title.md
  Replace XXXX with the next available PRC number.
  Delete all comment blocks before submitting.
-->

# PRC-XXXX: [Title]

**Status:** Draft  
**Type:** Standard *(Standard | Informational | Process)*

---

## Abstract / Анотація

<!--
  2-3 речення. Чітко і конкретно — що змінює цей PRC.
  2-3 sentences. What exactly this PRC changes.
-->

Короткий опис пропозиції. Максимум 5 рядків.

---

## Motivation / Мотивація

<!--
  Яка проблема існує зараз?
  Чому специфікація v2.x не вирішує цього?
  Наведіть конкретний приклад або сценарій.
-->

### Проблема / Problem

Опишіть конкретну проблему або прогалину у поточній специфікації.

### Чому зараз / Why now

Чому це важливо вирішити у наступній MINOR версії, а не пізніше.

---

## Specification / Специфікація

<!--
  Конкретні зміни у форматі ДО/ПІСЛЯ.
  Для кожної зміни — окремий підрозділ.
  Посилайтесь на конкретні розділи специфікації (Section N, I-NNN, ADR-NNN).
-->

### Зміна 1: [Назва]

**Розділ:** N.N  
**Тип:** Новий розділ | Зміна | Видалення

**ДО:**
```
[точний текст або код з поточної специфікації]
```

**ПІСЛЯ:**
```
[новий текст або код]
```

**Пояснення:** Чому саме так.

---

*(Повторіть для кожної зміни)*

---

## Backwards Compatibility / Зворотня сумісність

<!--
  Чи зламає ця зміна існуючі реалізації?
  Якщо так — опишіть шлях міграції.
  Якщо ні — скажіть явно "Повністю зворотньо сумісна".
-->

### Вплив на існуючі реалізації

- [ ] Реалізації v2.x, що не підтримують цей PRC, продовжать працювати
- [ ] Реалізації v2.x потребують оновлення для роботи з новими даними
- [ ] MAJOR несумісність (вимагає PRC типу MAJOR)

### Шлях міграції *(якщо потрібно)*

Опишіть покроково як існуюча реалізація переходить на нову поведінку.

---

## Test Vectors / Тест-вектори

<!--
  ОБОВ'ЯЗКОВО для Standard type PRC.
  Нові кейси що будуть додані у test-vectors/pip-test-vectors.json.
  Формат: такий самий як у pip-test-vectors.json.
-->

```json
{
  "id": "PRC-XXXX",
  "name": "Назва нового функціоналу",
  "cases": [
    {
      "id": "PRC-XXXX.1",
      "description": "Успішний сценарій",
      "input": {},
      "expected": {},
      "must_pass": true
    },
    {
      "id": "PRC-XXXX.2",
      "description": "Хибний сценарій — MUST повернути false/error",
      "input": {},
      "expected": false,
      "must_pass": true
    }
  ]
}
```

---

## Reference Implementation / Референсна реалізація

<!--
  Необов'язково, але дуже бажано.
  Посилання на гілку/PR з реалізацією.
  Або мінімальний Python/JS псевдокод що демонструє логіку.
-->

```python
# Мінімальна Python демонстрація нової поведінки
def new_feature(input):
    # ...
    pass
```

Або: *"Референсна реалізація буде надана після прийняття PRC."*

---

## Security Considerations / Міркування безпеки

<!--
  Чи вводить цей PRC нові ризики безпеки?
  Якщо ні — напишіть явно "Немає нових ризиків безпеки."
  Якщо так — опишіть детально.
-->

*(Опишіть або "Немає нових ризиків безпеки.")*

---

## Open Questions / Відкриті питання

<!--
  Питання що залишились відкритими і потребують вирішення під час Review.
  Видаліть цей розділ якщо відкритих питань немає.
-->

1. **[Питання 1]** — Опис питання і можливі варіанти.
2. **[Питання 2]** — ...

---

## Copyright / Авторські права

Цей PRC ліцензовано на умовах **CC BY 4.0** (як і решта прози в `prc/` та `spec/`) — див. `LICENSE`.  
This PRC is licensed under **CC BY 4.0**, like all prose in `prc/` and `spec/` — see `LICENSE`.

---

<!--
  CHECKLIST для автора перед подачею:
  AUTHOR CHECKLIST before submission:

  [ ] prc: номер заповнено / number filled
  [ ] title: конкретний і короткий / specific and short
  [ ] status: Draft
  [ ] author: ваш GitHub handle / your GitHub handle
  [ ] created: дата сьогодні / today's date
  [ ] Motivation: конкретна проблема, не абстрактна / concrete problem
  [ ] Specification: ДО/ПІСЛЯ для кожної зміни / before/after for each change
  [ ] Backwards Compatibility: явно вказано / explicitly stated
  [ ] Test Vectors: хоча б 2 кейси (TRUE і FALSE) / at least 2 cases
  [ ] discussions-to: посилання на GitHub Discussion / link to Discussion
  [ ] Видалені всі comment blocks / All comment blocks removed
-->
