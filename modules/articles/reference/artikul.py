#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
АРТИКУЛ — канонічна референсна реалізація v3 (spec v3.0). Джерело істини для портів.

Що доводить цей файл:
  1) ДВОНАПРАВЛЕНІСТЬ: fields -> артикул і артикул -> fields (тіло).
  2) ТІЛО стоїть на зовнішніх заморожених базах:
       колір  = сирий sRGB uint24 (IEC 61966-2-1), вхід — palette назва→hex;
       волокно = терміни ISO 2076/6938 + Регл. ЄС 1007/2011 (канон = 'cotton', укр — аліас);
       полотно = внутрішня торгова назва (операційна ідентичність) +
                 ПОХІДНИЙ клас ISO 8388/3572 (derived, не кодується);
       тип     = внутрішній читабельний + ПОХІДНИЙ GS1 GPC brick (derived).
  3) ХВІСТ детермінований і односторонній (принт, посадка, назва набору).
  4) НАБІР v2 = <артикул головного> «.» <суфікс-ідентифікатор набору>.
       Довжина НЕ залежить від кількості членів. Склад {член, к-сть} — у реєстрі
       (sets_catalog), відбиток складу — в суфіксі. Роздільник «.»:
       не в алфавіті Base32, unreserved у URL (RFC 3986), безпечний у SQL/файлах,
       входить у QR alphanumeric. («-» зарезервований Crockford як ігнорований.)
  5) append-only реєстри: індекс стабільний; аліаси не змінюють індексів.

Запуск:  python3 artikul.py   (самоперевірка + тест-вектори для портів GAS/PHP)
"""

import hashlib, json, os, re, unicodedata

# ─────────────────────────────────────────────────────────────────────────
# Бітпакування + Crockford Base32
# ─────────────────────────────────────────────────────────────────────────
class BitWriter:
    def __init__(self): self.bits = []
    def put(self, value, nbits):
        if value < 0 or value >= (1 << nbits):
            raise ValueError(f"{value} не влазить у {nbits} біт")
        for i in range(nbits - 1, -1, -1): self.bits.append((value >> i) & 1)
    def to_bytes(self):
        b = self.bits + [0] * ((-len(self.bits)) % 8)
        return bytes(int("".join(map(str, b[i:i+8])), 2) for i in range(0, len(b), 8))

class BitReader:
    def __init__(self, data):
        self.bits = [(byte >> i) & 1 for byte in data for i in range(7, -1, -1)]
        self.pos = 0
    def get(self, nbits):
        if self.pos + nbits > len(self.bits): raise ValueError("за межами потоку")
        v = 0
        for _ in range(nbits): v = (v << 1) | self.bits[self.pos]; self.pos += 1
        return v

_CROCK = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
_REV = {c: i for i, c in enumerate(_CROCK)}
_REV.update({"I": 1, "L": 1, "O": 0, "U": _REV["V"]})

SET_SEP = "."   # структурний роздільник НАБОРУ (не Base32-символ; «-» ігнорується як косметика)

def b32_encode(data):
    bits = [(b >> i) & 1 for b in data for i in range(7, -1, -1)]
    out = ""
    for i in range(0, len(bits), 5):
        chunk = bits[i:i+5] + [0] * (5 - len(bits[i:i+5]))
        out += _CROCK[int("".join(map(str, chunk)), 2)]
    return out

def b32_decode(text, nbytes):
    text = text.strip().upper().replace("-", "")
    bits = []
    for ch in text:
        if ch not in _REV: raise ValueError(f"недопустимий символ '{ch}'")
        v = _REV[ch]
        bits += [(v >> i) & 1 for i in range(4, -1, -1)]
    out = bytearray()
    for i in range(0, nbytes * 8, 8):
        out.append(int("".join(str(bits[i+j] if i+j < len(bits) else 0) for j in range(8)), 2))
    return bytes(out)

# ─────────────────────────────────────────────────────────────────────────
# Реєстри (append-only) з аліасами; палітра назва→hex
# ─────────────────────────────────────────────────────────────────────────
def canon(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(s)).strip().lower())

class Library:
    def __init__(self, spec):
        self.id = spec["id"]; self.version = spec["version"]
        self.capacity = spec["capacity"]; self.entries = spec["entries"]
        self.aliases = {canon(k): canon(v) for k, v in spec.get("aliases", {}).items()}
        self._rev = {canon(v): i for i, v in enumerate(self.entries)}
        self.width = max(1, (self.capacity - 1).bit_length())
    def resolve(self, value):
        c = canon(value)
        return self.aliases.get(c, c)
    def index(self, value):
        c = self.resolve(value)
        if c not in self._rev:
            raise KeyError(f"'{value}' відсутнє у реєстрі {self.id} (append-only: додай у кінець)")
        return self._rev[c]
    def value(self, index):
        return self.entries[index] if index < len(self.entries) else f"<{self.id}#{index}>"

class Palette:
    """Назва кольору → sRGB hex. НЕ позиційна: кодується hex, не індекс."""
    def __init__(self, spec):
        self.id = spec["id"]; self.version = spec["version"]
        self.by_name = {canon(e["name"]): e["hex"].upper() for e in spec["entries"]}
        self.by_hex = {}
        for e in spec["entries"]:
            self.by_hex.setdefault(e["hex"].upper(), e.get("display", e["name"]))
        self.aliases = {canon(k): canon(v) for k, v in spec.get("aliases", {}).items()}
    def to_rgb(self, value):
        """Приймає назву з палітри/аліас або літеральний hex '#RRGGBB'/'RRGGBB'. → int24 або KeyError."""
        c = canon(value)
        c = self.aliases.get(c, c)
        m = re.fullmatch(r"#?([0-9a-f]{6})", c)
        if m: return int(m.group(1), 16)
        if c in self.by_name: return int(self.by_name[c], 16)
        raise KeyError(f"'{value}' не є базовим кольором палітри {self.id} і не hex (принт → хвіст 'різновид')")
    def name_of(self, rgb):
        hx = f"{rgb:06X}"
        return self.by_hex.get(hx)

def load_registries(path):
    with open(path, encoding="utf-8") as f: raw = json.load(f)
    libs, palette = {}, None
    for k, v in raw.items():
        if k.startswith("_"): continue
        if k == "palette": palette = Palette(v)
        else: libs[k] = Library(v)
    return libs, palette, raw

# ─────────────────────────────────────────────────────────────────────────
# Кодеки полів
# ─────────────────────────────────────────────────────────────────────────
class EnumField:
    def __init__(self, name, lib_key): self.name = name; self.lib_key = lib_key; self.kind = "enum"
    def width(self, sys): return sys.libs[self.lib_key].width
    def encode(self, w, value, sys):
        if value is None or str(value).strip() == "":
            raise ValueError(f"обов'язкове поле '{self.name}' порожнє (I-6)")
        w.put(sys.libs[self.lib_key].index(value), self.width(sys))
    def decode(self, r, sys): return sys.libs[self.lib_key].value(r.get(self.width(sys)))

class ColorField:
    """optional sRGB: 1 біт присутності + 24 біти hex. Відсутність = легальне «не вказано» (§5.1 optional)."""
    def __init__(self, name): self.name = name; self.kind = "color"
    def width(self, sys): return 25
    def encode(self, w, value, sys):
        if value is None or str(value).strip() == "":
            w.put(0, 1); return
        w.put(1, 1); w.put(sys.palette.to_rgb(value), 24)
    def decode(self, r, sys):
        if r.get(1) == 0: return None
        rgb = r.get(24)
        name = sys.palette.name_of(rgb)
        return f"#{rgb:06X}" + (f" ({name})" if name else "")

class OptionalEnumField:
    """Необов'язковий enum: 1 біт присутності + індекс у реєстр. Відсутність = легальне «не вказано» (§5.1)."""
    def __init__(self, name, lib_key): self.name = name; self.lib_key = lib_key; self.kind = "optenum"
    def width(self, sys): return 1 + sys.libs[self.lib_key].width
    def encode(self, w, value, sys):
        if value is None or str(value).strip() == "":
            w.put(0, 1); return
        w.put(1, 1); w.put(sys.libs[self.lib_key].index(value), sys.libs[self.lib_key].width)
    def decode(self, r, sys):
        if r.get(1) == 0: return None
        return sys.libs[self.lib_key].value(r.get(sys.libs[self.lib_key].width))

class DimField:
    def __init__(self, name, n, bits_each, unit):
        self.name = name; self.n = n; self.bits_each = bits_each; self.unit = unit; self.kind = "dim"
    def width(self, sys): return self.n * self.bits_each
    def encode(self, w, value, sys):
        if not value or len(value) != self.n or any(int(c) <= 0 for c in value):
            raise ValueError(f"поле '{self.name}' вимагає {self.n} додатних вимірів у {self.unit}")
        for c in value: w.put(int(c), self.bits_each)
    def decode(self, r, sys): return tuple(r.get(self.bits_each) for _ in range(self.n))

class FlagsField:
    """Бітова маска ФІКСОВАНОЇ ширини = capacity реєстру: дописування прапорця не ламає рецепт."""
    def __init__(self, name, lib_key): self.name = name; self.lib_key = lib_key; self.kind = "flags"
    def width(self, sys): return sys.libs[self.lib_key].capacity
    def encode(self, w, value, sys):
        lib = sys.libs[self.lib_key]
        chosen = set()
        if value:
            items = value if isinstance(value, (list, tuple)) else [x for x in str(value).split(",")]
            for x in items:
                if canon(x): chosen.add(lib.index(x))
        mask = 0
        for i in chosen: mask |= (1 << i)
        for i in range(self.width(sys) - 1, -1, -1): w.put((mask >> i) & 1, 1)
    def decode(self, r, sys):
        lib = sys.libs[self.lib_key]
        n = self.width(sys)
        bits = [r.get(1) for _ in range(n)][::-1]   # bits[i] = прапорець i
        return [lib.entries[i] for i in range(len(lib.entries)) if bits[i]]

def tail_fp(value, nbytes):
    return hashlib.sha256(canon(value).encode("utf-8")).digest()[:nbytes]

# ─────────────────────────────────────────────────────────────────────────
# Рецепт + конверт
# ─────────────────────────────────────────────────────────────────────────
ENVELOPE_VER = 1  # ver4 | kind1 | tail1 | recipe_id12 | recipe_ver6 = 24 біти

class Recipe:
    def __init__(self, type_name, recipe_id, version, fields, tail_fields=None, is_set=False):
        self.type_name = type_name; self.recipe_id = recipe_id; self.version = version
        self.fields = fields
        self.tail_fields = tail_fields or []   # [(name, nbytes)]
        self.is_set = is_set
    def fingerprint(self, sys):
        spec = {"type": self.type_name, "id": self.recipe_id, "version": self.version,
                "is_set": self.is_set,
                "fields": [[f.name, f.kind, f.width(sys)] for f in self.fields],
                "tail": [[n, nb] for n, nb in self.tail_fields]}
        return hashlib.sha256(json.dumps(spec, sort_keys=True, ensure_ascii=False,
                                         separators=(",", ":")).encode()).hexdigest()

def _header(w, is_set, has_tail, r):
    w.put(ENVELOPE_VER, 4); w.put(1 if is_set else 0, 1)
    w.put(1 if has_tail else 0, 1); w.put(r.recipe_id, 12); w.put(r.version, 6)

def _read_header(r):
    return r.get(4), r.get(1), r.get(1), r.get(12), r.get(6)

# ─────────────────────────────────────────────────────────────────────────
# Система
# ─────────────────────────────────────────────────────────────────────────
class System:
    def __init__(self, registries_path, sets_catalog_path=None):
        self.libs, self.palette, self.raw = load_registries(registries_path)
        self.recipes = {}
        self.sets_catalog_path = sets_catalog_path
        self.sets = {}
        if sets_catalog_path and os.path.exists(sets_catalog_path):
            with open(sets_catalog_path, encoding="utf-8") as f:
                data = json.load(f)
                self.sets = {k: v for k, v in data.items() if not k.startswith("_")}
    def add_recipe(self, r): self.recipes[(r.recipe_id, r.version)] = r
    def _get(self, rid, rver):
        if (rid, rver) not in self.recipes:
            raise KeyError(f"рецепт {rid}v{rver} невідомий")
        return self.recipes[(rid, rver)]

    # ---- проста річ ----
    def encode(self, recipe, values, tail_values=None):
        tail_values = tail_values or {}
        present = [(n, nb) for n, nb in recipe.tail_fields if canon(tail_values.get(n) or "")]
        has_tail = bool(present)
        w = BitWriter(); _header(w, recipe.is_set, has_tail, recipe)
        for f in recipe.fields: f.encode(w, values.get(f.name), self)
        if has_tail:
            for n, nb in recipe.tail_fields: w.put(1 if canon(tail_values.get(n) or "") else 0, 1)
            for n, nb in recipe.tail_fields:
                if canon(tail_values.get(n) or ""):
                    for b in tail_fp(tail_values[n], nb): w.put(b, 8)
        data = w.to_bytes()
        return b32_encode(data), data

    def decode(self, code):
        code = str(code).strip()
        if SET_SEP in code:
            main_part, suffix = code.split(SET_SEP, 1)
            out = self._decode_set_suffix(suffix)
            out["main"] = self.decode(main_part) if main_part else None
            out["main_code"] = main_part or None
            return out
        nbytes = (len(code.replace("-", "")) * 5) // 8
        data = b32_decode(code, nbytes)
        r = BitReader(data)
        _, kind, has_tail, rid, rver = _read_header(r)
        if kind == 1:
            return self._decode_set_suffix(code)
        recipe = self._get(rid, rver)
        out = {"_type": recipe.type_name, "_recipe": f"{rid}v{rver}"}
        for f in recipe.fields: out[f.name] = f.decode(r, self)
        if has_tail:
            flags = [r.get(1) for _ in recipe.tail_fields]
            for (n, nb), fl in zip(recipe.tail_fields, flags):
                if fl:
                    out["_tail_" + n] = bytes(r.get(8) for _ in range(nb)).hex()
        return out

    # ---- НАБІР v2: якір + «.» + суфікс ----
    @staticmethod
    def composition_fp(members):
        """members: [(code, qty)] → детермінований відбиток складу (4 байти)."""
        norm = sorted((str(c).strip().upper(), int(q)) for c, q in members)
        if any(q < 1 for _, q in norm): raise ValueError("кількість члена набору має бути ≥1")
        comp = "|".join(f"{c}*{q}" for c, q in norm)
        return hashlib.sha256(comp.encode("utf-8")).digest()[:4], comp

    def encode_set(self, members, main_code=None, set_name=None):
        """
        members: [(артикул_члена, кількість)]; main_code: артикул головного (має бути серед членів);
        без main_code — детермінований якір: лексикографічно найменший код члена.
        Повертає (повний_код, суфікс). Склад пишеться в sets_catalog (реєстр).
        """
        if not members: raise ValueError("набір порожній")
        recipe = self._get(2, 2)
        codes = [str(c).strip().upper() for c, _ in members]
        main = str(main_code).strip().upper() if main_code else min(codes)
        if main not in codes: raise ValueError("головний артикул має бути членом набору")
        fp, comp = self.composition_fp(members)
        has_tail = bool(set_name and canon(set_name))
        w = BitWriter(); _header(w, True, has_tail, recipe)
        for b in fp: w.put(b, 8)
        if has_tail:
            w.put(1, 1)
            for b in tail_fp(set_name, recipe.tail_fields[0][1]): w.put(b, 8)
        suffix = b32_encode(w.to_bytes())
        full = f"{main}{SET_SEP}{suffix}"
        self.sets[full] = {"main": main,
                           "members": [[c, int(q)] for c, q in sorted(((str(c).strip().upper(), q) for c, q in members))],
                           "name": set_name or None, "composition_fp": fp.hex()}
        return full, suffix

    def _decode_set_suffix(self, suffix):
        nbytes = (len(suffix.replace("-", "")) * 5) // 8
        r = BitReader(b32_decode(suffix, nbytes))
        _, kind, has_tail, rid, rver = _read_header(r)
        if kind != 1: raise ValueError("суфікс не є набором")
        recipe = self._get(rid, rver)
        fp = bytes(r.get(8) for _ in range(4)).hex()
        out = {"_type": recipe.type_name, "_recipe": f"{rid}v{rver}", "_is_set": True,
               "composition_fp": fp}
        if has_tail and r.get(1):
            out["_tail_set_name"] = bytes(r.get(8) for _ in range(recipe.tail_fields[0][1])).hex()
        # склад — з реєстру (як GS1 assortment → GDSN), НЕ з коду
        for full, rec in self.sets.items():
            if rec.get("composition_fp") == fp:
                out["members"] = rec["members"]; out["name"] = rec.get("name"); break
        return out

    def save_sets(self):
        if not self.sets_catalog_path: return
        data = {"_note": "Реєстр складу наборів: повний_код_набору → {main, members[[артикул,к-сть]], name, composition_fp}. Аналог GS1 GDSN для assortment: склад живе тут, а не в коді."}
        data.update(self.sets)
        with open(self.sets_catalog_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

# ─────────────────────────────────────────────────────────────────────────
# Рецепти (spec v3.0): ОДЯГ 1v3, МАТРАЦ 3v3 (окрема категорія від одягу), НАБІР 2v2
# ─────────────────────────────────────────────────────────────────────────
def build_system(registries_path, sets_catalog_path=None):
    s = System(registries_path, sets_catalog_path)

    # ОДЯГ v3: + origin_country (optional, ISO 3166-1). Тип — окремо від матраців (product_type).
    s.add_recipe(Recipe("ОДЯГ", 1, 3, [
        EnumField("brand", "brand"),
        EnumField("species", "species"),
        EnumField("type", "product_type"),
        ColorField("color"),
        EnumField("fiber", "fiber"),
        EnumField("fabric", "fabric"),
        FlagsField("mods", "mods"),
        EnumField("size", "size_label"),
        OptionalEnumField("origin_country", "origin_country"),
    ], tail_fields=[("print", 3), ("fit", 2)]))

    # МАТРАЦ v3: окрема категорія від одягу — власний тип (mattress_type), без mods/size.
    # + origin_country (optional): китай — це походження, НЕ бренд (§ dictionaries.json).
    s.add_recipe(Recipe("МАТРАЦ", 3, 3, [
        EnumField("brand", "brand"),
        EnumField("species", "species"),
        EnumField("type", "mattress_type"),
        ColorField("color"),
        EnumField("fiber", "fiber"),
        EnumField("fabric", "fabric"),
        DimField("dim_mm", 2, 12, "mm"),
        OptionalEnumField("origin_country", "origin_country"),
    ], tail_fields=[("print", 3)]))

    # НАБІР v2: якір + «.» + fp складу; склад у реєстрі
    s.add_recipe(Recipe("НАБІР", 2, 2, [], tail_fields=[("set_name", 3)], is_set=True))
    return s

# ─────────────────────────────────────────────────────────────────────────
# Самоперевірка + тест-вектори для портів
# ─────────────────────────────────────────────────────────────────────────
def main():
    here = os.path.dirname(os.path.abspath(__file__))
    regs = os.path.join(here, "..", "libraries", "dictionaries.json")
    s = build_system(regs)
    R_CLOTH, R_MAT = s._get(1, 3), s._get(3, 3)
    vectors = []

    def check(title, recipe, values, tail=None):
        code, raw = s.encode(recipe, values, tail)
        dec = s.decode(code)
        print(f"  {title}")
        print(f"    артикул : {code}  ({len(code)} симв., {len(raw)} байт)")
        body = {k: dec[k] for k in dec if not k.startswith('_')}
        print(f"    тіло↩   : {body}")
        tl = {k[6:]: dec[k] for k in dec if k.startswith('_tail_')}
        if tl: print(f"    хвіст   : {tl}  (звіряється, назад не читається)")
        vectors.append({"title": title, "code": code})
        return code, dec

    print("=" * 74); print("ОДЯГ v3 — тіло на стандартах (sRGB, ISO-волокно, origin_country)"); print("=" * 74)
    c1, d1 = check("футболка/кіт/чорний/бавовна(кулір)/M — базовий колір", R_CLOTH,
                   {"brand": "флоксі", "species": "кіт", "type": "футболка", "color": "чорний",
                    "fiber": "бавовна", "fabric": "кулір", "mods": [], "size": "M"})
    assert d1["color"].startswith("#000000"), d1["color"]
    assert d1["fiber"] == "cotton"
    c2, d2 = check("футболка/кіт/бавовна(кулір)/M + принт «піца» — колір відсутній (принт)", R_CLOTH,
                   {"brand": "флоксі", "species": "кіт", "type": "футболка", "color": "",
                    "fiber": "бавовна", "fabric": "кулір", "mods": [], "size": "M"},
                   tail={"print": "піца"})
    assert d2["color"] is None and "_tail_print" in d2
    c3, _ = check("комбінезон-снуд/кіт/полар(поліестр)/L + принт «космо»", R_CLOTH,
                  {"brand": "флоксі", "species": "кіт", "type": "комбінезон", "color": "",
                   "fiber": "поліестр", "fabric": "полар", "mods": ["снуд"], "size": "L"},
                  tail={"print": "космо"})
    c4, d4 = check("матрац/кіт/сірий/поліестр/плащівка 300×380 мм", R_MAT,
                   {"brand": "флоксі", "species": "кіт", "type": "матрац", "color": "сірий",
                    "fiber": "поліестр", "fabric": "плащівка", "dim_mm": (300, 380),
                    "origin_country": "CN"})
    assert d4["dim_mm"] == (300, 380)
    assert d4["origin_country"] == "CN", d4["origin_country"]

    print(); print("=" * 74); print("ІНВАРІАНТИ"); print("=" * 74)
    a = s.encode(R_CLOTH, {"brand": "Флоксі", "species": " КІТ ", "type": "Футболка",
                           "color": "ЧОРНИЙ", "fiber": "cotton", "fabric": "Кулір", "mods": [], "size": "m"})[0]
    assert a == c1, "детермінізм/аліаси зламано"
    print(f"  регістр/пробіли/аліас (бавовна==cotton): {a} == {c1}  OK")
    hx = s.encode(R_CLOTH, {"brand": "флоксі", "species": "кіт", "type": "футболка",
                            "color": "#000000", "fiber": "бавовна", "fabric": "кулір", "mods": [], "size": "M"})[0]
    assert hx == c1; print(f"  назва «чорний» == літеральний #000000  OK")
    p1 = s.encode(R_CLOTH, {"brand": "флоксі", "species": "кіт", "type": "футболка", "color": "",
                            "fiber": "поліестр", "fabric": "полар", "mods": [], "size": "M"})[0]
    p2 = s.encode(R_CLOTH, {"brand": "флоксі", "species": "кіт", "type": "футболка", "color": "",
                            "fiber": "поліестр", "fabric": "мікрофліс", "mods": [], "size": "M"})[0]
    assert p1 != p2; print(f"  полар != мікрофліс (торгова назва розрізняє)  OK")
    v1 = s.encode(R_CLOTH, {"brand": "флоксі", "species": "кіт", "type": "футболка", "color": "чорний",
                            "fiber": "бавовна", "fabric": "велюр", "mods": [], "size": "M"})[0]
    v2 = s.encode(R_CLOTH, {"brand": "флоксі", "species": "кіт", "type": "футболка", "color": "чорний",
                            "fiber": "поліестр", "fabric": "велюр", "mods": [], "size": "M"})[0]
    assert v1 != v2; print(f"  велюр-бавовна != велюр-поліестр (вісь волокна)  OK")
    m1 = s.encode(R_CLOTH, {"brand": "флоксі", "species": "кіт", "type": "комбінезон", "color": "",
                            "fiber": "поліестр", "fabric": "полар", "mods": ["снуд", "капюшон"], "size": "M"})[0]
    m2 = s.encode(R_CLOTH, {"brand": "флоксі", "species": "кіт", "type": "комбінезон", "color": "",
                            "fiber": "поліестр", "fabric": "полар", "mods": ["капюшон", "снуд"], "size": "M"})[0]
    assert m1 == m2; print(f"  порядок модифікацій не впливає  OK")
    t1 = s.encode(R_CLOTH, {"brand": "флоксі", "species": "кіт", "type": "футболка", "color": "",
                            "fiber": "бавовна", "fabric": "кулір", "mods": [], "size": "M"},
                  {"print": "Піца "})[0]
    assert t1 == c2; print(f"  хвіст детермінований («Піца » == «піца»)  OK")

    print(); print("=" * 74); print("НАБІР v2 — якір + «.» + fp складу (довжина стала)"); print("=" * 74)
    set1, suf1 = s.encode_set([(c3, 1), (c1, 1)], main_code=c3)
    set1b, _ = s.encode_set([(c1, 1), (c3, 1)], main_code=c3)   # інший порядок членів
    assert set1 == set1b; print(f"  порядок членів не впливає: OK")
    print(f"  набір (комбінезон-снуд ×1 + футболка ×1): {set1}  ({len(set1)} симв.)")
    multi, _ = s.encode_set([(c1, 3)])   # мультипак: 3 однакові, якір за замовчуванням
    print(f"  мультипак (футболка ×3):                 {multi}  ({len(multi)} симв.)")
    big = [(c1, 1), (c2, 2), (c3, 1), (c4, 5)]
    setbig, _ = s.encode_set(big, main_code=c4, set_name="великий мікс")
    print(f"  мікс 4 різновиди (з назвою):             {setbig}  ({len(setbig)} симв.) — довжина не росте від складу")
    ds = s.decode(set1)
    assert ds["_is_set"] and ds["main_code"] == c3 and ds["members"] == sorted([[c1, 1], [c3, 1]])
    print(f"  розшифровка: головний={ds['main']['type']}, членів={len(ds['members'])}, fp={ds['composition_fp']}  OK")
    q1, _ = s.encode_set([(c1, 1), (c3, 1)], main_code=c3)
    q2, _ = s.encode_set([(c1, 2), (c3, 1)], main_code=c3)
    assert q1 != q2; print(f"  кількість входить у відбиток (×1 != ×2)  OK")
    vectors.append({"title": "набір комбінезон-снуд+футболка", "code": set1})
    vectors.append({"title": "мультипак футболка ×3", "code": multi})

    print(); print("Відбитки рецептів:")
    print("  ОДЯГ 1v3  :", R_CLOTH.fingerprint(s))
    print("  МАТРАЦ 3v3:", R_MAT.fingerprint(s))
    print("  НАБІР 2v2 :", s._get(2, 2).fingerprint(s))

    print("\nТЕСТ-ВЕКТОРИ (для самоперевірки портів GAS/PHP):")
    print(json.dumps(vectors, ensure_ascii=False))
    print("\nУсі інваріанти пройдено.")

if __name__ == "__main__":
    main()
