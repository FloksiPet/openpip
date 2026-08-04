# PIP v2.2 — Go implementation guide

> ⚠️ **UNVERIFIED — community-maintained.** This Go port has **not** been executed against the
> canonical test vectors (no Go runtime in the maintainer's setup). The **Python, JavaScript and
> PHP** implementations are verified and pass `test-vectors/pip-test-vectors.json`; treat those as
> the source of truth. If you build on the Go code and hit a mismatch, please **open an issue** —
> the algorithms mirror the verified ports but the exact bytes have not been machine-checked here.

> **Self-contained.** There is no `reference/` for Go — this file is the full implementation.
> **Master:** [`spec/v2.2/PIP_Specification_v2_2.md`](../spec/v2.2/PIP_Specification_v2_2.md).
> **Rule #1:** never invent a PID/hash/signature — compute it with this code, then check it against
> [`test-vectors/pip-test-vectors.json`](../test-vectors/pip-test-vectors.json).

Standard library only (`crypto/ed25519`, `crypto/sha256`, `math/big`). Go 1.21+.

## Full package

```go
// PIP v2.2 — Go implementation
package pip

import (
	"crypto/ed25519"
	"crypto/rand"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"math/big"
	"sort"
	"strings"
	"time"
)

const (
	PIPConstant = "3.14159265358979323846264338327950288"
	ProtocolID  = "pip/1.0/db8dc559"
	GenesisHash = "sha256:" + strings.Repeat("0", 64)
	base58Chars = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
)

// SigningExcluded: transport + presentation fields kept OUT of the signature.
// Everything else (invariant, localized, commerce, pip: core) IS signed.
var SigningExcluded = map[string]bool{
	"pip:signature": true, "pip:signed_at": true, "pip:feed_hash": true, "pip:feed_url": true,
	"pip:transfer_from": true, "pip:roles": true, "offers": true,
}

// ── Encoding ──────────────────────────────────────────────────────
func base58Encode(data []byte) string {
	n := new(big.Int).SetBytes(data)
	b58 := []byte(base58Chars)
	r := []byte{}
	m, mod := big.NewInt(58), new(big.Int)
	for n.Sign() > 0 {
		n.DivMod(n, m, mod)
		r = append([]byte{b58[mod.Int64()]}, r...)
	}
	for _, b := range data {
		if b != 0 {
			break
		}
		r = append([]byte{b58[0]}, r...)
	}
	return string(r)
}

func b64uEncode(b []byte) string { return strings.TrimRight(base64.URLEncoding.EncodeToString(b), "=") }

func b64uDecode(s string) ([]byte, error) {
	s = strings.TrimPrefix(s, "base64url:")
	if pad := len(s) % 4; pad != 0 {
		s += strings.Repeat("=", 4-pad)
	}
	return base64.URLEncoding.DecodeString(s)
}

// ── Canonical JSON (RFC 8785: sorted keys, no whitespace, unicode preserved) ──
func canonicalJSON(v interface{}) (string, error) {
	switch val := v.(type) {
	case map[string]interface{}:
		keys := make([]string, 0, len(val))
		for k := range val {
			keys = append(keys, k)
		}
		sort.Strings(keys)
		parts := make([]string, 0, len(keys))
		for _, k := range keys {
			kj, _ := json.Marshal(k)
			vj, err := canonicalJSON(val[k])
			if err != nil {
				return "", err
			}
			parts = append(parts, string(kj)+":"+vj)
		}
		return "{" + strings.Join(parts, ",") + "}", nil
	default:
		b, err := json.Marshal(v)
		return string(b), err
	}
}

// ── PID — 16 Base58 chars ─────────────────────────────────────────
func DerivePID(pubkeyHex, nonce string) (string, error) {
	hash := sha256.Sum256([]byte(PIPConstant + pubkeyHex + nonce))
	b58 := base58Encode(hash[:])
	if len(b58) < 16 {
		return "", fmt.Errorf("base58 too short")
	}
	return b58[:16], nil // 16 — NOT 10
}

// ── Keys ──────────────────────────────────────────────────────────
type KeyPair struct {
	Seed       string // base64url, 32B
	PubKey     string // base64url, 32B
	PubKeyHex  string
	privateKey ed25519.PrivateKey
}

func GenerateKeyPair() (KeyPair, error) {
	pub, priv, err := ed25519.GenerateKey(rand.Reader)
	if err != nil {
		return KeyPair{}, err
	}
	return KeyPair{Seed: b64uEncode(priv.Seed()), PubKey: b64uEncode(pub),
		PubKeyHex: hex.EncodeToString(pub), privateKey: priv}, nil
}

func KeyPairFromSeed(seedB64u string) (KeyPair, error) {
	seed, err := b64uDecode(seedB64u)
	if err != nil || len(seed) != 32 {
		return KeyPair{}, fmt.Errorf("invalid seed")
	}
	priv := ed25519.NewKeyFromSeed(seed)
	pub := priv.Public().(ed25519.PublicKey)
	return KeyPair{Seed: seedB64u, PubKey: b64uEncode(pub),
		PubKeyHex: hex.EncodeToString(pub), privateKey: priv}, nil
}

// ── Build a feed (signed payload = invariant + localized + commerce + pip: core) ──
type Product struct {
	Nonce     string
	Invariant map[string]interface{}
	Localized map[string]interface{}
	Commerce  map[string]interface{} // signed MSRP (§6.4)
	Offers    map[string]interface{} // dealer offer — UNSIGNED (§6.3/§10)
}

// isDomain is the §8.2 normative test: ':' → registry code/URL/IPv6; no '.' → handle.
func isDomain(boi string) bool {
	return !strings.Contains(boi, ":") && strings.Contains(boi, ".")
}

// brandOwnerID is a §9.1 MUST. When it IS a domain it is also the anchor for the DNS check
// (§18.3), so anchorDomain MUST NOT be sent as well (I-054) — pass it only when brandOwnerID
// is not a domain, e.g. "EDRPOU:12345678". Both fields are signed.
func BuildFeed(kp KeyPair, products []Product, roles []string, brandOwnerID, feedURL, anchorDomain string) (map[string]interface{}, error) {
	records := []interface{}{}

	// Each product is its OWN genesis (pip:seq=1, pip:prev_hash=GenesisHash). The hash chain
	// links a single PID's versions over time (spec §23.5, D.5) — NOT different products in a
	// bundle — so there is NO running prevHash across products. (Matches php.md / pilot build.py.)
	for _, prod := range products {
		pid, err := DerivePID(kp.PubKeyHex, prod.Nonce)
		if err != nil {
			return nil, err
		}
		sp := map[string]interface{}{
			"brand_owner_id": brandOwnerID, // §9.1 MUST — signed
			"invariant": prod.Invariant, "pip:pid": pid, "pip:prev_hash": GenesisHash,
			"pip:product_nonce": prod.Nonce, "pip:protocol_id": ProtocolID,
			"pip:pubkey": "base64url:" + kp.PubKey, "pip:seq": 1,
			"pip:status": "active", "pip:vid": 1,
		}
		if anchorDomain != "" && !isDomain(brandOwnerID) {
			sp["pip:anchor_domain"] = anchorDomain // I-054
		}
		if prod.Localized != nil {
			sp["localized"] = prod.Localized
		}
		if prod.Commerce != nil {
			sp["commerce"] = prod.Commerce
		}
		canonical, err := canonicalJSON(sp)
		if err != nil {
			return nil, err
		}
		sig := ed25519.Sign(kp.privateKey, []byte(canonical))

		rec := map[string]interface{}{}
		for k, v := range sp {
			rec[k] = v
		}
		rec["pip:roles"] = roles
		rec["pip:signature"] = "base64url:" + b64uEncode(sig)
		rec["pip:signed_at"] = time.Now().UTC().Format(time.RFC3339)
		if feedURL != "" {
			rec["pip:feed_url"] = feedURL
		}
		if prod.Offers != nil {
			rec["offers"] = prod.Offers
		}
		records = append(records, rec)
	}

	index := map[string]interface{}{
		"pip:feed_version": "2.2", "pip:feed_type": "bundle",
		"pip:owner_pubkey": "base64url:" + kp.PubKey, "pip:protocol_id": ProtocolID,
		"pip:roles": roles, "pip:generated_at": time.Now().UTC().Format(time.RFC3339),
		"pip:feeds": records, // §33 Variant C: "pip:feeds", NOT "products"
	}
	// header is advisory only (I-058) — every fact is inside each signed feed
	return index, nil
}

// ── Verify ────────────────────────────────────────────────────────
func VerifyFeed(index map[string]interface{}) []string {
	errs := []string{}
	if index["pip:protocol_id"] != ProtocolID {
		errs = append(errs, "wrong protocol_id")
	}
	feeds, _ := index["pip:feeds"].([]interface{})
	for i, raw := range feeds {
		p := raw.(map[string]interface{})
		// A seq==1 record is its own genesis: pip:prev_hash MUST be GenesisHash, regardless of
		// its position in the bundle. The chain is keyed per-PID (spec §23.5), not by bundle order.
		if seq, _ := p["pip:seq"].(float64); int(seq) == 1 && p["pip:prev_hash"] != GenesisHash {
			errs = append(errs, fmt.Sprintf("[%d] genesis record must have pip:prev_hash == GenesisHash", i))
		}
		sp := map[string]interface{}{}
		for k, v := range p {
			if !SigningExcluded[k] {
				sp[k] = v
			}
		}
		canonical, _ := canonicalJSON(sp)
		pub, _ := b64uDecode(p["pip:pubkey"].(string))
		sig, _ := b64uDecode(p["pip:signature"].(string))
		if !ed25519.Verify(pub, []byte(canonical), sig) {
			errs = append(errs, fmt.Sprintf("[%d] invalid signature", i))
		}
		if pid, _ := DerivePID(hex.EncodeToString(pub), p["pip:product_nonce"].(string)); pid != p["pip:pid"] {
			errs = append(errs, fmt.Sprintf("[%d] PID mismatch", i))
		}
	}
	return errs
}
```

## Self-check (must reproduce the canonical vectors)

```go
pid, _ := DerivePID("3b6a27bcceb6a42d62a3a8d02a6f0d73653215771de243a63ac048a18b59da29", "product:001")
// pid == "5xcJLpHK3zUgNkT6"  (D.2.1, 16 chars)
```
> ⚠ `pubkeyHex` is lowercase 64-char hex; convert base64url keys via `b64uDecode` → `hex.EncodeToString`
> before `DerivePID`. `feed_hash` = `"sha256:" + sha256(canonicalJSON(signedPayload))` over the **same**
> bytes that were signed.
