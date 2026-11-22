"""Klapituse tulemusest (joondus.pkl) Kurrendi GT: väravat läbinud lehed → metadata.csv + holdout kirja kaupa.

Värav (#576): iga rea CER ≤ TAU, ükski Riegeri segment pole tühi, sama kirja järjestikuste
lehtede vahele jääb Riegerist üle ≤ VAHE märki. Leht läheb sisse tervikuna või üldse mitte.
Servaread (kuupäev, arhiivimärgid, „etc"-vormel) ei saa erandit — sellised lehed jäävad välja.
Riegeri kuupäevarida on normaliseeritud (S. PETERSB., punktuatsioon, vahel isegi kuupäev) → leht,
mille joondus hõlmab kuupäevarida, jääb välja (kasutaja otsus 11.10). Toimetaja nurksulud
([?, [lies …], [M.: …], [unleserl. …]) ei ole käsikirja tekst → leht välja.
"""
import csv, json, pickle, random, re, sys, os

TAU, VAHE, SEEME, HOLDOUT_OSA, MIN_READ = 0.6, 5, 3407, 0.2, 6
ALLIKAS = 'klinger_rieger'

def vahed(k):
    koodid = list(k); v = {}
    for a, b in zip(koodid, koodid[1:]):
        if a[:6] == b[:6] and k[a]['kiri'] == k[b]['kiri']:
            g = abs(k[b]['rs'] - k[a]['re']); v[a] = v.get(a, 0) + g; v[b] = v.get(b, 0) + g
    return v

def datumi_pikkus(kirjad_json):
    """Kirja nr → kuupäevarea pikkus Riegeri tekstis (0, kui rida ei ole tekstis)."""
    out = {}
    for kiri in json.load(open(kirjad_json)):
        d = kiri['datum']
        out[kiri['nr']] = len(d.strip()) + 1 if d and not d.startswith('(') else 0
    return out

def main(pkl, kirjad_json, valja):
    k = pickle.load(open(pkl, 'rb')); v = vahed(k); dp = datumi_pikkus(kirjad_json)
    ok = [x for x, d in k.items()
          if max(c for *_, c in d['read']) <= TAU
          and all(r.strip() for _, r, _ in d['read'])
          and v.get(x, 0) <= VAHE
          and d['rs'] >= dp.get(d['kiri'], 0)
          and not any(ch in r for _, r, _ in d['read'] for ch in '[]')
          # aadresslehed/killud: issue #576 järgi ainult käsitsi (Valmis), mitte klapitusest
          and len(d['read']) >= MIN_READ
          # Riegeri kapiteelkirjas kuupäevarida võib olla ka kirja lõpus (S. PETERS 9 Jann: 1820.)
          and not any(re.search(r'\b[A-ZÄÖÜ]{4,}', r) for _, r, _ in d['read'])]
    # duplikaadid: 1816. a üksikkirjade teosed (ADA 10062/78xx) on sama skaneering mis köide
    # t9zd42 (10062/7822) → sama Riegeri lõik (mudelitekst võib käivituste vahel veidi erineda);
    # jäta üks koopia, eelista köidet. Duplikaat = sama kiri ja lõigu algus ±20 märki.
    uniq = []
    for x in sorted(ok, key=lambda x: (not x.startswith('t9zd42'), x)):
        topelt = next((y for y in uniq if k[y]['kiri'] == k[x]['kiri'] and abs(k[y]['rs'] - k[x]['rs']) <= 20), None)
        if topelt:
            print(f'duplikaat: {x} = {topelt}'); continue
        uniq.append(x)
    ok = sorted(uniq)
    # holdout kirja kaupa (sama kirja lehed ei leki treeningusse)
    kirjad = sorted({k[x]['kiri'] for x in ok})
    rnd = random.Random(SEEME); rnd.shuffle(kirjad)
    holdout, n = set(), 0
    for kiri in kirjad:
        if n >= len(ok) * HOLDOUT_OSA: break
        holdout.add(kiri); n += sum(1 for x in ok if k[x]['kiri'] == kiri)
    os.makedirs(valja, exist_ok=True)
    with open(os.path.join(valja, 'metadata.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['failinimi', 'transkriptsioon', 'allikas'])
        for x in ok:
            w.writerow([f'images/klinger_{x}.jpg', '\n'.join(r for _, r, _ in k[x]['read']), ALLIKAS])
    with open(os.path.join(valja, 'holdout.txt'), 'w', encoding='utf-8') as f:
        f.write(f'# Klingeri eval (#576): kirja kaupa, seemne {SEEME}, ~{HOLDOUT_OSA:.0%}; kirjad {sorted(holdout)}\n')
        f.write('# GT on automaatklapitus — enne eval-ina kasutamist VUTT-is käsitsi üle vaadata\n')
        for x in ok:
            if k[x]['kiri'] in holdout: f.write(f'klinger_{x}.jpg\n')
    with open(os.path.join(valja, 'lehed.tsv'), 'w', encoding='utf-8') as f:
        f.write('leht\tkiri\tread\tmax_cer\tkesk_cer\tholdout\n')
        for x in ok:
            c = [c for *_, c in k[x]['read']]
            f.write(f"{x}\t{k[x]['kiri']}\t{len(c)}\t{max(c):.2f}\t{sum(c)/len(c):.2f}\t{int(k[x]['kiri'] in holdout)}\n")
    print(f'{len(ok)} lehte ({sum(len(k[x]["read"]) for x in ok)} rida), holdout {n} lk kirjadest {sorted(holdout)}')
    return ok

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3])
