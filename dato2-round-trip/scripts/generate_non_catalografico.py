#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Genera campioni sintetici per i tre domini "non catalografici" da sottoporre
allo stesso test di round trip del catalogo:
  1. storico movimenti (prestiti/restituzioni/rinnovi)
  2. relazioni fra record che NON passano per i legami UNIMARC gia' testati
     (461/463) - qui: note di rimando, opere correlate, traduzioni
  3. allegati digitali con metadati completi (non solo l'URL gia' testato
     via campo 856 nel campione bibliografico)

A differenza del campione bibliografico, per questi tre domini Koha (come la
maggior parte degli ILS) non offre uno strumento di export/import bulk
"nativo e simmetrico" paragonabile a bulkmarcimport.pl per i record
bibliografici: il test deve quindi anche verificare e documentare QUALE
percorso di import/export esiste realmente (se esiste), non solo la fedelta'
dei campi. Questo e' di per se' un risultato da riportare nel talk.
"""
import csv
import random
from pathlib import Path

random.seed(20260918)

OUT_DIR = Path(__file__).resolve().parent.parent / "data"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def gen_circolazione():
    rows = []
    header = ["cardnumber", "biblio_kft_id", "item_barcode", "checkout_date",
              "due_date", "return_date", "renewals", "checkout_library",
              "note_operatore"]
    for i in range(1, 121):
        cardnumber = f"KFTU{random.randint(1,60):05d}"
        biblio = f"KFT-{random.randint(1,500):05d}"
        checkout = f"2025-{random.randint(1,12):02d}-{random.randint(1,28):02d}"
        returned = "" if random.random() < 0.15 else checkout.replace("2025", "2025")
        rows.append({
            "cardnumber": cardnumber,
            "biblio_kft_id": biblio,
            "item_barcode": f"BC{i:06d}",
            "checkout_date": checkout,
            "due_date": checkout,
            "return_date": returned,
            "renewals": random.randint(0, 2),
            "checkout_library": "SEDE1",
            "note_operatore": "proroga concessa telefonicamente" if random.random() < 0.1 else "",
        })
    path = OUT_DIR / "circolazione_storico_originale.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader()
        w.writerows(rows)
    return path, len(rows)


def gen_relazioni():
    rows = []
    header = ["biblio_kft_id_a", "tipo_relazione", "biblio_kft_id_b_o_testo_libero"]
    tipi = ["traduzione_di", "vedi_anche", "continua", "recensito_in", "adattamento_di"]
    for i in range(1, 71):
        a = f"KFT-{random.randint(1,500):05d}"
        tipo = random.choice(tipi)
        # alcune relazioni puntano a un altro record del campione, altre a
        # testo libero (un'opera esterna al campione, citata solo per titolo):
        # questo secondo caso e' quello che quasi certamente non sopravvive
        # a un import strutturato.
        if random.random() < 0.6:
            b = f"KFT-{random.randint(1,500):05d}"
        else:
            b = "Opera esterna al campione, citata solo per titolo/autore in nota"
        rows.append({"biblio_kft_id_a": a, "tipo_relazione": tipo,
                      "biblio_kft_id_b_o_testo_libero": b})
    path = OUT_DIR / "relazioni_originale.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader()
        w.writerows(rows)
    return path, len(rows)


def gen_allegati():
    rows = []
    header = ["biblio_kft_id", "nome_file", "mimetype", "dimensione_byte",
              "checksum_sha256_fittizio", "data_caricamento", "diritti_accesso",
              "descrizione"]
    for i in range(1, 56):
        biblio = f"KFT-{random.randint(1,500):05d}"
        rows.append({
            "biblio_kft_id": biblio,
            "nome_file": f"allegato_{i:03d}.pdf",
            "mimetype": "application/pdf",
            "dimensione_byte": random.randint(50_000, 8_000_000),
            "checksum_sha256_fittizio": f"{i:064x}"[:64],
            "data_caricamento": f"2023-{random.randint(1,12):02d}-{random.randint(1,28):02d}",
            "diritti_accesso": random.choice(["pubblico", "solo in sede", "riservato"]),
            "descrizione": "Sommario/indice digitalizzato" if i % 3 else "Copia digitale completa",
        })
    path = OUT_DIR / "allegati_originale.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader()
        w.writerows(rows)
    return path, len(rows)


def main():
    for gen in (gen_circolazione, gen_relazioni, gen_allegati):
        path, n = gen()
        print(f"{path.name}: {n} righe")


if __name__ == "__main__":
    main()
