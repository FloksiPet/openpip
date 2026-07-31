---
prc: "0002"
title: "Batch PID Registration — POST /register/batch"
status: Draft
type: Standard
author: "@pip-protocol"
created: 2026-06-12
updated: 2026-06-12
spec-version: "2.2"
discussions-to: "https://github.com/pip-protocol/pip-protocol/discussions/2"
replaces: null
superseded-by: null
---

# PRC-0002: Batch PID Registration — POST /register/batch

**Status:** Draft  
**Type:** Standard  
**Target:** PIP Specification v2.3 (additive, backwards compatible)

---

## Abstract

Пропонується новий API endpoint `POST /register/batch` що дозволяє brand_owner реєструвати до 500 PIDs в одному HTTP запиті замість N послідовних викликів `POST /register`.

Це критично для виробників рівня 3 з великими каталогами (10 000+ товарів), де послідовна реєстрація займає годинні черги через rate limits.

---

## Motivation

### Проблема

Поточний `POST /register` реєструє один PID за запит. Rate limits:
- Access Level 1: 100 PIDs/день → реєстрація 10 000 товарів = 100 днів
- Access Level 2: 10 000 PIDs/день → 10 000 товарів = 1 день (50 req/хв)
- Access Level 3: необмежено → але 1000 req/хв × 60 сек → 60 000 PIDs/год вимагає 1000 req/хв

При каталозі 500 000 товарів навіть Level 3 вимагає 8+ годин послідовних запитів.

### Чому зараз

Перші enterprise-партнери (маркетплейси, ERP-системи) просять batch API як умову інтеграції. Без нього PIP нежиттєздатний для великих виробників.

### Чому це MINOR а не MAJOR

Endpoint додатковий. Жодна існуюча реалізація не ламається. Той самий алгоритм верифікації, ті самі rate limits (але рахуються per-PID, не per-request).

---

## Specification

### Зміна 1: Новий endpoint POST /register/batch

**Розділ:** 22 (Публічний API)  
**Тип:** Новий endpoint

**ДО:**
```
| POST | /register           | Реєструє новий PID (genesis feed)   |
| POST | /register/ping      | Повідомляє індекс про оновлення фіду |
| POST | /register/challenge | DNS challenge для Access Level 2     |
```

**ПІСЛЯ:**
```
| POST | /register           | Реєструє новий PID (genesis feed)    |
| POST | /register/batch     | Реєструє до 500 PIDs одним запитом   |
| POST | /register/ping      | Повідомляє індекс про оновлення фіду |
| POST | /register/ping/batch| Ping до 500 PIDs одним запитом       |
| POST | /register/challenge | DNS challenge для Access Level 2     |
```

### Зміна 2: Специфікація POST /register/batch

**Розділ:** 22.batch (новий підрозділ)

**ДО:** не існує

**ПІСЛЯ:**

```markdown
### POST /register/batch

Реєструє кілька genesis feeds одним запитом.

**Авторизація:** Bearer {api_key}, REQUIRED

**Request body:**
{
  "feeds": [SignedFeed, ...],   // 1–500 елементів
  "on_error": "continue" | "stop"  // default: "continue"
}

**Обмеження:**
- Максимум 500 feeds per request
- Загальний розмір payload: ≤ 10 MB
- Rate limits рахуються per-PID (не per-request):
    Level 1: 100 PIDs/день (batch НЕ доступний)
    Level 2: 10 000 PIDs/день
    Level 3: необмежено, але ≤ 500 PIDs/запит
- Batch доступний тільки для access_level >= 2

**Валідація:** сервер перевіряє кожен feed незалежно:
- Signature валідна
- pid == derive_pid(pubkey, nonce)
- pip:prev_hash == GENESIS_PREV_HASH
- PID ще не зареєстрований

**Response 207 Multi-Status:**
{
  "total":     500,
  "succeeded": 498,
  "failed":    2,
  "results": [
    { "pid": "2QMbLiwWmfnoLDHB", "status": 201, "ok": true },
    { "pid": "5xcJLpHK3zUgNkT6", "status": 201, "ok": true },
    { "pid": "BAD1234567", "status": 400, "ok": false,
      "error": "pid_mismatch", "message": "PID does not match derive_pid(pubkey, nonce)" },
    ...
  ]
}

**on_error behaviour:**
  "continue" (default): обробляє всі feeds, повертає 207 з частковим успіхом
  "stop":               зупиняється на першій помилці, повертає 400

**Response codes:**
  207 — часткова або повна успіх (дивись results[].ok)
  400 — неприпустимий формат запиту або on_error=stop і перша помилка
  401 — невалідний API key
  403 — access_level < 2 (batch не дозволений)
  413 — payload > 10 MB
  429 — rate limit exceeded
```

### Зміна 3: Специфікація POST /register/ping/batch

**Розділ:** 22.batch (новий підрозділ, продовження)

**ДО:** не існує

**ПІСЛЯ:**

```markdown
### POST /register/ping/batch

Ping до кількох feed URLs одним запитом.

**Request body:**
{
  "pings": [
    { "pid": "2QMbLiwWmfnoLDHB", "feed_url": "https://..." },
    ...
  ]   // 1–500 елементів
}

**Rate limits:** 1000 pings/годину per api_key.
Deduplication: та сама feed_url в межах 1 год = одна операція.

**Response 202:**
{
  "accepted": 498,
  "deduplicated": 2,
  "crawl_eta_secs": 30
}
```

### Зміна 4: Новий інваріант I-052

**Розділ:** 27 (Інваріанти системи)

**ДО:** I-051 — остання

**ПІСЛЯ:**

```markdown
I-052: batch endpoint доступний тільки для access_level >= 2
       Запит від access_level 1 MUST повертати 403 з кодом "batch_requires_level_2"
```

### Зміна 5: Оновлення Дорожньої карти

**Розділ:** 28  
**Тип:** Додавання у Phase 1

**ДО:**
```
□ Voluntary Ownership Transfer (Розділ 31)
□ PID Lifecycle States (Розділ 32)
```

**ПІСЛЯ:**
```
□ Voluntary Ownership Transfer (Розділ 31)
□ PID Lifecycle States (Розділ 32)
□ Batch Registration API (PRC-0002)
```

---

## Backwards Compatibility

- ✅ Повністю зворотньо сумісна
- ✅ `POST /register` (single) залишається незмінним
- ✅ Реалізації що не підтримують batch продовжать працювати
- ℹ️ Нові endpoints — опційні для клієнтів, обов'язкові для повного PIP-index

---

## Test Vectors

```json
{
  "id": "PRC-0002",
  "name": "Batch registration",
  "cases": [
    {
      "id": "PRC-0002.1",
      "description": "Batch з 3 валідних feeds — 207 з 3 succeeded",
      "input_count": 3,
      "all_valid": true,
      "expected_status": 207,
      "expected_succeeded": 3,
      "expected_failed": 0,
      "must_pass": true
    },
    {
      "id": "PRC-0002.2",
      "description": "Batch з 1 невалідним PID — on_error=continue → 207 з 2 succeeded, 1 failed",
      "input_count": 3,
      "invalid_count": 1,
      "on_error": "continue",
      "expected_status": 207,
      "expected_succeeded": 2,
      "expected_failed": 1,
      "must_pass": true
    },
    {
      "id": "PRC-0002.3",
      "description": "Batch з 1 невалідним першим — on_error=stop → 400",
      "input_count": 3,
      "first_invalid": true,
      "on_error": "stop",
      "expected_status": 400,
      "must_pass": true
    },
    {
      "id": "PRC-0002.4",
      "description": "access_level=1 намагається batch → 403",
      "access_level": 1,
      "expected_status": 403,
      "expected_error_code": "batch_requires_level_2",
      "must_pass": true
    },
    {
      "id": "PRC-0002.5",
      "description": "501 feeds у запиті → 400 (over limit)",
      "input_count": 501,
      "expected_status": 400,
      "must_pass": true
    },
    {
      "id": "PRC-0002.6",
      "description": "Порожній масив feeds → 400",
      "input_count": 0,
      "expected_status": 400,
      "must_pass": true
    }
  ]
}
```

---

## Reference Implementation

```python
def validate_batch_request(body: dict) -> list[str]:
    """Validate batch registration request body."""
    errors = []
    feeds = body.get("feeds")
    if not isinstance(feeds, list):
        errors.append("'feeds' must be an array")
        return errors
    if len(feeds) == 0:
        errors.append("'feeds' array must not be empty")
    if len(feeds) > 500:
        errors.append(f"'feeds' array exceeds 500 limit: {len(feeds)}")
    on_error = body.get("on_error", "continue")
    if on_error not in ("continue", "stop"):
        errors.append(f"'on_error' must be 'continue' or 'stop', got {on_error!r}")
    return errors


def process_batch(feeds: list, on_error: str = "continue") -> dict:
    """
    Process a batch of genesis feeds.
    Returns the 207 response body.
    """
    from pip_core import verify, GENESIS_PREV_HASH
    results = []
    succeeded = failed = 0

    for feed in feeds:
        pid = feed.get("pip:pid", "?")
        try:
            # Validate each feed
            if not verify(pid, feed.get("pip:pubkey",""), feed.get("pip:product_nonce","")):
                raise ValueError("pid_mismatch")
            if feed.get("pip:prev_hash") != GENESIS_PREV_HASH:
                raise ValueError("not_genesis")
            # ... signature check, duplicate check, etc.

            results.append({"pid": pid, "status": 201, "ok": True})
            succeeded += 1

        except ValueError as e:
            results.append({
                "pid": pid, "status": 400, "ok": False,
                "error": str(e),
                "message": f"Validation failed: {e}"
            })
            failed += 1
            if on_error == "stop":
                break

    return {
        "total": len(feeds),
        "succeeded": succeeded,
        "failed": failed,
        "results": results,
    }
```

---

## Security Considerations

- **Rate limit bypass:** Batch не скасовує rate limits — вони рахуються per-PID. 500 PIDs у batch = 500 від ліміту, незалежно від того один це запит чи 500.
- **Payload bomb:** Ліміт 10 MB і 500 feeds захищає від oversized requests.
- **Partial success:** Клієнти MUST перевіряти `results[].ok` для кожного PID — HTTP 207 не означає що всі feeds прийняті.

---

## Open Questions

1. **Ліміт 500 vs 1000:** Чи достатньо 500? Або підняти до 1000? Більший batch = більше навантаження на верифікацію. 500 × ~500 байт = 250 KB payload, що розумно.

2. **Async processing:** Чи варто повертати `job_id` і обробляти async замість синхронного 207? Для >1000 PIDs async може бути кращим. Але async додає складність (polling endpoint). Рекомендація: почати з sync 500 limit, async — PRC-0003.

3. **Ping batch limit:** 1000 pings/год — достатньо? Для виробника з 50 000 товарів що оновлюються щодня — треба 50 batch запитів, що реалістично.

---

## Copyright

Цей PRC розміщено у публічному домені відповідно до умов Open Protocol License.
