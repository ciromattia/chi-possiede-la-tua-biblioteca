# Chi possiede la tua biblioteca digitale?

Dati, script e campioni del talk presentato a **Better Software 2026** (Milano, 11 dicembre 2026), traccia *Sovranità digitale*.

La tesi: la sovranità digitale di un servizio pubblico non si misura da dove stanno i server, ma da **quanto costa portare via i propri dati**. Le biblioteche sono il caso limite: hanno un mandato di conservazione che dura decenni e contratti che durano da tre a sei anni. Questo repository contiene le due misure del talk, perché chiunque possa rifarle.

| Cartella | Misura | Cosa serve per rifarla |
|---|---|---|
| [`dato1-terze-parti/`](dato1-terze-parti/) | Quanti soggetti esterni tocca una ricerca in sei cataloghi pubblici italiani, e dove hanno sede | Un browser e cinque minuti per catalogo |
| [`dato2-round-trip/`](dato2-round-trip/) | Cosa sopravvive a un giro export → import → export verso un sistema open source (Koha) | Docker, un'ora abbondante |

## In breve

- Una ricerca in un catalogo pubblico tocca **da 5 a 10 domini terzi**; **due connessioni su tre** finiscono fuori dall'Unione Europea (rimisura del 3 dicembre 2026).
- In 5 cataloghi su 6 il testo cercato arriva a un servizio di analytics di terzi.
- Nel giro verso Koha il **catalogo torna intatto** (100% dei valori descrittivi), ma **nessun record conserva il proprio identificativo**.
- Le anagrafiche entrano solo dopo aver adattato il sistema di arrivo, e perdono legami e attributi senza avvisi. Per prestiti, relazioni e allegati **non esiste un formato di scambio**.

## Dichiarazione

Chi ha condotto le misure è uno sviluppatore freelance che collabora con un'azienda produttrice di software per biblioteche. Per questo le misure usano solo **dati pubblici** (cataloghi consultabili da chiunque) o **dati sintetici** (campioni generati), nessun dato di enti o utenti reali, e nessun prodotto viene valutato o promosso. Le misure sono analisi di settore, non critiche ai gestori dei cataloghi o agli sviluppatori di Koha.

## Licenze

- Codice (`*.py`, `*.sh`, `*.js`): **GNU AGPL v3**, vedi `LICENSE`.
- Dati, campioni e documentazione (`*.csv`, `*.xml`, `*.mrc`, `*.json`, `*.md`): **CC BY-SA 4.0**, vedi `LICENSE-DATA.md`.

## Autore

Ciro Mattia Gonano · [LinkedIn](https://www.linkedin.com/in/ciromattiagonano/) · [GitHub](https://github.com/ciromattia/)
