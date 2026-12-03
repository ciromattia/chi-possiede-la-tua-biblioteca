#!/usr/bin/env bash
# Seconda parte del round trip (23/09/2026): riprende dopo l'import bibliografico
# già riuscito, SENZA reimportare i 500 record. Correzioni rispetto alla prima
# versione: i comandi Koha vengono passati via stdin (koha-shell perdeva le
# virgolette) e i file entrano/escono dal container via pipe invece di docker cp.
#   bash run_2_secondo_tentativo.sh
set -uo pipefail
cd "$(dirname "$0")"
mkdir -p report
LOG=report/run_log_2.txt
exec > >(tee "$LOG") 2>&1
INST="${KOHA_INSTANCE:-kohadev}"
C="${KOHA_CONTAINER:-kohadev-koha-1}"
echo "== $(date -Iseconds) container=$C istanza=$INST"

# esegue uno script bash (da stdin) come utente dell'istanza, con l'ambiente Koha
kx()  { docker exec -i "$C" koha-shell "$INST" -c 'cd /kohadevbox/koha 2>/dev/null || cd /usr/share/koha; bash -s'; }
sql() { docker exec -i "$C" koha-mysql "$INST" -N -B -e "$1"; }
put() { docker exec -i "$C" sh -c "cat > '$2' && chmod a+r '$2'" < "$1" && docker exec "$C" ls -l "$2"; }

echo "== 1. Versione Koha"
kx <<'K'
perl -MKoha -e 'print "Koha ", Koha::version(), "\n"'
K

echo "== 2. Record del campione già importati"
read -r BMIN BMAX BN <<< "$(sql "SELECT MIN(biblionumber), MAX(biblionumber), COUNT(*) FROM biblio_metadata WHERE metadata LIKE '%KFT-sample%'")"
echo "biblionumber da $BMIN a $BMAX, $BN record"
[ "${BN:-0}" -gt 0 ] || { echo "Nessun record del campione trovato: fermo."; exit 1; }

echo "== 3. Export bibliografico (export_records, su stdout)"
T0=$(date +%s)
kx > data/biblio_koha.xml <<K
perl misc/export_records.pl --format=xml --record-type=bibs --starting_biblionumber=$BMIN --ending_biblionumber=$BMAX
K
echo "durata export: $(( $(date +%s) - T0 )) s"
ls -l data/biblio_koha.xml
echo "record nel file esportato: $(grep -o '<record' data/biblio_koha.xml | wc -l)"

echo "== 4. Anagrafiche: preparazione minima del sistema di arrivo"
sql "INSERT IGNORE INTO branches (branchcode, branchname) VALUES ('SEDE1','Sede di test KFT');
INSERT IGNORE INTO categories (categorycode, description, enrolmentperiod, category_type) VALUES ('A','Adulti (test KFT)',12,'A');
INSERT IGNORE INTO borrower_attribute_types (code, description) VALUES ('CONSENSO_NEWSLETTER','Consenso newsletter (test)'),('TESSERA_REGIONALE','Tessera regionale (test)');
UPDATE systempreferences SET value='1' WHERE variable='ExtendedPatronAttributes';"
sql "SELECT 'sede',branchcode FROM branches WHERE branchcode='SEDE1' UNION ALL SELECT 'categoria',categorycode FROM categories WHERE categorycode='A' UNION ALL SELECT 'attributo',code FROM borrower_attribute_types WHERE code IN ('CONSENSO_NEWSLETTER','TESSERA_REGIONALE')"

echo "== 5. Import anagrafiche (misc/import_patrons.pl)"
put data/patrons_originale.csv /tmp/patrons_originale.csv
kx <<'K' 2>&1 | tail -60
perl misc/import_patrons.pl --help 2>&1 | head -40
echo "---- import ----"
perl misc/import_patrons.pl --file /tmp/patrons_originale.csv --matchpoint cardnumber --confirm --verbose
K
echo "utenti creati: $(sql "SELECT COUNT(*) FROM borrowers WHERE cardnumber LIKE 'KFTU%'") / 60"
echo "attributi estesi salvati: $(sql "SELECT COUNT(*) FROM borrower_attributes a JOIN borrowers b USING (borrowernumber) WHERE b.cardnumber LIKE 'KFTU%'") / 120"

echo "== 6. 'Export' anagrafiche: dump dal DB (Koha non ha un export con lo schema dell'import)"
sql "SELECT b.cardnumber,b.surname,b.firstname,b.categorycode,b.branchcode,IFNULL(b.dateofbirth,''),IFNULL(b.address,''),IFNULL(b.city,''),IFNULL(b.zipcode,''),IFNULL(b.phone,''),IFNULL(b.email,''),'',
IFNULL((SELECT GROUP_CONCAT(CONCAT(a.code,':',a.attribute) ORDER BY a.code SEPARATOR ';') FROM borrower_attributes a WHERE a.borrowernumber=b.borrowernumber),''),''
FROM borrowers b WHERE b.cardnumber LIKE 'KFTU%' ORDER BY b.cardnumber" > report/patrons_koha_dbdump.tsv
wc -l report/patrons_koha_dbdump.tsv

echo "== 7. Circolazione / relazioni / allegati: strumenti disponibili"
kx <<'K'
echo "-- script in misc/ con import/export/prestiti/allegati nel nome:"
find misc -name '*.pl' | grep -iE 'import|export|issue|circ|checkout|relat|attach|upload' | sort
echo "-- strumenti web in tools/ con import/export/upload/stage nel nome:"
ls tools/*.pl | grep -iE 'import|export|upload|stage' | sort
echo "-- endpoint REST che creano prestiti o storico (POST):"
grep -lE '^\s*post:' api/v1/swagger/paths/*.yaml 2>/dev/null | xargs -r grep -lE 'checkout|upload|biblio' | sort
K

echo "== FINE $(date -Iseconds)"
