## Тип змін / Type of changes

- [ ] 🐛 Bug fix (spec error, implementation fix, typo)
- [ ] 📖 Documentation (README, guides, comments)
- [ ] 🚌 Registry (new carrier, deny list update)
- [ ] 🧪 Test vector (new case in pip-test-vectors.json)
- [ ] ⚙️ Protocol change (requires accepted PRC — link below)
- [ ] 🔧 Tooling (scripts, CI, GitHub Actions)

---

## Опис / Description

<!-- Що змінено і чому. Одне-два речення. -->

---

## Пов'язані issues / Related issues

Closes #___
Related to #___
PRC: `prc/PRC-XXXX-...md` (якщо protocol change / if protocol change)

---

## Чеклист / Checklist

### Для всіх PR / For all PRs
- [ ] `python test_pip.py --compliance FULL` — всі проходять / all pass
- [ ] `node test_pip.mjs --compliance FULL` — всі проходять / all pass
- [ ] Зміни узгоджені з `spec/v2.2/PIP_Specification_v2_2.md`
- [ ] `CHANGELOG.md` оновлено в секції `Unreleased`

### Для змін специфікації / For spec changes
- [ ] Є прийнятий PRC / Accepted PRC exists
- [ ] Тест-вектори додані до `pip-test-vectors.json`
- [ ] Обидві мовні версії оновлені (UA авторитетна + EN переклад)
- [ ] ADR додано якщо це архітектурне рішення

### Для нових перевізників / For new carriers
- [ ] Всі обов'язкові поля: code, name.en, country, waybill_pattern, waybill_example, lpn_example
- [ ] Regex перевірено на 3+ реальних накладних — приклади в PR description
- [ ] `carriers.json` є валідним JSON (`python -m json.tool carriers.json`)

### Для нових тест-векторів / For new test vectors
- [ ] `must_pass: true` встановлено
- [ ] Python: `python test_pip.py {suite_id}` → ✓ PASS
- [ ] JavaScript: `node test_pip.mjs {suite_id}` → ✓ PASS
- [ ] Є як мінімум TRUE і FALSE кейс

---

## Нотатки для рев'юера / Notes for reviewer

<!-- Що перевірити особливо уважно. Видаліть якщо немає. -->
