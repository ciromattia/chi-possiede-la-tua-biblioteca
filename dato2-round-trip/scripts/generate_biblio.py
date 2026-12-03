#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Genera un campione sintetico di 500 record bibliografici in formato UNIMARC
(MARCXML + ISO2709), rappresentativo di un catalogo di pubblica lettura
italiano (stile SBN), organizzato in 6 gruppi pensati per isolare
punti di rischio diversi nella conversione verso un altro ILS (Koha).

Ogni record porta un campo 001 univoco (KFT-xxxxx), che funge sia da primo,
elementare test di fedelta' (l'identificativo originale sopravvive al giro
export/import cosi' com'e'?) sia da chiave per riassociare ogni record al
proprio gruppo tramite manifest_gruppi.json (intervalli di 001). Il gruppo
NON viene scritto in un campo 9xx del record: nel framework UNIMARC di
default di Koha il tag 995 e' riservato ai dati di copia/items (equivalente
del 952 in MARC21), quindi usarlo come "etichetta" avrebbe rischiato di
essere reinterpretato da Koha come dati di esemplare invece che ignorato,
falsando la misura.

Nessun dato reale: titoli, autori ed enti sono plausibili ma inventati o
tratti da opere di pubblico dominio/catalografia di esempio.
"""
import json
import random
from pathlib import Path

from pymarc import Record, Field, Subfield, XMLWriter

random.seed(20260918)

OUT_DIR = Path(__file__).resolve().parent.parent / "data"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------------------------------
# Materiale plausibile (inventato) per popolare i record
# --------------------------------------------------------------------------

TITLES = [
    "Storia d'Italia", "Il giardino segreto", "Lezioni di fisica quantistica",
    "Racconti dal Delta", "Manuale di biblioteconomia", "La lunga estate",
    "Atlante dei fiumi europei", "Poesie scelte", "Il tempo ritrovato",
    "Introduzione alla statistica", "Cronache di un paese", "L'ultimo treno",
    "Guida ai castelli veneti", "Elementi di diritto amministrativo",
    "Il mestiere di vivere", "Storie di confine", "La casa sul fiume",
    "Trattato di economia politica", "Fiabe e leggende del Polesine",
    "Architetture del Novecento", "Il silenzio delle cose",
    "Appunti di viaggio", "La biblioteca invisibile", "Voci dal cortile",
    "Piccola storia della stampa", "Il codice sommerso", "Terre basse",
    "Manuale di catalogazione UNIMARC", "Le stagioni del Po", "Controluce",
]

FIRST_NAMES = ["Maria", "Giulia", "Marco", "Andrea", "Paolo", "Chiara",
               "Luca", "Elena", "Francesco", "Sara", "Alessandro", "Anna"]
LAST_NAMES = ["Rossi", "Bianchi", "Ferrari", "Colombo", "Ricci", "Marino",
              "Greco", "Bruno", "Gallo", "Conti", "De Luca", "Mancini"]

CORPORATE_BODIES = [
    "Regione Veneto. Assessorato alla cultura",
    "Universita degli Studi di Ferrara. Dipartimento di Studi Umanistici",
    "Istituto Centrale per il Catalogo Unico (ICCU)",
    "Comune di Rovigo. Biblioteca civica",
    "Deputazione di Storia Patria per le Venezie",
]

PUBLISHERS = ["Marsilio", "Il Mulino", "Laterza", "Einaudi", "Cierre Edizioni",
              "Minelliana", "Franco Angeli", "Carocci", "Mondadori", "Nutrimenti"]

PLACES = ["Venezia", "Bologna", "Roma-Bari", "Torino", "Verona",
          "Rovigo", "Milano", "Padova", "Ferrara", "Napoli"]

SUBJECTS = ["Storia locale", "Biblioteconomia", "Fisica", "Letteratura italiana",
            "Diritto amministrativo", "Economia", "Architettura", "Poesia",
            "Statistica", "Geografia fisica", "Editoria", "Catalogazione"]

CDD_CLASSES = ["853", "020", "530", "945", "342", "330", "720", "851", "310", "551"]

# Note lunghe con caratteri diacritici / punteggiatura particolare, per
# testare la sopravvivenza di UTF-8 e di stringhe non banali nel round trip.
LONG_NOTES = [
    "Contiene un'appendice con tavole a colori fuori testo, numerate I-XII; "
    "in copertina: « con il patrocinio della Provincia ».",
    "Trad. dal francese; tit. orig.: Études sur le Delta du Pô. "
    "Bibliografia: p. 210-225. Indice dei nomi.",
    "Include CD-ROM allegato (non più disponibile nell'esemplare catalogato). "
    "Errata corrige a p. 4: “1975” da correggere in “1978”.",
    "Atti del convegno tenutosi a Rovigo il 12-14 ottobre; presentazione di "
    "A. Ferrari; con un saggio inedito e una nota editoriale.",
]

DIGITAL_HOSTS = [
    ("https://media.example-biblioteche.cloud/covers/{id}.jpg", "Copertina digitalizzata"),
    ("https://mlol.example.it/media/reader/{id}", "Testo integrale (prestito digitale)"),
    ("https://www.internetculturale.it/opere/{id}", "Digitalizzazione integrale"),
    ("https://opac.example.it/allegati/{id}.pdf", "Allegato locale (sommario/indice)"),
]


def base_record(idx, group):
    r = Record(force_utf8=True)
    r.leader = "00000nam a2200000   4500"
    ident = f"KFT-{idx:05d}"
    r.add_field(Field(tag="001", data=ident))
    r.add_field(Field(tag="801", indicators=[" ", "0"], subfields=[
        Subfield("a", "IT"), Subfield("b", "KFT-sample"), Subfield("c", "20260918"),
    ]))
    title = random.choice(TITLES)
    subtitle_pool = ["saggio critico", "seconda edizione riveduta", "con note e commento",
                      "raccolta di studi", None, None]
    subtitle = random.choice(subtitle_pool)
    author_ln, author_fn = random.choice(LAST_NAMES), random.choice(FIRST_NAMES)

    title_subfields = [Subfield("a", title)]
    if subtitle:
        title_subfields.append(Subfield("e", subtitle))
    title_subfields.append(Subfield("f", f"{author_fn} {author_ln}"))
    r.add_field(Field(tag="200", indicators=["1", " "], subfields=title_subfields))

    r.add_field(Field(tag="700", indicators=["0", "1"], subfields=[
        Subfield("a", author_ln), Subfield("b", author_fn), Subfield("4", "070"),
    ]))

    place, publisher = random.choice(PLACES), random.choice(PUBLISHERS)
    year = random.randint(1962, 2025)
    r.add_field(Field(tag="210", indicators=[" ", " "], subfields=[
        Subfield("a", place), Subfield("c", publisher), Subfield("d", str(year)),
    ]))

    pages = random.randint(48, 640)
    r.add_field(Field(tag="215", indicators=[" ", " "], subfields=[
        Subfield("a", f"{pages} p."), Subfield("c", "ill."), Subfield("d", "24 cm"),
    ]))

    isbn = f"97888{random.randint(1000000, 9999999)}"
    r.add_field(Field(tag="010", indicators=[" ", " "], subfields=[Subfield("a", isbn)]))

    r.add_field(Field(tag="606", indicators=[" ", " "], subfields=[
        Subfield("a", random.choice(SUBJECTS)),
    ]))
    r.add_field(Field(tag="676", indicators=[" ", " "], subfields=[
        Subfield("a", random.choice(CDD_CLASSES)), Subfield("v", "22"),
    ]))

    # NB: deliberatamente NON usiamo qui alcun campo del blocco 9xx come
    # "marcatore di gruppo": in UNIMARC il blocco 9xx e' di uso nazionale/
    # locale e nel framework UNIMARC di default di Koha il tag 995 e'
    # riservato ai dati di copia/items (l'equivalente del 952 in MARC21).
    # Usarlo per instrumentation avrebbe rischiato di essere reinterpretato
    # da Koha come dati di esemplare, invalidando la misura. L'appartenenza
    # al gruppo si ricava invece da manifest_gruppi.json (intervalli di 001),
    # e 001 stesso e' il primo, piu' semplice test di fedelta': l'identificativo
    # originale sopravvive al round trip cosi' com'e' o viene riscritto?
    return r, ident, title


def add_note(r, text=None):
    r.add_field(Field(tag="300", indicators=[" ", " "], subfields=[
        Subfield("a", text or random.choice(LONG_NOTES)),
    ]))


def group_a_semplici(n, start):
    """Monografie singole, caso 'facile' - gruppo di controllo."""
    out = []
    for i in range(n):
        r, ident, title = base_record(start + i, "A_semplice")
        out.append(r)
    return out


def group_b_serie_analitici(n, start):
    """Legami gerarchici: opere in piu' volumi / collane (461/462/463)."""
    out = []
    for i in range(n):
        r, ident, title = base_record(start + i, "B_serie_analitico")
        vol_no = random.randint(1, 6)
        set_title = f"{title} - Collana completa"
        r.add_field(Field(tag="461", indicators=[" ", "1"], subfields=[
            Subfield("1", "001"), Subfield("t", set_title),
            Subfield("v", f"vol. {vol_no}"),
        ]))
        r.add_field(Field(tag="225", indicators=["2", " "], subfields=[
            Subfield("a", "Biblioteca di studi veneti"), Subfield("v", str(vol_no)),
        ]))
        out.append(r)
    return out


def group_c_enti_relatori(n, start):
    """Piu' responsabili con codici di funzione, enti collettivi."""
    out = []
    for i in range(n):
        r, ident, title = base_record(start + i, "C_enti_relatori")
        r.add_field(Field(tag="710", indicators=["0", "2"], subfields=[
            Subfield("a", random.choice(CORPORATE_BODIES)), Subfield("4", "440"),
        ]))
        r.add_field(Field(tag="702", indicators=["0", "1"], subfields=[
            Subfield("a", random.choice(LAST_NAMES)), Subfield("b", random.choice(FIRST_NAMES)),
            Subfield("4", "730"),
        ]))
        r.add_field(Field(tag="702", indicators=["0", "1"], subfields=[
            Subfield("a", random.choice(LAST_NAMES)), Subfield("b", random.choice(FIRST_NAMES)),
            Subfield("4", "340"),
        ]))
        out.append(r)
    return out


def group_d_allegati_digitali(n, start):
    """Link 856 verso oggetti digitali (copertine, testo integrale, allegati)."""
    out = []
    for i in range(n):
        r, ident, title = base_record(start + i, "D_allegati_digitali")
        url_tpl, note = random.choice(DIGITAL_HOSTS)
        url = url_tpl.format(id=ident)
        r.add_field(Field(tag="856", indicators=["4", "0"], subfields=[
            Subfield("u", url), Subfield("z", note),
        ]))
        if random.random() < 0.4:
            # secondo allegato, per testare anche la molteplicita'
            url2_tpl, note2 = random.choice(DIGITAL_HOSTS)
            r.add_field(Field(tag="856", indicators=["4", "2"], subfields=[
                Subfield("u", url2_tpl.format(id=ident + "-b")), Subfield("z", note2),
            ]))
        out.append(r)
    return out


def group_e_campi_locali(n, start):
    """Campi/indicatori non standard o di uso locale (polo/ILS di provenienza).

    Il tag 909 qui e' scelto come campo locale "inventato" tipico di un
    sistema sorgente (nota interna di polo). E' parte del test verificare
    cosa succede davvero in Koha: se il 909 viaggia inalterato (probabile,
    essendo fuori da qualunque mappatura nota), se collide con qualche uso
    imprevisto della specifica installazione, o se l'interfaccia di stage/
    import lo segnala come campo sconosciuto. Qualunque di questi esiti va
    registrato nel report, non solo il caso "sopravvive intatto".
    """
    out = []
    for i in range(n):
        r, ident, title = base_record(start + i, "E_campi_locali")
        r.add_field(Field(tag="909", indicators=["9", "9"], subfields=[
            Subfield("a", "nota interna operatore"), Subfield("x", "non pubblica"),
            Subfield("d", "2024-03-11"),
        ]))
        # indicatori non standard/anomali per testare la tolleranza del parser
        r.add_field(Field(tag="200", indicators=["9", "9"], subfields=[
            Subfield("a", f"{title} (ristampa anastatica)"),
        ]))
        out.append(r)
    return out


def group_f_edge_cases(n, start):
    """Casi limite: multi-ISBN, subfield ripetuti identici, note lunghissime."""
    out = []
    for i in range(n):
        r, ident, title = base_record(start + i, "F_edge_case")
        # secondo ISBN/ISSN
        r.add_field(Field(tag="011", indicators=[" ", " "], subfields=[
            Subfield("a", f"2035-{random.randint(1000,9999)}"),
        ]))
        # nota lunga con caratteri speciali
        add_note(r)
        add_note(r, "Seconda nota, quasi identica alla precedente per struttura, "
                     "ma con contenuto diverso: verificare che entrambe sopravvivano "
                     "distintamente e nell'ordine originale.")
        # subfield $a ripetuto nello stesso campo soggetto (pratica non incoraggiata
        # ma riscontrabile in cataloghi storici)
        r.add_field(Field(tag="606", indicators=[" ", " "], subfields=[
            Subfield("a", "Storia locale"), Subfield("a", "Fonti d'archivio"),
        ]))
        out.append(r)
    return out


def main():
    records = []
    idx = 1
    plan = [
        (group_a_semplici, 250),
        (group_b_serie_analitici, 80),
        (group_c_enti_relatori, 60),
        (group_d_allegati_digitali, 50),
        (group_e_campi_locali, 40),
        (group_f_edge_cases, 20),
    ]
    manifest = []
    for fn, n in plan:
        batch = fn(n, idx)
        records.extend(batch)
        manifest.append({"group": fn.__name__, "count": n, "start_id": f"KFT-{idx:05d}",
                          "end_id": f"KFT-{idx+n-1:05d}"})
        idx += n

    assert len(records) == 500, f"attesi 500 record, generati {len(records)}"

    xml_path = OUT_DIR / "biblio_originale.xml"
    writer = XMLWriter(open(xml_path, "wb"))
    for r in records:
        writer.write(r)
    writer.close()

    iso_path = OUT_DIR / "biblio_originale.mrc"
    with open(iso_path, "wb") as f:
        for r in records:
            f.write(r.as_marc())

    with open(OUT_DIR / "manifest_gruppi.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"Generati {len(records)} record.")
    print(f"MARCXML: {xml_path}")
    print(f"ISO2709: {iso_path}")
    print(f"Manifest gruppi: {OUT_DIR / 'manifest_gruppi.json'}")


if __name__ == "__main__":
    main()
