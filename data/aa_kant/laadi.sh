#!/bin/bash
# AA X–XII (Briefwechsel) korpora.org-ist, 1 päring/s; jätkab pooleli jäänut (#858 jätk, AA klapitus)
cd ~/Dokumendid/LLM/qwen3.5/data/aa_kant/html
for v in 10 11 12; do
  vead=0
  for p in $(seq 1 700); do
    f=aa${v}_$(printf %03d $p).html
    [ -s $f ] && continue
    if curl -sf -A "Mozilla/5.0 (research; manuscript alignment)" "https://korpora.org/Kant/aa$v/$(printf %03d $p).html" -o $f; then vead=0
    else rm -f $f; vead=$((vead+1)); [ $vead -ge 3 ] && break; fi
    sleep 1
  done
  echo "aa$v valmis: $(ls aa${v}_* 2>/dev/null | wc -l) lk"
done
echo LAADIMINE_VALMIS
