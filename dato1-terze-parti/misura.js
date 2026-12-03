// Domini terzi caricati da una pagina, letti dalla Resource Timing API.
// Uso: apri il catalogo, gestisci il banner cookie, incolla questo snippet
// nella console del browser (F12) sulla home; poi esegui la ricerca e
// incollalo di nuovo sulla pagina dei risultati. Il conteggio finale è
// l'unione dei due elenchi.
(() => {
  const own = location.hostname;
  const hosts = {};
  for (const e of performance.getEntriesByType('resource')) {
    try {
      const h = new URL(e.name).hostname;
      if (h && h !== own) hosts[h] = (hosts[h] || 0) + 1;
    } catch (_) { /* URL non valido: ignora */ }
  }
  console.table(hosts);
  return Object.keys(hosts).sort();
})();
