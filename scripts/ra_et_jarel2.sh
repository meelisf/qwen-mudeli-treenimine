#!/bin/bash
# ra_et lõplik ehitus (24.11): 1. käik (tühikud + lugemid) → kontroll + puuduvad read → jata juurde → 2. käik
# → kontroll (vahemälust) → kokkuvõte → topelt → märgendid → v7 kuiv.
set -e
cd ~/Dokumendid/LLM/qwen3.5
A=data/ra_et_v7a; V=data/ra_et_v7; OCR=data/ra_et_ocr   # mudelilugemite vahemälu (võti = kärpe nimi)
KV="enne1870:30,1870-1899:20,1900-1917:10,1918-1940:5,1941+:3,?:5"
for d in $A $V; do test ! -e $d || { echo "$d on olemas"; exit 1; }; done
cp -v data/ra_et_jata_alus.tsv data/ra_et_jata.tsv
ehita() { nice -n 10 venv/bin/python -I scripts/ra_et_gt.py data/raw_xml/ra_et_complete/Estonian.parquet --valja $1 \
  --holdout-dok 5 --lehti-ajastu "$KV" --jata data/ra_et_jata.tsv; }
kontroll() { nice -n 10 ~/.venvs/vutt-bench/bin/python scripts/ra_et_kontroll.py $1 $OCR 2>&1 | grep -v "^[0-9]*/[0-9]* "; }
echo "== 1. käik"; ehita $A; kontroll $A
python3 scripts/ra_et_puudu.py $A $OCR
# jata = alus (käsitsi + varasemad kontrollid; KÄSITSI lisandused SINNA) + selle käigu leiud — ei kuhju
cp -v data/ra_et_jata_alus.tsv data/ra_et_jata.tsv
tail -n +2 $A/jata.tsv >> data/ra_et_jata.tsv
tail -n +2 $A/puudu_jata.tsv >> data/ra_et_jata.tsv
echo "jata kokku $(tail -n +2 data/ra_et_jata.tsv | wc -l)"
echo "== 2. käik"; ehita $V; kontroll $V
python3 scripts/ra_et_puudu.py $V $OCR
python3 scripts/ra_et_puudu_html.py $V $OCR
python3 scripts/ra_et_kokkuvote.py $V --kontroll $V/kontroll.tsv --ocr $OCR
nice ~/.venvs/vutt-bench/bin/python scripts/ra_et_topelt.py $V
python3 - <<P
import csv; csv.field_size_limit(10**9)
R=list(csv.DictReader(open("$V/metadata.csv")))
for t in ("<m>","<add>","<fw>"): print(t, sum(r["transkriptsioon"].count(t) for r in R))
P
python3 scripts/build_kurrent_v7.py --kuiv --lisa $V
rm -r -- $A   # 1. käik oli ainult tühikute/lugemite jaoks
echo AHEL2_VALMIS
