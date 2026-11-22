"""gt/ylevaatus.tsv (rea kaupa) → gt/ylevaatus_lehed.tsv (lehe kaupa, põhjuse liik + link)."""
import collections
import csv

LIIGID = [("allkiri", "allkiri valesti loetud"), ("<m>", "ääremärkuste veerg"),
          ("<add>", "interlineaar AA-s puudub/ebakindel"), ("toimetaja", "AA taastatud tekst (kahjustus)"),
          ("AA-s puudub", "rida AA-s puudub"), ("sõnu vähem", "AA paigutab teisiti"),
          ("CER", "joondus/lugem lahkneb")]


def liik(lipp):
    return next((v for k, v in LIIGID if k in lipp), lipp)


r = list(csv.DictReader(open("gt/ylevaatus.tsv"), delimiter="\t"))
per = collections.defaultdict(list)
for x in r:
    per[int(x["leht"])].append(x)
c = collections.Counter()
with open("gt/ylevaatus_lehed.tsv", "w") as f:
    f.write("leht\taa\tpõhjused\tlipuridu\tlink\n")
    for nr, v in sorted(per.items()):
        p = sorted({liik(x["lipp"]) for x in v})
        c.update(p)
        f.write(f"{nr}\t{v[0]['aa']}\t{'; '.join(p)}\t{len(v)}\thttps://vutt.utlib.ut.ee/work/65fgpj/{nr}\n")
print(len(per), "lehte")
for k, n in c.most_common():
    print(f"  {n:3} {k}")
