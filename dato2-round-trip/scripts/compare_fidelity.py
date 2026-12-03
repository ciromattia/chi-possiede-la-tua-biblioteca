#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Confronta un file ORIGINALE con il file RI-ESPORTATO dopo il giro
import -> export in Koha (o in qualunque altro sistema), e classifica ogni
valore del record originale in una di tre categorie:

  intatto    -> stesso tag/subfield, stesso valore, nel record corrispondente
  degradato  -> il valore sopravvive ma cambia forma: stesso tag/subfield con
                valore alterato, OPPURE lo stesso valore testuale ricompare
                in un tag/subfield diverso (rimappato)
  perso      -> il valore non si trova da nessuna parte nel record esportato

Funziona sia su coppie di file MARC (MARCXML o ISO2709, tramite pymarc) sia
su coppie di file CSV (anagrafiche, circolazione, relazioni, allegati),
usando lo stesso identificatore per accoppiare i record fra i due file.

Uso:
  python3 compare_fidelity.py marc  <originale.xml> <riesportato.xml> \
      [--manifest ../data/manifest_gruppi.json] [--out ../report/fedelta_biblio.json]

  python3 compare_fidelity.py csv <originale.csv> <riesportato.csv> \
      --key <nome_colonna_chiave> [--out ../report/fedelta_xxx.json]

Il file JSON prodotto e' pensato per essere riletto da build_report.py per
generare la tabella finale in Markdown.
"""
import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

from pymarc import parse_xml_to_array, MARCReader


# --------------------------------------------------------------------------
# Lettura MARC (autodetect XML vs ISO2709)
# --------------------------------------------------------------------------

def load_marc(path):
    data = Path(path).read_bytes()
    stripped = data.lstrip()
    if stripped.startswith(b"<?xml") or stripped.startswith(b"<collection"):
        return parse_xml_to_array(Path(path).open("rb"))
    reader = MARCReader(data, force_utf8=True)
    return list(reader)


def marc_id(record):
    fields = record.get_fields("001")
    return fields[0].data.strip() if fields else None


def flatten_marc(record):
    """Elenco di (tag, subfield_code, valore) per ogni occorrenza nel record."""
    out = []
    for field in record.fields:
        if field.is_control_field():
            out.append((field.tag, "_", field.data))
        else:
            for sub in field.subfields:
                out.append((field.tag, sub.code, sub.value))
    return out


def compare_marc(orig_path, export_path, manifest_path=None):
    originals = load_marc(orig_path)
    exported = load_marc(export_path)

    manifest = []
    if manifest_path and Path(manifest_path).exists():
        manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))

    def group_of(ident):
        try:
            n = int(ident.split("-")[1])
        except Exception:
            return "sconosciuto"
        for g in manifest:
            start = int(g["start_id"].split("-")[1])
            end = int(g["end_id"].split("-")[1])
            if start <= n <= end:
                return g["group"]
        return "sconosciuto"

    exported_by_id = {}
    exported_no_id = []
    for r in exported:
        rid = marc_id(r)
        if rid:
            exported_by_id[rid] = r
        else:
            exported_no_id.append(r)

    # Fallback di appaiamento: molti ILS (Koha UNIMARC incluso) riscrivono il
    # 001 con il proprio identificativo interno. In quel caso si appaia per
    # titolo proprio + indicazione di responsabilita' (200$a + 200$f), in
    # ordine, senza riusare lo stesso record esportato due volte.
    def title_key(rec):
        f = rec.get_fields("200")
        if not f:
            return None
        a = f[0].get_subfields("a")
        fr = f[0].get_subfields("f")
        return ((a[0] if a else "").strip(), (fr[0] if fr else "").strip())

    by_title = defaultdict(list)
    for idx, r in enumerate(exported):
        k = title_key(r)
        if k:
            by_title[k].append(idx)
    used = set()
    ids_orig = set(marc_id(o) for o in originals)
    for rid, r in exported_by_id.items():
        if rid in ids_orig:
            used.add(id(r))

    def fallback_match(orig):
        k = title_key(orig)
        for idx in by_title.get(k, []):
            r = exported[idx]
            if id(r) not in used:
                used.add(id(r))
                return r
        return None

    results = {
        "totale_record_originali": len(originals),
        "totale_record_esportati": len(exported),
        "record_non_ritrovati": [],
        "per_gruppo": defaultdict(lambda: {"intatto": 0, "degradato": 0, "perso": 0}),
        "per_campo": defaultdict(lambda: {"intatto": 0, "degradato": 0, "perso": 0}),
        "id_001_sopravvissuto": 0,
        "id_001_totale": len(originals),
        "appaiati_per_titolo": 0,
        "dettaglio_perdite": [],
    }

    for orig in originals:
        oid = marc_id(orig)
        group = group_of(oid) if oid else "sconosciuto"
        match = exported_by_id.get(oid) if oid else None

        if match is not None:
            results["id_001_sopravvissuto"] += 1
        else:
            match = fallback_match(orig)
            if match is not None:
                results["appaiati_per_titolo"] += 1
        if match is None:
            results["record_non_ritrovati"].append(oid)
            # tutto il record e' perso: conta ogni valore come perso
            for tag, code, val in flatten_marc(orig):
                key = f"{tag}${code}"
                results["per_campo"][key]["perso"] += 1
                results["per_gruppo"][group]["perso"] += 1
            continue

        exported_flat = flatten_marc(match)
        exported_values = [v for (_, _, v) in exported_flat]
        exported_by_tag_code = defaultdict(list)
        for t, c, v in exported_flat:
            exported_by_tag_code[(t, c)].append(v)

        for tag, code, val in flatten_marc(orig):
            key = f"{tag}${code}"
            same_slot = exported_by_tag_code.get((tag, code), [])
            if val in same_slot:
                status = "intatto"
            elif same_slot:
                status = "degradato"  # stesso tag/subfield presente, valore alterato sul posto
            elif val in exported_values:
                status = "degradato"  # valore intatto ma rimappato in un altro tag/subfield
            else:
                status = "perso"
                results["dettaglio_perdite"].append(
                    {"id": oid, "gruppo": group, "campo": key, "valore": val[:120]}
                )
            results["per_campo"][key][status] += 1
            results["per_gruppo"][group][status] += 1

    results["per_gruppo"] = dict(results["per_gruppo"])
    results["per_campo"] = dict(results["per_campo"])
    return results


# --------------------------------------------------------------------------
# Confronto CSV generico (anagrafiche, circolazione, relazioni, allegati)
# --------------------------------------------------------------------------

def compare_csv(orig_path, export_path, key_col):
    with open(orig_path, newline="", encoding="utf-8") as f:
        originals = list(csv.DictReader(f))
    with open(export_path, newline="", encoding="utf-8") as f:
        exported = list(csv.DictReader(f))

    exported_by_key = {row.get(key_col): row for row in exported if row.get(key_col)}
    all_exported_values_per_row = {
        row.get(key_col): set(v for v in row.values() if v) for row in exported
    }

    per_campo = defaultdict(lambda: {"intatto": 0, "degradato": 0, "perso": 0})
    record_non_ritrovati = []
    dettaglio_perdite = []

    for row in originals:
        k = row.get(key_col)
        match = exported_by_key.get(k)
        if match is None:
            record_non_ritrovati.append(k)
            for col, val in row.items():
                if val == "":
                    continue
                per_campo[col]["perso"] += 1
            continue
        match_values = all_exported_values_per_row.get(k, set())
        for col, val in row.items():
            if val == "":
                continue
            if match.get(col) == val:
                per_campo[col]["intatto"] += 1
            elif val in match_values:
                per_campo[col]["degradato"] += 1
            else:
                per_campo[col]["perso"] += 1
                dettaglio_perdite.append({"chiave": k, "campo": col, "valore": val[:120]})

    return {
        "totale_record_originali": len(originals),
        "totale_record_esportati": len(exported),
        "record_non_ritrovati": record_non_ritrovati,
        "per_campo": dict(per_campo),
        "dettaglio_perdite": dettaglio_perdite,
    }


def pct(part, total):
    return round(100.0 * part / total, 1) if total else 0.0


def print_summary(results, is_marc):
    print(f"Record originali: {results['totale_record_originali']}")
    print(f"Record ritrovati nell'export: "
          f"{results['totale_record_originali'] - len(results['record_non_ritrovati'])}")
    if results["record_non_ritrovati"]:
        print(f"ATTENZIONE: {len(results['record_non_ritrovati'])} record non ritrovati "
              f"(persi interamente o con identificativo cambiato).")

    tot_intatto = tot_degr = tot_perso = 0
    for campo, c in results["per_campo"].items():
        tot_intatto += c["intatto"]
        tot_degr += c["degradato"]
        tot_perso += c["perso"]
    tot = tot_intatto + tot_degr + tot_perso
    print("\n=== Riepilogo complessivo (per singolo valore di campo) ===")
    print(f"Intatto:   {tot_intatto:5d}  ({pct(tot_intatto, tot)}%)")
    print(f"Degradato: {tot_degr:5d}  ({pct(tot_degr, tot)}%)")
    print(f"Perso:     {tot_perso:5d}  ({pct(tot_perso, tot)}%)")

    if is_marc and "id_001_sopravvissuto" in results:
        print(f"\nIdentificativo 001 sopravvissuto: "
              f"{results['id_001_sopravvissuto']}/{results['id_001_totale']} "
              f"({pct(results['id_001_sopravvissuto'], results['id_001_totale'])}%)")
        if results.get("appaiati_per_titolo"):
            print(f"Record appaiati per titolo (001 riscritto dal sistema): "
                  f"{results['appaiati_per_titolo']}")

    print("\n=== Dettaglio per campo ===")
    for campo, c in sorted(results["per_campo"].items()):
        t = c["intatto"] + c["degradato"] + c["perso"]
        print(f"  {campo:10s} intatto={pct(c['intatto'],t):5.1f}%  "
              f"degradato={pct(c['degradato'],t):5.1f}%  perso={pct(c['perso'],t):5.1f}%  (n={t})")

    if "per_gruppo" in results:
        print("\n=== Dettaglio per gruppo (solo record MARC) ===")
        for gruppo, c in sorted(results["per_gruppo"].items()):
            t = c["intatto"] + c["degradato"] + c["perso"]
            print(f"  {gruppo:22s} intatto={pct(c['intatto'],t):5.1f}%  "
                  f"degradato={pct(c['degradato'],t):5.1f}%  perso={pct(c['perso'],t):5.1f}%  (n={t})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="kind", required=True)

    p_marc = sub.add_parser("marc")
    p_marc.add_argument("originale")
    p_marc.add_argument("esportato")
    p_marc.add_argument("--manifest", default=None)
    p_marc.add_argument("--out", default=None)

    p_csv = sub.add_parser("csv")
    p_csv.add_argument("originale")
    p_csv.add_argument("esportato")
    p_csv.add_argument("--key", required=True)
    p_csv.add_argument("--out", default=None)

    args = ap.parse_args()

    if args.kind == "marc":
        results = compare_marc(args.originale, args.esportato, args.manifest)
        is_marc = True
    else:
        results = compare_csv(args.originale, args.esportato, args.key)
        is_marc = False

    print_summary(results, is_marc)

    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nRisultati salvati in {args.out}")


if __name__ == "__main__":
    main()
