#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pip_feed_adapter.py — міст ARTIKUL clothing.csv → вхід pilot/floksipet/build.py (PIP v2.2).

НЕ чіпає docs/git_PIP/ (сам протокол і build.py лишаються незмінними) — лише готує
проміжний CSV, який build.py вже вміє читати нативно через свій CSV_ALIASES.

Правила мапування (узгоджено з власником):
  - id (nonce)  = артикул (build.py вже розпізнає «артикул» як id/nonce — без змін)
  - color       = колір, якщо непорожній, ІНАКШЕ різновид. Одна вісь, одне правило:
                  «колір це і є різновид, просто хвостовий, коли не резолвиться в hex».
                  Сигнал hex-vs-опак уже структурний (яка з двох колонок непорожня) —
                  новий маркер у самому артикулі не потрібен.
  - description = технічний підпис з полотно + модифікації + посадка. У build.py немає
                  окремого invariant-каналу для цих осей (whitelist лише
                  gtin/brand/material/color/size) — єдиний канал без зміни build.py —
                  вільний текст опису. Додається ПІСЛЯ реального опису власника
                  (колонка «опис»/«description»), якщо вона присутня в джерелі.
  - кількість, ціна, фото, опис, посилання, gtin, вага, стан, наявність — передаються
    наскрізь без змін під тими іменами, які build.py вже розпізнає (CSV_ALIASES) —
    жодних змін у build.py не потрібно, коли власник додасть ці колонки сам.

Використання:
  python3 pip_feed_adapter.py <clothing.csv> [-o <проміжний.csv>]
"""

import argparse
import csv
import os

# Колонки, які build.py вже розпізнає нативно (CSV_ALIASES) — передаються без змін,
# якщо присутні у вхідному файлі. Опис обробляється окремо (див. compose_description).
PASSTHROUGH = [
    "кількість", "ціна", "price", "вартість",
    "фото", "image", "image_link", "photo",
    "link", "url", "посилання",
    "gtin", "shipping_weight", "вага",
    "condition", "стан", "availability", "наявність",
]


def compose_description(row, existing_desc):
    """Технічний підпис з осей, яких build.py не знає (полотно/модифікації/посадка)."""
    parts = []
    fabric = (row.get("полотно") or "").strip()
    mods = (row.get("модифікації") or "").strip()
    fit = (row.get("посадка") or "").strip()
    if fabric:
        parts.append(f"Полотно: {fabric}.")
    if mods:
        parts.append(f"Модифікації: {mods}.")
    if fit:
        parts.append(f"Посадка: {fit}.")
    tech = " ".join(parts)
    if existing_desc and tech:
        return f"{existing_desc} {tech}"
    return existing_desc or tech


def adapt_row(row):
    """Один рядок clothing.csv → рядок для build.py. Повертає (out, used_color_fallback)."""
    out = {
        "id": (row.get("артикул") or "").strip(),
        "brand": (row.get("бренд") or "").strip(),
        "material": (row.get("матеріал") or "").strip(),
        "size": (row.get("розмір") or "").strip(),
        "title": (row.get("назва") or "").strip(),
    }

    color = (row.get("колір") or "").strip()
    variant = (row.get("різновид") or "").strip()
    out["color"] = color or variant
    used_fallback = (not color) and bool(variant)

    existing_desc = (row.get("опис") or row.get("description") or "").strip()
    desc = compose_description(row, existing_desc)
    if desc:
        out["description"] = desc

    for key in PASSTHROUGH:
        v = row.get(key)
        if v not in (None, ""):
            out[key] = v

    return out, used_fallback


def main():
    ap = argparse.ArgumentParser(description="ARTIKUL clothing.csv → вхід build.py (PIP v2.2)")
    ap.add_argument("input", help="clothing.csv (або збагачена власником копія з ціна/фото/опис/посилання)")
    ap.add_argument("-o", "--out", default=None, help="проміжний CSV (default: <input>_pip.csv поруч)")
    args = ap.parse_args()

    out_path = args.out or os.path.splitext(args.input)[0] + "_pip.csv"

    rows_out, fallback_count, tech_desc_count, total = [], 0, 0, 0
    with open(args.input, encoding="utf-8") as f:
        rdr = csv.DictReader(f)
        for row in rdr:
            total += 1
            out, used_fallback = adapt_row(row)
            if not out["id"]:
                continue
            if used_fallback:
                fallback_count += 1
            if out.get("description"):
                tech_desc_count += 1
            rows_out.append(out)

    base_cols = ["id", "brand", "material", "color", "size", "title", "description"]
    extra_cols = []
    for r in rows_out:
        for k in r:
            if k not in base_cols and k not in extra_cols:
                extra_cols.append(k)
    fieldnames = base_cols + extra_cols

    with open(out_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows_out)

    has_price = any(any(c in r for c in ("ціна", "price", "вартість")) for r in rows_out)
    has_image = any(any(c in r for c in ("фото", "image", "image_link", "photo")) for r in rows_out)

    print(f"OK: {len(rows_out)}/{total} рядків адаптовано → {out_path}")
    print(f"  колір узято з «різновид» (fallback, hex не резолвився в ARTIKUL): {fallback_count}")
    print(f"  опис із технічним підписом (полотно/модифікації/посадка): {tech_desc_count}")
    print(f"  ціна присутня: {'так' if has_price else 'ні (додасть власник пізніше)'}")
    print(f"  фото присутнє: {'так' if has_image else 'ні (додасть власник пізніше)'}")


if __name__ == "__main__":
    main()
