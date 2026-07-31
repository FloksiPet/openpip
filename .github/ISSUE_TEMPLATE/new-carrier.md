---
name: "🚚 New carrier"
about: "Додати нового перевізника до registry/carriers.json / Add a new carrier to the registry"
title: "carrier: ADD "
labels: ["registry", "carrier"]
assignees: []
---

<!--
Перевір що перевізника ще немає: https://github.com/pip-protocol/pip-protocol/blob/main/registry/carriers.json
Check the carrier isn't already listed before opening.
-->

## Дані перевізника / Carrier data

**Код (2-6 uppercase ASCII) / Code:**  
`___`

**Повна назва / Full name:**
- uk: 
- en: 

**Країна / Country:** `__` (ISO 3166-1 alpha-2, або GLOBAL)

**Формат накладної / Waybill format:**
- Regex pattern: `^...$`
- Довжина / Length: ___ символів
- Приклад / Example: `___`

**Приклад LPN / LPN example:**  
`CODE-WAYBILLNUMBER`

**Трекінг / Tracking URL:**  
`https://carrier.example/{waybill}` (або немає / or none)

**Сайт / Website:**  
`https://`

**API доступне / API available:** Yes / No

---

## Підтвердження / Verification

- [ ] Я перевірив що цього перевізника ще немає в реєстрі / Not already in registry
- [ ] Regex pattern перевірено на реальних номерах накладних / Regex tested on real waybill numbers
- [ ] Я надаю як мінімум 3 приклади реальних накладних для тестування / At least 3 real waybill examples provided

**3 приклади реальних номерів накладних / 3 real waybill examples:**
1. 
2. 
3. 

---

## Примітки / Notes

<!-- Будь-яка додаткова інформація про перевізника -->
