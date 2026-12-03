#!/usr/bin/env bash
# Terza parte (23/09/2026): export bibliografico con errori visibili + secondo
# tentativo anagrafiche. Non reimporta i record bibliografici.
#   bash run_3_export_anagrafiche.sh
set -uo pipefail
cd "$(dirname "$0")"
LOG=report/run_log_3.txt
exec > >(tee "$LOG") 2>&1
INST="${KOHA_INSTANCE:-kohadev}"; C="${KOHA_CONTAINER:-kohadev-koha-1}"
kx()  { docker exec -i "$C" koha-shell "$INST" -c 'cd /kohadevbox/koha 2>/dev/null || cd /usr/share/koha; bash -s'; }
sql() { docker exec -i "$C" koha-mysql "$INST" -N -B -e "$1"; }
put() { docker exec -i "$C" sh -c "cat > '$2' && chmod a+r '$2'" < "$1"; }
echo "== $(date -Iseconds)"
read -r BMIN BMAX BN <<< "$(sql "SELECT MIN(biblionumber), MAX(biblionumber), COUNT(*) FROM biblio_metadata WHERE metadata LIKE '%KFT-sample%'")"
echo "campione: biblionumber $BMIN-$BMAX ($BN record)"

echo "== A. export_records.pl: aiuto e tentativo con errori visibili"
kx <<K 2>&1 | tail -80
perl misc/export_records.pl --help 2>&1 | grep -E -- '--(format|record-type|filename|starting|ending|dont_export_items)' 
D=\$(mktemp -d); echo "cartella di lavoro: \$D (utente \$(whoami))"
perl misc/export_records.pl --format=xml --record-type=bibs --starting_biblionumber=$BMIN --ending_biblionumber=$BMAX --filename=\$D/biblio_koha.xml; echo "exit=\$?"
ls -l \$D
cp \$D/biblio_koha.xml /tmp/kft_biblio_koha.xml 2>/dev/null && chmod a+r /tmp/kft_biblio_koha.xml
K
docker exec "$C" cat /tmp/kft_biblio_koha.xml > data/biblio_koha.xml 2>/dev/null
echo "record in data/biblio_koha.xml: $(grep -o '<record' data/biblio_koha.xml | wc -l)"

echo "== A2. Copia di riserva: record MARCXML così come salvati da Koha (biblio_metadata)"
sql "SELECT metadata FROM biblio_metadata WHERE biblionumber BETWEEN $BMIN AND $BMAX AND format='marcxml' ORDER BY biblionumber" \
 | python3 -c 'import sys,re
out=["<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<collection xmlns=\"http://www.loc.gov/MARC21/slim\">"]
for line in sys.stdin:
    x=line.rstrip("\n").encode().decode("unicode_escape").encode("latin-1").decode("utf-8")
    x=re.sub(r"<\?xml[^>]*\?>","",x); x=re.sub(r"</?collection[^>]*>","",x)
    out.append(x)
out.append("</collection>\n"); sys.stdout.write("\n".join(out))' > data/biblio_koha_dbmetadata.xml
echo "record in data/biblio_koha_dbmetadata.xml: $(grep -o '<record' data/biblio_koha_dbmetadata.xml | wc -l)"

echo "== B. Anagrafiche, secondo tentativo"
sql "INSERT IGNORE INTO categories (categorycode, description, enrolmentperiod, category_type) VALUES ('P','Pubblico (test KFT)',12,'A');"
echo "categorie usate dal campione e significato in Koha:"
sql "SELECT categorycode, category_type, description FROM categories WHERE categorycode IN ('A','J','P','S')"
REL=$(sql "SELECT value FROM systempreferences WHERE variable='borrowerRelationship'" | cut -d'|' -f1)
echo "borrowerRelationship -> uso '$REL' per i garanti"
sed "s/__REL__/$REL/" data/patrons_con_relazione.csv > /tmp/kft_patrons_rel.csv
put /tmp/kft_patrons_rel.csv /tmp/patrons_con_relazione.csv
kx <<'K' 2>&1 | tail -40
perl misc/import_patrons.pl --file /tmp/patrons_con_relazione.csv --matchpoint cardnumber --confirm --verbose; echo "exit=$?"
K
echo "utenti del campione in Koha: $(sql "SELECT COUNT(*) FROM borrowers WHERE cardnumber LIKE 'KFTU%'") / 60"
echo "attributi estesi: $(sql "SELECT COUNT(*) FROM borrower_attributes a JOIN borrowers b USING (borrowernumber) WHERE b.cardnumber LIKE 'KFTU%'") / 120"
echo "relazioni garante: $(sql "SELECT COUNT(*) FROM borrower_relationships r JOIN borrowers b ON b.borrowernumber=r.guarantee_id WHERE b.cardnumber LIKE 'KFTU%'")"

echo "== C. Export anagrafiche con lo strumento ufficiale (misc/export_borrowers.pl)"
kx <<'K' > report/patrons_koha_export_borrowers.csv 2> report/export_borrowers_stderr.txt
perl misc/export_borrowers.pl --show-header --separator ','
K
echo "exit/stderr:"; tail -5 report/export_borrowers_stderr.txt
head -1 report/patrons_koha_export_borrowers.csv | tr ',' '\n' | grep -nE 'cardnumber|guarantor|attribute|relationship|sms' || true
echo "righe KFTU nell'export: $(grep -c 'KFTU' report/patrons_koha_export_borrowers.csv)"

echo "== D. Dump DB anagrafiche (con garante e attributi)"
sql "SELECT b.cardnumber,b.surname,b.firstname,b.categorycode,b.branchcode,IFNULL(b.dateofbirth,''),IFNULL(b.address,''),IFNULL(b.city,''),IFNULL(b.zipcode,''),IFNULL(b.phone,''),IFNULL(b.email,''),
IFNULL((SELECT g.cardnumber FROM borrower_relationships r JOIN borrowers g ON g.borrowernumber=r.guarantor_id WHERE r.guarantee_id=b.borrowernumber LIMIT 1),''),
IFNULL((SELECT GROUP_CONCAT(CONCAT(a.code,':',a.attribute) ORDER BY a.code SEPARATOR ';') FROM borrower_attributes a WHERE a.borrowernumber=b.borrowernumber),''),''
FROM borrowers b WHERE b.cardnumber LIKE 'KFTU%' ORDER BY b.cardnumber" > report/patrons_koha_dbdump.tsv
wc -l report/patrons_koha_dbdump.tsv
echo "== FINE $(date -Iseconds)"
