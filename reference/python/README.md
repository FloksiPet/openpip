# pip-protocol — Python reference implementation

The reference implementation of the **PIP (Product Identity Protocol)** core:
PID derivation, canonical JSON, signing payload and feed hashing.

**Zero dependencies.** The core is standard library only. Signing needs
`cryptography`, which is an optional extra.

```bash
pip install pip-protocol            # core (stdlib only)
pip install pip-protocol[signing]   # + Ed25519 signing
```

```python
from pip_core import derive_pid, canonical_json, signing_payload, compute_feed_hash

PUBKEY_HEX = "3b6a27bcceb6a42d62a3a8d02a6f0d73653215771de243a63ac048a18b59da29"
derive_pid(PUBKEY_HEX, "product:001")
# → '5xcJLpHK3zUgNkT6'
```

A PID is derived deterministically from the producer's Ed25519 public key and a
per-product nonce, anchored to π:

```
PID = Base58( SHA256( "3.14159265358979323846264338327950288" + pubkey_hex + nonce ) )[0:16]
```

Anyone can verify a feed locally — no server, no registration, no network.

## Conformance

Run the vectors against your own implementation:

```bash
python test_pip.py --compliance CORE     # minimum viable
python test_pip.py --compliance FULL     # complete v2.2
```

Vectors live in [`test-vectors/pip-test-vectors.json`](https://github.com/pip-protocol/pip-protocol/blob/main/test-vectors/pip-test-vectors.json)
and are CC0 — copy them into your test suite freely.

## Documentation

- Specification: [`spec/v2.2/PIP_Specification_v2_2.md`](https://github.com/pip-protocol/pip-protocol/blob/main/spec/v2.2/PIP_Specification_v2_2.md)
- Repository: https://github.com/pip-protocol/pip-protocol

## Licence

Apache-2.0. See [`LICENSE`](https://github.com/pip-protocol/pip-protocol/blob/main/LICENSE)
for the full picture: the specification is CC BY 4.0, test vectors are CC0.
