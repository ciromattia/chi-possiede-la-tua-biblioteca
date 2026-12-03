// Sulla pagina dei risultati: mostra a quali servizi di analytics è stato
// inviato l'indirizzo della pagina (che contiene il testo cercato).
// Matomo usa il parametro "url", Google Analytics il parametro "dl".
performance.getEntriesByType('resource')
  .filter(e => /matomo\.php|\/collect/.test(e.name))
  .map(e => {
    const u = new URL(e.name);
    return u.hostname + ' -> ' + (u.searchParams.get('url') || u.searchParams.get('dl') || '(inviato in POST, non visibile qui)');
  });
