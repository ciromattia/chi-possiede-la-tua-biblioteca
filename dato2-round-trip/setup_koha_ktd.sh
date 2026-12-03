#!/usr/bin/env bash
# Prepara un'istanza Koha di test (koha-testing-docker, flavour UNIMARC) su cui
# eseguire il round trip. Non importa dati: lo fanno gli script run_*.sh.
#   bash setup_koha_ktd.sh
# Variabili: PROJECTS_DIR (default ~/git), KOHA_CONTAINER (kohadev-koha-1), KOHA_INSTANCE (kohadev),
#            READY_TIMEOUT in secondi (default 2700 = 45 min, il primo avvio è lento).
set -uo pipefail
cd "$(dirname "$0")"
DATA="data"
mkdir -p report
LOG=report/setup_log.txt
exec > >(tee "$LOG") 2>&1
PROJECTS_DIR="${PROJECTS_DIR:-$HOME/git}"
export KTD_HOME="${KTD_HOME:-$PROJECTS_DIR/koha-testing-docker}"
export SYNC_REPO="${SYNC_REPO:-$PROJECTS_DIR/koha}"
export LOCAL_USER_ID="${LOCAL_USER_ID:-$(id -u)}"
export PATH="$PATH:$KTD_HOME/bin"
INST="${KOHA_INSTANCE:-kohadev}"; C="${KOHA_CONTAINER:-kohadev-koha-1}"; TMAX="${READY_TIMEOUT:-2700}"
kx()  { docker exec -i "$C" koha-shell "$INST" -c 'cd /kohadevbox/koha 2>/dev/null || cd /usr/share/koha; bash -s'; }
sql() { docker exec -i "$C" koha-mysql "$INST" -N -B -e "$1" 2>/dev/null; }
put() { docker exec -i "$C" sh -c "cat > '$2' && chmod a+r '$2'" < "$1"; }
die() { echo "ERRORE: $*"; exit 1; }

echo "== $(date -Iseconds) — setup Koha di test"
docker info >/dev/null 2>&1 || die "Docker/OrbStack non attivo"
for f in biblio_originale.xml patrons_originale.csv; do
  [ -f "$DATA/$f" ] || die "manca $DATA/$f"; done

echo "== 1. Sorgenti (koha-testing-docker e Koha)"
mkdir -p "$PROJECTS_DIR"
[ -d "$KTD_HOME/.git" ] || git clone https://gitlab.com/koha-community/koha-testing-docker.git "$KTD_HOME" || die "clone ktd fallito"
[ -d "$SYNC_REPO/.git" ] || git clone --branch main --single-branch --depth 1 https://git.koha-community.org/Koha-community/Koha.git "$SYNC_REPO" || die "clone Koha fallito"
echo "ktd:  $(git -C "$KTD_HOME" log -1 --format='%h %cs')"
echo "Koha: $(git -C "$SYNC_REPO" log -1 --format='%h %cs')"

echo "== 2. Configurazione .env (flavour UNIMARC)"
cd "$KTD_HOME"
[ -f .env ] || cp env/defaults.env .env
if grep -qiE '^[#[:space:]]*[A-Z_]*MARC_?FLAVOU?R[A-Z_]*=' .env; then
  cp .env .env.bak; perl -i -pe 's/^[#\s]*([A-Z_]*MARC_?FLAVOU?R[A-Z_]*)=.*/$1=unimarc/i' .env
else
  echo 'KOHA_MARC_FLAVOUR=unimarc' >> .env
fi
grep -iE 'MARC_?FLAVOU?R' .env
cd - >/dev/null

echo "== 3. Avvio container (ktd up -d)"
if docker ps --format '{{.Names}}' | grep -qx "$C"; then
  echo "container $C già attivo: lo riuso"
else
  ktd down >/dev/null 2>&1 || true
  ktd up -d || die "ktd up fallito"
fi

echo "== 4. Attesa che Koha sia pronto (max $((TMAX/60)) min)"
T0=$(date +%s)
until [ "$(sql "SELECT COUNT(*) FROM systempreferences WHERE variable='marcflavour'")" = "1" ] \
      && curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/ 2>/dev/null | grep -qE '^(200|302)$'; do
  [ $(( $(date +%s) - T0 )) -gt "$TMAX" ] && die "Koha non pronto dopo $TMAX s (log: ktd --logs)"
  printf '.'; sleep 20
done
echo; echo "pronto in $(( $(date +%s) - T0 )) s"
kx <<'K'
perl -MKoha -e 'print "Koha ", Koha::version(), "\n"'
K
FLAVOUR=$(sql "SELECT value FROM systempreferences WHERE variable='marcflavour'")
echo "marcflavour=$FLAVOUR"
[ "$FLAVOUR" = "UNIMARC" ] || die "flavour $FLAVOUR invece di UNIMARC: controlla la variabile nel file $KTD_HOME/.env, poi 'ktd down' e rilancia"

echo "== FINE $(date -Iseconds) — ora: bash run_1_import_export.sh"
