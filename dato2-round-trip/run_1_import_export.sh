#!/usr/bin/env bash
# Round trip Koha per il Dato 2 (CFP Better Software 2026).
# Da lanciare nel terminale, con il container ktd già avviato:
#   cd "<questa cartella>" && bash run_1_import_export.sh
# Usa solo dati sintetici di data/. Non cancella nulla nel database Koha:
# aggiunge 500 record, 60 utenti di test, una sede (SEDE1), una categoria (A)
# e due tipi di attributo esteso. Tutto l'output finisce in report/run_log.txt.
set -uo pipefail
cd "$(dirname "$0")"
mkdir -p report
LOG=report/run_log.txt
exec > >(tee "$LOG") 2>&1
INST="${KOHA_INSTANCE:-kohadev}"

C="${KOHA_CONTAINER:-$(docker ps --format '{{.Names}}' | grep -E '(^|[-_])koha([-_]1)?$' | head -1)}"
if [ -z "$C" ]; then echo "Container Koha non trovato. docker ps:"; docker ps --format '{{.Names}}'; echo "Rilancia con KOHA_CONTAINER=<nome> bash $0"; exit 1; fi
echo "== $(date -Iseconds) container=$C istanza=$INST"

kx()  { docker exec -i "$C" bash -lc "koha-shell $INST -c \"cd /kohadevbox/koha 2>/dev/null || cd /usr/share/koha; $1\""; }
sql() { docker exec -i "$C" koha-mysql "$INST" -N -B -e "$1"; }

echo "== 1. Ambiente"
kx "perl -MKoha -e 'print Koha::version(), qq{\n}'" || true
FLAVOUR=$(sql "SELECT value FROM systempreferences WHERE variable='marcflavour'")
echo "marcflavour=$FLAVOUR"
echo "mappatura biblio.biblionumber nel framework di default:"
sql "SELECT tagfield, tagsubfield FROM marc_subfield_structure WHERE kohafield='biblio.biblionumber' AND frameworkcode=''"
if [ "$FLAVOUR" != "UNIMARC" ]; then
  echo "ATTENZIONE: il flavour non è UNIMARC. Il test ha senso solo in UNIMARC."
  read -r -p "Continuo comunque? [s/N] " a; [ "$a" = "s" ] || exit 1
fi
MAXB=$(sql "SELECT IFNULL(MAX(biblionumber),0) FROM biblio")
echo "biblionumber massimo prima dell'import: $MAXB"

echo "== 2. Copia file nel container"
for f in biblio_originale.xml patrons_originale.csv; do docker cp "data/$f" "$C:/tmp/$f"; done
docker exec "$C" chmod a+r /tmp/biblio_originale.xml /tmp/patrons_originale.csv

echo "== 3. Import bibliografico (bulkmarcimport)"
T0=$(date +%s)
kx "perl misc/migration_tools/bulkmarcimport.pl -b --file /tmp/biblio_originale.xml -m=MARCXML --commit=100 -v" 2>&1 | tail -40
echo "durata import: $(( $(date +%s) - T0 )) s"
NB=$(sql "SELECT COUNT(*) FROM biblio WHERE biblionumber > $MAXB")
echo "record effettivamente creati: $NB / 500"

echo "== 4. Export bibliografico (export_records)"
T0=$(date +%s)
kx "perl misc/export_records.pl --format=xml --record-type=bibs --starting_biblionumber=$((MAXB+1)) --filename=/tmp/biblio_koha.xml"
echo "durata export: $(( $(date +%s) - T0 )) s"
docker cp "$C:/tmp/biblio_koha.xml" data/biblio_koha.xml && ls -l data/biblio_koha.xml

echo "== 5. Anagrafiche: preparazione minima del sistema di arrivo"
sql "INSERT IGNORE INTO branches (branchcode, branchname) VALUES ('SEDE1','Sede di test KFT');
INSERT IGNORE INTO categories (categorycode, description, enrolmentperiod, category_type) VALUES ('A','Adulti (test KFT)',12,'A');
INSERT IGNORE INTO borrower_attribute_types (code, description) VALUES ('CONSENSO_NEWSLETTER','Consenso newsletter (test)'),('TESSERA_REGIONALE','Tessera regionale (test)');
UPDATE systempreferences SET value='1' WHERE variable='ExtendedPatronAttributes';"
echo "== 5b. Import anagrafiche (misc/import_patrons.pl)"
kx "perl misc/import_patrons.pl --file /tmp/patrons_originale.csv --matchpoint cardnumber --confirm --verbose" 2>&1 | tail -40
echo "utenti creati: $(sql "SELECT COUNT(*) FROM borrowers WHERE cardnumber LIKE 'KFTU%'") / 60"

echo "== 5c. 'Export' anagrafiche: Koha non ha un export CLI con lo schema dell'import -> dump dal DB (documentato come tale)"
sql "SELECT b.cardnumber,b.surname,b.firstname,b.categorycode,b.branchcode,IFNULL(b.dateofbirth,''),IFNULL(b.address,''),IFNULL(b.city,''),IFNULL(b.zipcode,''),IFNULL(b.phone,''),IFNULL(b.email,''),'',
IFNULL((SELECT GROUP_CONCAT(CONCAT(a.code,':',a.attribute) ORDER BY a.code SEPARATOR ';') FROM borrower_attributes a WHERE a.borrowernumber=b.borrowernumber),''),''
FROM borrowers b WHERE b.cardnumber LIKE 'KFTU%' ORDER BY b.cardnumber" > report/patrons_koha_dbdump.tsv
wc -l report/patrons_koha_dbdump.tsv

echo "== 6. Circolazione / relazioni / allegati: cosa offre Koha"
kx "ls misc misc/migration_tools misc/cronjobs 2>/dev/null | grep -iE 'import|export|issue|circ|checkout|old_issues|relat|attach|upload' | sort -u"
kx "ls tools/*.pl | grep -iE 'import|export|upload|stage'" || true
echo "endpoint REST pertinenti:"
docker exec -i "$C" bash -lc "grep -hoE '\"/(checkouts|biblios|items|patrons|holds|uploads)[^\"]*\"' /kohadevbox/koha/api/v1/swagger/swagger.yaml /kohadevbox/koha/api/v1/swagger/paths/*.yaml 2>/dev/null | sort -u | head -60" || true

echo "== FINE $(date -Iseconds). Output: data/biblio_koha.xml, report/patrons_koha_dbdump.tsv, $LOG"
