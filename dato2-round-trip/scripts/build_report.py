#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Legge i JSON prodotti da compare_fidelity.py e genera una tabella Markdown
pronta da incollare nel dossier CFP (sezione 6, Dato 2), nello stesso stile
di dati-domini-terzi-opac.md.

Uso:
  python3 build_report.py --biblio ../report/fedelta_biblio.json \
      [--patrons ../report/fedelta_patrons.json] \
      --out ../report/dato2_fedelta.md
"""
import argparse
import json
from pathlib import Path


def pct(part, total):
    return round(100.0 * part / total, 1) if total else 0.0


def totals(per_campo):
    t = {"intatto": 0, "degradato": 0, "perso": 0}
    for c in per_campo.values():
        for k in t:
            t[k] += c[k]
    return t


def render_marc_section(data):
    lines = []
    lines.append("## Round trip catalografico (UNIMARC, campione bibliografico)\n")
    lines.append(f"- Record originali: **{data['totale_record_originali']}**")
    ritrovati = data['totale_record_originali'] - len(data['record_non_ritrovati'])
    lines.append(f"- Record ritrovati dopo il giro export/import: **{ritrovati}** "
                 f"({pct(ritrovati, data['totale_record_originali'])}%)")
    if "id_001_sopravvissuto" in data:
        lines.append(f"- Identificativo originale (001) sopravvissuto: "
                     f"**{pct(data['id_001_sopravvissuto'], data['id_001_totale'])}%**")
    t = totals(data["per_campo"])
    tot = sum(t.values())
    lines.append(f"\n**Fedeltà complessiva sui valori di campo (n={tot}):** "
                 f"intatto {pct(t['intatto'], tot)}% · "
                 f"degradato/rimappato {pct(t['degradato'], tot)}% · "
                 f"perso {pct(t['perso'], tot)}%\n")

    if "per_gruppo" in data:
        lines.append("### Per categoria di record\n")
        lines.append("| Categoria | Intatto | Degradato/rimappato | Perso |")
        lines.append("|---|---|---|---|")
        for gruppo, c in sorted(data["per_gruppo"].items()):
            gt = sum(c.values())
            lines.append(f"| {gruppo} | {pct(c['intatto'], gt)}% | "
                         f"{pct(c['degradato'], gt)}% | {pct(c['perso'], gt)}% |")
        lines.append("")

    lines.append("### Per campo\n")
    lines.append("| Campo | Intatto | Degradato/rimappato | Perso | n |")
    lines.append("|---|---|---|---|---|")
    for campo, c in sorted(data["per_campo"].items()):
        ct = sum(c.values())
        lines.append(f"| {campo} | {pct(c['intatto'], ct)}% | {pct(c['degradato'], ct)}% | "
                     f"{pct(c['perso'], ct)}% | {ct} |")
    return "\n".join(lines)


def render_csv_section(title, data):
    lines = [f"## {title}\n"]
    ritrovati = data['totale_record_originali'] - len(data['record_non_ritrovati'])
    lines.append(f"- Record originali: **{data['totale_record_originali']}**, "
                 f"ritrovati: **{ritrovati}** "
                 f"({pct(ritrovati, data['totale_record_originali'])}%)")
    t = totals(data["per_campo"])
    tot = sum(t.values())
    lines.append(f"\n**Fedeltà complessiva sui valori di campo (n={tot}):** "
                 f"intatto {pct(t['intatto'], tot)}% · "
                 f"degradato/rimappato {pct(t['degradato'], tot)}% · "
                 f"perso {pct(t['perso'], tot)}%\n")
    lines.append("| Campo | Intatto | Degradato/rimappato | Perso | n |")
    lines.append("|---|---|---|---|---|")
    for campo, c in sorted(data["per_campo"].items()):
        ct = sum(c.values())
        lines.append(f"| {campo} | {pct(c['intatto'], ct)}% | {pct(c['degradato'], ct)}% | "
                     f"{pct(c['perso'], ct)}% | {ct} |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--biblio", required=True)
    ap.add_argument("--patrons", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    sections = ["# Dato 2 — Fedeltà del round trip export/import (Koha)\n"]
    sections.append(render_marc_section(json.loads(Path(args.biblio).read_text(encoding="utf-8"))))
    if args.patrons and Path(args.patrons).exists():
        sections.append(render_csv_section(
            "Round trip anagrafiche utenti (CSV patron import/export)",
            json.loads(Path(args.patrons).read_text(encoding="utf-8"))))

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("\n\n".join(sections) + "\n", encoding="utf-8")
    print(f"Report scritto in {args.out}")


if __name__ == "__main__":
    main()
