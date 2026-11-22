"""Riegeri Briefbuchi OCR → kirjade loend (nr, adressaat, kuupäevarida, keha, lehed)."""
import json, re, sys, glob, os

KIRI = re.compile(r'^([CLXVI]+)\.\s+An\s+(.+?)\.?\s*$')

def lehed(kaust):
    for f in sorted(glob.glob(os.path.join(kaust, 'briefbuch-*.txt'))):
        nr = int(re.search(r'(\d+)\.txt$', f).group(1))
        yield nr, open(f, encoding='utf-8').read().splitlines()

def parsi(kaust):
    kirjad, praegu = [], None
    for nr, read in lehed(kaust):
        markus = False  # allmärkuseplokk kestab lehe lõpuni
        for i, rida in enumerate(read):
            s = rida.strip()
            # lehe päis: paljas leheküljenumber esimestel ridadel
            if i < 2 and re.fullmatch(r'\d{1,3}', s):
                continue
            m = KIRI.match(s)
            if m:
                praegu = {'nr': m.group(1), 'an': m.group(2), 'datum': None,
                          'lehed': [nr], 'read': [], 'markused': []}
                kirjad.append(praegu)
                continue
            if praegu is None:
                continue
            if nr not in praegu['lehed']:
                praegu['lehed'].append(nr)
            if praegu['datum'] is None and s:
                praegu['datum'] = s
                continue
            if markus or re.match(r'^\*+\s', s):
                markus = True
                praegu['markused'].append(s)
            else:
                praegu['read'].append(rida)
    return kirjad

if __name__ == '__main__':
    k = parsi(sys.argv[1])
    json.dump(k, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
    m = [x for x in k if 'Morgen' in x['an']]
    print(len(k), 'kirja,', len(m), 'Morgensternile')
    for x in m: print(x['nr'], x['lehed'], x['datum'])
