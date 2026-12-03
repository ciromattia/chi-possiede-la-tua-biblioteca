# Dato 2 — Round trip export → import → export

**Domanda:** se una biblioteca prova a portare i propri dati in un altro sistema, cosa arriva intatto, cosa cambia e cosa si perde?

Il sistema di arrivo è **Koha** (open source, flavour UNIMARC) in un ambiente di test, [koha-testing-docker](https://gitlab.com/koha-community/koha-testing-docker). Tutti i dati in `data/` sono **sintetici**: nomi, titoli e anagrafiche sono inventati, gli indirizzi email usano il dominio riservato `example.com`.

## Contenuto

| Percorso | Cosa contiene |
|---|---|
| `data/biblio_originale.xml`, `.mrc` | 500 record UNIMARC in 6 gruppi: serie, enti e relatori multipli, campi locali, link, diacritici, casi limite (`manifest_gruppi.json`) |
| `data/patrons_originale.csv` | 60 anagrafiche, con garanti, attributi locali e una colonna fuori schema |
| `data/patrons_con_relazione.csv` | le stesse, con il tipo di relazione del garante (segnaposto `__REL__`) |
| `data/circolazione_storico_originale.csv`, `relazioni_originale.csv`, `allegati_originale.csv` | 245 righe di dati non catalografici |
| `scripts/generate_*.py` | i generatori dei campioni |
| `scripts/compare_fidelity.py` | il confronto valore per valore: intatto, alterato o perso |
| `scripts/build_report.py` | la tabella riassuntiva in Markdown |
| `setup_koha_ktd.sh` | prepara l'istanza Koha UNIMARC |
| `run_1_…`, `run_2_…`, `run_3_…` | i tre passaggi del test, nell'ordine in cui sono stati eseguiti il 23/09/2026 |
| `risultati/` | i confronti JSON, la tabella automatica e il log dell'ultimo passaggio |

## Come rifarlo

Servono Docker (o OrbStack), git, Python 3 con `pymarc` e qualche GB di spazio. Il primo avvio di Koha richiede 20–45 minuti.

```bash
bash setup_koha_ktd.sh            # clona ktd e Koha in ~/git se mancano, imposta UNIMARC, avvia e aspetta Koha
bash run_1_import_export.sh         # import dei 500 record, primo export, primo import delle anagrafiche
bash run_2_secondo_tentativo.sh     # export e import anagrafiche via stdin, inventario degli strumenti per i dati non catalografici
bash run_3_export_anagrafiche.sh    # export con errori visibili, secondo tentativo anagrafiche, export ufficiale
```

Poi il confronto:

```bash
python3 scripts/compare_fidelity.py marc data/biblio_originale.xml data/biblio_koha.xml \
  --manifest data/manifest_gruppi.json --out report/fedelta_biblio.json
```

Gli script scrivono log e file intermedi in `report/` e `data/*_koha.*`. Variabili utili: `KOHA_CONTAINER` (predefinito `kohadev-koha-1`), `KOHA_INSTANCE` (`kohadev`), `PROJECTS_DIR` (`~/git`).

**Nota onesta:** i tre script sono quelli usati davvero, compresi gli aggiustamenti fra un tentativo e l'altro (descritti nei commenti in testa a ciascuno). Non sono un'unica procedura ripulita.

## Risultati (Koha 26.06 UNIMARC, 23/09/2026)

| | Standard di scambio | Esito del giro |
|---|---|---|
| Catalogo, 500 record | sì (UNIMARC) | **10.611/10.611 valori descrittivi intatti**; identificativo originale (001) sopravvissuto **0/500**, riscritto dal sistema di arrivo |
| Anagrafiche, 60 utenti | no: schema del sistema di arrivo | **4/60** importate al primo tentativo; dopo aver adattato il sistema 60/60, ma legami di garanzia **0/17**, attributi locali alterati, colonna fuori schema persa senza avvisi; 16 "studenti" finiti nella categoria del personale per collisione di codici |
| Prestiti, relazioni, allegati, 245 righe | nessuno | **0 righe** trasferibili con gli strumenti standard: nessun import/export in blocco |

## Limiti

Un solo sistema di arrivo, un solo campione sintetico, un ambiente di test. Il file delle anagrafiche usa le convenzioni di un sistema di partenza ipotetico (tessera come chiave del garante, `;` come separatore degli attributi): è la situazione tipica di una migrazione, ma i numeri dipendono da quelle scelte. Nessun intervento diretto sul database per "far tornare" i numeri. Il campione non contiene legami fra record basati sull'identificativo: la loro rottura è dedotta dallo 0/500.

Non è una critica a Koha: per circolazione, relazioni e allegati non esiste un formato di interscambio, e la maggior parte dei sistemi si comporta allo stesso modo.
