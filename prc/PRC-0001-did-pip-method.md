---
prc: "0001"
title: "did:pip — PIP DID Method for W3C DID Core"
status: Draft
type: Standard
author: "@pip-protocol"
created: 2026-06-12
updated: 2026-06-12
spec-version: "2.2"
discussions-to: "https://github.com/pip-protocol/pip-protocol/discussions/1"
replaces: null
superseded-by: null
---

# PRC-0001: did:pip — PIP DID Method for W3C DID Core

**Status:** Draft  
**Type:** Standard  
**Target:** PIP Specification v2.3 (additive, backwards compatible)

---

## Abstract

Пропонується визначити `did:pip` як офіційний DID-метод відповідно до специфікації [W3C DID Core 1.0](https://www.w3.org/TR/did-core/).

Форма: `did:pip:{domain}:{pid}`

Приклад: `did:pip:floksipet.com:2QMbLiwWmfnoLDHB`

Це дозволяє PIP PIDs брати участь в екосистемі W3C Verifiable Credentials і Self-Sovereign Identity без змін в основному алгоритмі PIP. Жоден існуючий PID не зміниться — `did:pip:` є лише альтернативним синтаксисом для вже існуючих PIDs.

---

## Motivation

### Проблема

PIP PIDs ідентифікують товари криптографічно, але не мають формального представлення у W3C DID Core. Це обмежує використання PIDs у контекстах де очікується DID:

- W3C Verifiable Credentials для сертифікатів автентичності
- EU Digital Product Passport (DPP) регуляція
- ISO 18013-5 (mDL standard, розширюється на товари)
- SSI (Self-Sovereign Identity) екосистема

### Чому зараз

EU Digital Product Passport став обов'язковим для певних категорій товарів з 2026 року. DID-сумісність відкриває PIP для цього ринку без зміни алгоритму.

### Чому це PRC а не MAJOR зміна

`did:pip:` — це тільки синтаксичне розширення. Основний алгоритм (derive_pid, verify, Ed25519) не змінюється. Існуючі реалізації не ламаються.

---

## Specification

### Зміна 1: Новий Розділ 35 — DID Method

**Розділ:** 35 (новий)  
**Тип:** Новий розділ

**ДО:** Розділу 35 не існує

**ПІСЛЯ:**

```markdown
## Розділ 35: did:pip — DID Method (Optional Layer)

### 35.1 DID Syntax

did:pip DID має форму:

    did:pip:{domain}:{pid}

де:
  {domain} — domain name brand_owner (ідентичний domain з DNS TXT верифікації)
  {pid}    — 16-char Base58 PID (ідентичний pip:pid в підписаному фіді)

Приклади:
  did:pip:floksipet.com:2QMbLiwWmfnoLDHB
  did:pip:dronex.ua:5xcJLpHK3zUgNkT6

### 35.2 DID Document

GET https://openpip.org/did/pip/{domain}/{pid}
або
GET https://{domain}/.well-known/did/pip/{pid}.json

Повертає DID Document у форматі W3C DID Core:

{
  "@context": [
    "https://www.w3.org/ns/did/v1",
    "https://openpip.org/contexts/pip/v2"
  ],
  "id": "did:pip:floksipet.com:2QMbLiwWmfnoLDHB",
  "verificationMethod": [
    {
      "id": "did:pip:floksipet.com:2QMbLiwWmfnoLDHB#key-1",
      "type": "Ed25519VerificationKey2020",
      "controller": "did:pip:floksipet.com:2QMbLiwWmfnoLDHB",
      "publicKeyMultibase": "z{multibase-encoded-pubkey}"
    }
  ],
  "authentication": [
    "did:pip:floksipet.com:2QMbLiwWmfnoLDHB#key-1"
  ],
  "service": [
    {
      "id": "did:pip:floksipet.com:2QMbLiwWmfnoLDHB#pip-feed",
      "type": "PIPFeed",
      "serviceEndpoint": "https://floksipet.com/.well-known/pip/2QMbLiwWmfnoLDHB.json"
    },
    {
      "id": "did:pip:floksipet.com:2QMbLiwWmfnoLDHB#pip-api",
      "type": "PIPIndex",
      "serviceEndpoint": "https://openpip.org/api/v1/p/2QMbLiwWmfnoLDHB"
    }
  ]
}

### 35.3 DID Resolution

did:pip resolver виконує:
  1. Отримати pip:pubkey і pip:feed_url для {pid} з PIP індексу
  2. Перевірити що домен DID відповідає домену pip:feed_url
  3. Верифікувати підписаний фід (Ed25519)
  4. Сформувати DID Document

### 35.4 DID Operations

  Create:  Відповідає реєстрації нового PID (POST /register)
  Read:    GET /did/pip/{domain}/{pid} або /.well-known/did/pip/{pid}.json
  Update:  Відповідає оновленню підписаного фіду (POST /register/ping)
  Deactivate: pip:status → archived (I-048: незворотня операція)

### 35.5 Сумісність

  - pip:pid і did:pip:{domain}:{pid} посилаються на один і той самий продукт
  - Всі існуючі PIP endpoints залишаються незмінними
  - DID endpoint є додатковим, не замінює pip endpoint
  - KeyRotation (Section 30) відповідає DID key rotation
  - Voluntary Transfer (Section 31) відповідає DID controller change

### 35.6 Відповідність W3C DID Core

| DID Core вимога | PIP реалізація |
|----------------|----------------|
| Globally unique | pid = derive_pid() математично унікальний |
| Cryptographically verifiable | Ed25519 + verify() |
| Decentralized | π-constant root, no central authority |
| Resolvable | GET /did/pip/{domain}/{pid} |
| Persistent | pip:prev_hash chain |
| Deactivatable | pip:status = archived |
```

---

### Зміна 2: Новий API endpoint GET /did/pip/{domain}/{pid}

**Розділ:** 22 (Публічний API)  
**Тип:** Новий endpoint в таблиці API

**ДО:**
```
| GET  | /p/{pid}/transfer/pending | Pending transfer offers |
```

**ПІСЛЯ:**
```
| GET  | /p/{pid}/transfer/pending | Pending transfer offers |
| GET  | /did/pip/{domain}/{pid}   | DID Document (W3C DID Core) |
```

---

### Зміна 3: Нова URL до опублікованого DID Document

**Розділ:** 33 (Feed File Structure)  
**Тип:** Нова опція структури

**ДО:** (немає згадки про DID)

**ПІСЛЯ:**

```markdown
### 33.5 DID Document (опційно)

Якщо brand_owner хоче підтримувати did:pip, вони розміщують DID Document:

    https://{domain}/.well-known/did/pip/{pid}.json

або стандартну DID configuration:

    https://{domain}/.well-known/did-configuration.json

Формат відповідає Section 35.2. Поле Content-Type: application/did+ld+json
```

---

### Зміна 4: Оновлення Дорожньої карти

**Розділ:** 28 (Дорожня карта)  
**Тип:** Додавання в Phase 2

**ДО:**
```
Phase 2 (Trusted Index):
□ W3C Community Group submission
□ Enterprise pilot
```

**ПІСЛЯ:**
```
Phase 2 (Trusted Index):
□ W3C Community Group submission (PRC-0001 підґрунтя)
□ did:pip DID Method W3C registration (Розділ 35)
□ Enterprise pilot з EU DPP compliance
```

---

## Backwards Compatibility

- ✅ Повністю зворотньо сумісна
- ✅ Жодна існуюча реалізація не потребує оновлення для продовження роботи
- ✅ PID алгоритм незмінний
- ✅ Всі існуючі endpoints незмінні
- ℹ️ Новий endpoint `/did/pip/{domain}/{pid}` — додатковий
- ℹ️ Нова опція файлу `/.well-known/did/pip/{pid}.json` — опційна

---

## Test Vectors

```json
{
  "id": "PRC-0001",
  "name": "did:pip DID syntax and document",
  "cases": [
    {
      "id": "PRC-0001.1",
      "description": "Valid did:pip URI format",
      "input": {
        "domain": "floksipet.com",
        "pid": "2QMbLiwWmfnoLDHB"
      },
      "expected_did": "did:pip:floksipet.com:2QMbLiwWmfnoLDHB",
      "must_pass": true
    },
    {
      "id": "PRC-0001.2",
      "description": "DID deactivation = pip:status archived",
      "input_status": "archived",
      "expected_did_status": "deactivated",
      "must_pass": true
    },
    {
      "id": "PRC-0001.3",
      "description": "DID domain mismatch — reject",
      "input_did": "did:pip:evil.com:2QMbLiwWmfnoLDHB",
      "actual_feed_domain": "floksipet.com",
      "expected": "REJECT",
      "must_pass": true
    }
  ]
}
```

---

## Reference Implementation

```python
def pid_to_did(domain: str, pid: str) -> str:
    """Convert PID + domain to did:pip URI."""
    return f"did:pip:{domain}:{pid}"

def parse_did(did: str) -> tuple[str, str]:
    """Parse did:pip:{domain}:{pid} into (domain, pid)."""
    parts = did.split(":")
    if len(parts) != 4 or parts[0] != "did" or parts[1] != "pip":
        raise ValueError(f"Invalid did:pip URI: {did!r}")
    domain, pid = parts[2], parts[3]
    if not re.match(r"^[123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz]{16}$", pid):
        raise ValueError(f"Invalid PID in DID: {pid!r}")
    return domain, pid

def make_did_document(domain: str, pid: str, pubkey: str, feed_url: str) -> dict:
    """Generate W3C DID Document for a PIP PID."""
    did = pid_to_did(domain, pid)
    import base64, binascii
    # Convert pubkey to multibase (z = base58btc prefix)
    from pip_core import pubkey_to_hex
    raw = bytes.fromhex(pubkey_to_hex(pubkey))
    multibase = "z" + __import__("base64").b32encode(raw).decode().rstrip("=")

    return {
        "@context": [
            "https://www.w3.org/ns/did/v1",
            "https://openpip.org/contexts/pip/v2"
        ],
        "id": did,
        "verificationMethod": [{
            "id": f"{did}#key-1",
            "type": "Ed25519VerificationKey2020",
            "controller": did,
            "publicKeyMultibase": multibase
        }],
        "authentication": [f"{did}#key-1"],
        "service": [
            {
                "id": f"{did}#pip-feed",
                "type": "PIPFeed",
                "serviceEndpoint": feed_url
            }
        ]
    }
```

---

## Security Considerations

- **Domain mismatch attack:** Resolver MUST verify that the domain in `did:pip:{domain}:{pid}` matches the domain of `pip:feed_url` in the signed feed. PRC-0001 test case 3 covers this.
- **Key rotation:** DID key rotation відповідає KeyRotation process (Section 30). Старий ключ має grace period 30 днів (I-043).
- **Deactivation:** `archived` стан незворотній (I-048). Deactivated DID не може бути reactivated.

---

## Open Questions

1. **Multibase encoding** — Яке кодування використовувати для `publicKeyMultibase` в DID Document? Base58btc (`z` prefix) стандартний для Ed25519VerificationKey2020, але потребує окремої бібліотеки для кодування. Альтернатива: `publicKeyBase64url` як нестандартне розширення що узгоджується з поточним PIP форматом.

2. **DID Resolution endpoint** — Чи повинен `/did/pip/{domain}/{pid}` бути на openpip.org, або тільки на домені brand_owner (`.well-known/did/pip/{pid}.json`)? Рекомендація: обидва для максимальної сумісності.

3. **W3C submission timeline** — PRC-0001 потрібно подати до W3C DID Working Group як `did:pip` method specification. Коли це пріоритет?

---

## Copyright

Цей PRC розміщено у публічному домені відповідно до умов Open Protocol License.
