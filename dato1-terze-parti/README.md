# Dato 1 — Terze parti dietro una ricerca in catalogo

**Domanda:** quanti soggetti esterni tocca una singola ricerca in un catalogo pubblico di biblioteca, prima di mostrare un risultato? E dove hanno sede?

## Metodo

Per ciascuno dei sei cataloghi:

1. aprire la home in un browser Chromium;
2. gestire il banner dei cookie come la maggior parte degli utenti, cioè accettando;
3. lanciare `misura.js` nella console degli strumenti per sviluppatori;
4. cercare **storia d'italia** dal campo di ricerca principale;
5. lanciare di nuovo `misura.js` sulla pagina dei risultati;
6. contare gli **hostname distinti** diversi da quello del catalogo, nell'unione dei due elenchi.

La sede è quella legale dell'organizzazione che controlla il dominio, non la posizione del server.

`query-agli-analytics.js`, lanciato sulla pagina dei risultati, mostra a quali servizi di analytics arriva l'indirizzo della pagina, che contiene il testo cercato.

## Risultati

| Catalogo | 18/09/2026 | 03/12/2026 | di cui extra-UE (03/12) |
|---|---|---|---|
| opac.provincia.brescia.it | 7 | 8 | 4 |
| opacnow.provincia.rovigo.it | 7 | 10 | 8 |
| www.bibliomo.it | 7 | 6 | 3 |
| opac.sbn.it | 11 | 10 | 9 |
| www.bibliotechediroma.it | 7 | 7 | 4 |
| opac.provincia.re.it | 5 | 5 | 3 |
| **Totale** | **44** (29 extra-UE) | **46** (31 extra-UE) | **67%** |

- Intervallo il 03/12: da 5 a 10 domini terzi per ricerca, media 7,7.
- Google compare in tutti e sei i cataloghi.
- In 5 cataloghi su 6 il testo cercato arriva a un servizio di analytics di terzi. Sul catalogo nazionale arriva anche a Google Analytics.

L'elenco completo dei domini è in `risultati-2026-09-18.csv` e `risultati-2026-12-03.csv`.

## Limiti

- Una misura per catalogo, una query, un momento: i numeri vanno letti come intervallo.
- Il profilo del browser conserva cache e consensi. Alcune risorse già in cache possono non comparire, quindi i conteggi sono un minimo.
- Non si vedono le chiamate da server a server, né cosa fanno i servizi con i dati che ricevono.
- Con "rifiuta" sul banner dei cookie alcuni domini, soprattutto di analytics, potrebbero non comparire.
