#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Genera un campione sintetico di anagrafiche utenti (patron) nel formato CSV
richiesto dallo strumento di import di Koha (Home -> Tools -> Import patrons),
con un sottoinsieme di casi che notoriamente non hanno un percorso di export
altrettanto standard (patron_attributes, relazioni tutore/minore, indirizzi
multipli). Nessun dato reale: nomi e recapiti sono inventati.
"""
import csv
import random
from pathlib import Path

random.seed(20260918)

OUT_DIR = Path(__file__).resolve().parent.parent / "data"
OUT_DIR.mkdir(parents=True, exist_ok=True)

FIRST_NAMES = ["Maria", "Giulia", "Marco", "Andrea", "Paolo", "Chiara",
               "Luca", "Elena", "Francesco", "Sara", "Alessandro", "Anna",
               "Giorgio", "Martina", "Davide", "Beatrice"]
LAST_NAMES = ["Rossi", "Bianchi", "Ferrari", "Colombo", "Ricci", "Marino",
              "Greco", "Bruno", "Gallo", "Conti", "De Luca", "Mancini",
              "Costa", "Fontana", "Barbieri", "Villa"]
CITIES = ["Rovigo", "Adria", "Badia Polesine", "Lendinara", "Occhiobello"]
CATEGORIES = ["A", "S", "J", "P"]  # Adulti, Studenti, Ragazzi, Personale (esempio)

# Header coerente con lo schema atteso da tools/import_borrowers.pl (Koha):
# cardnumber e surname sono i campi minimi obbligatori; branchcode e
# categorycode sono richiesti dal sistema; patron_attributes veicola gli
# attributi extended configurati localmente, con sintassi "CODICE:valore".
HEADER = [
    "cardnumber", "surname", "firstname", "categorycode", "branchcode",
    "dateofbirth", "address", "city", "zipcode", "phone", "email",
    "guarantor_id", "patron_attributes", "sms_provider_note",
]


def make_row(i, guarantor_pool):
    ln, fn = random.choice(LAST_NAMES), random.choice(FIRST_NAMES)
    cat = random.choice(CATEGORIES)
    birth_year = random.randint(1945, 2018) if cat != "J" else random.randint(2013, 2019)
    guarantor = ""
    if cat == "J" and guarantor_pool:
        guarantor = random.choice(guarantor_pool)
    # attributo esteso locale, tipico di installazioni personalizzate:
    # non ha una colonna dedicata nello schema standard Koha, viaggia solo
    # tramite la sintassi patron_attributes (rischio di perdita se il sistema
    # di destinazione non ha configurato lo stesso AttributeType).
    attr = f"CONSENSO_NEWSLETTER:{random.choice(['si','no'])};TESSERA_REGIONALE:{random.randint(100000,999999)}"
    row = {
        "cardnumber": f"KFTU{i:05d}",
        "surname": ln,
        "firstname": fn,
        "categorycode": cat,
        "branchcode": "SEDE1",
        "dateofbirth": f"{birth_year}-01-15",
        "address": f"Via {random.choice(['Roma','Garibaldi','Mazzini','Verdi'])} {random.randint(1,120)}",
        "city": random.choice(CITIES),
        "zipcode": f"45{random.randint(100,999)}",
        "phone": f"03{random.randint(10000000,99999999)}",
        "email": f"{fn.lower()}.{ln.lower()}{i}@example.com",
        "guarantor_id": guarantor,
        "patron_attributes": attr,
        # campo "di servizio", non previsto dallo schema Koha: serve a
        # verificare che le colonne non riconosciute vengano segnalate come
        # perse in modo esplicito, non silenziosamente ignorate.
        "sms_provider_note": "preferenza canale: SMS (fornitore locale non piu' attivo)",
    }
    return row


def main():
    rows = []
    guarantor_ids = []
    n = 60
    for i in range(1, n + 1):
        row = make_row(i, guarantor_ids)
        rows.append(row)
        if row["categorycode"] != "J":
            guarantor_ids.append(row["cardnumber"])

    out_path = OUT_DIR / "patrons_originale.csv"
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=HEADER)
        w.writeheader()
        for r in rows:
            w.writerow(r)

    print(f"Generati {len(rows)} record anagrafici.")
    print(f"CSV: {out_path}")


if __name__ == "__main__":
    main()
