"""Kirja kaupa ühisjoondus (#576): sama kirja järjestikused lehed joondatakse KOOS Riegeri tekstiga,
nii et lehepiir ei saa nihkuda (joonda.py joondab lehe kaupa → „vahe"). Riegeri tekstist eemaldatakse
poognasignatuurid ja toimetaja lisandid; eemalduskoha rida saab lipu (käsitsi üle vaadata).
Väljund: {leht: {kiri, read: [(mudel, seg, cer, [lipud])]}}."""
import os, pickle, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from joonda import riegeri_tekst, joonda, lev, makronid, POOLITUS  # noqa: E402
from vastavus import kirjad  # noqa: E402

MARK = ''
TAU = 0.6

def puhas_tekst(k):
    """Riegeri tekst + eemalduskohtade positsioonid."""
    t = riegeri_tekst(k)
    t = re.sub(r'\s*RIEGER,\s*Klinger\.?\s*(?:[I1l]{1,2}\.?)?\s*\d*\s*', ' ' + MARK, t)  # poognasignatuur
    t = re.sub(r'\s*—\s*—\s*Von Morgensterns Hand[^:]*:', MARK, t)
    t = re.sub(r'\s*\bAdr\.:?', MARK, t)
    t = re.sub(r'\s*\[(?:M\.|von M\.|am Rande)[^\]]*\]', MARK, t)       # Morgensterni/äärelisandid
    t = re.sub(r'\s*\[[^\]]*statt[^\]]*\]', MARK, t)
    t = re.sub(r'\s*\[\?\]', MARK, t)
    t = re.sub(r'\[(\w{1,12})\]', MARK, t)                                 # toimetaja täiendus war[en]
    t = re.sub(r'\s*\(\?\)', MARK, t)
    t = re.sub(r' +', ' ', t)
    pos, out = [], []
    for c in t:
        if c == MARK: pos.append(len(out))
        else: out.append(c)
    return ''.join(out), pos

def ryhm(failid, kiri_i, rs, re_, datumi_pikkus):
    """failid: järjestikuste lehtede (kood, tee); joonda kõik korraga Riegeri aknasse."""
    R, eemaldused = puhas_tekst(kirjad[kiri_i])
    lehed = []
    for kood, f in failid:
        read = open(f, encoding='utf-8').read().split('\n')
        while read and not read[-1].strip(): read.pop()
        lehed.append((kood, read))
    koik = [r for _, rr in lehed for r in rr]
    P = '\n'.join(koik)
    alg = max(0, rs - 1500); lp = min(len(R), re_ + 1500)
    Rw = R[alg:lp]
    kaart, a0, a1 = joonda(P, Rw)
    piirid = [0]; pos = 0
    for rida in koik[:-1]:
        pos += len(rida); piirid.append(pos + 1); pos += 1
    lõiked = [kaart[x] for x in piirid] + [a1]
    lõiked[0] = a0
    for li in range(1, len(koik)):
        if koik[li - 1].rstrip()[-1:] in POOLITUS: continue
        b = lõiked[li]
        for d in (0, 1, -1, 2, -2, 3, -3, 4, -4):
            x = b + d
            if 0 < x <= len(Rw) and (x == len(Rw) or Rw[x - 1] == ' ' or Rw[x] == ' '):
                lõiked[li] = x; break
    tul, li = {}, 0
    for kood, read in lehed:
        rr = []
        for rida in read:
            a, b = lõiked[li], lõiked[li + 1]
            seg = Rw[a:b].strip()
            if rida.rstrip() and rida.rstrip()[-1] in POOLITUS and b < len(Rw) and Rw[b - 1:b].isalpha():
                seg += rida.rstrip()[-1]
            seg = makronid(rida, seg).replace('ſ', 's')
            cer = lev(rida.strip(), seg) / max(len(rida.strip()), 1)
            lipud = []
            if not seg: lipud.append('tühi')
            elif cer > TAU: lipud.append(f'CER {cer:.2f}')
            if alg + a < datumi_pikkus and seg: lipud.append('kuupäev (Riegeri normaliseeritud)')
            if re.search(r'\b[A-ZÄÖÜ]{4,}', seg): lipud.append('suurtähed')
            if any(alg + a <= p <= alg + b for p in eemaldused): lipud.append('Riegeri toimetaja lisand eemaldatud')
            if re.search(r'[\[\]]|\(\?\)|\.\s?\.\s?\.\s?\.', seg): lipud.append('Riegeri toimetajamärk')
            rr.append((rida, seg, cer, lipud))
            li += 1
        tul[kood] = rr
    return tul

if __name__ == '__main__':
    import glob
    from ehita_gt import datumi_pikkus
    vana = pickle.load(open(sys.argv[1], 'rb'))
    dp = datumi_pikkus(sys.argv[2])
    nr2i = {k['nr']: i for i, k in enumerate(kirjad)}
    failid = {}
    for f in glob.glob(os.path.join(sys.argv[3], '*', '*.txt')) + glob.glob(os.path.join(sys.argv[4], '*', '*.txt')):
        w = re.search(r'-(\w{6})-(\d{3})\.txt$', f)
        if w: failid[f'{w.group(1)}-{w.group(2)}'] = f
    teosed = set(sys.argv[6].split(','))
    koodid = sorted(x for x in vana if x[:6] in teosed)
    # rühmad: sama teos, sama kiri, järjestikune leheküljenumber
    ryhmad = []
    for x in koodid:
        g = ryhmad[-1] if ryhmad else None
        if g and g[-1][:6] == x[:6] and vana[g[-1]]['kiri'] == vana[x]['kiri'] and int(x[7:]) == int(g[-1][7:]) + 1:
            g.append(x)
        else: ryhmad.append([x])
    uus = {}
    for g in ryhmad:
        kiri = vana[g[0]]['kiri']
        rs = min(vana[x]['rs'] for x in g); re_ = max(vana[x]['re'] for x in g)
        t = ryhm([(x, failid[x]) for x in g], nr2i[kiri], rs, re_, dp.get(kiri, 0))
        for x, rr in t.items():
            uus[x] = dict(kiri=kiri, read=rr)
        print(kiri, g, [sum(1 for *_, l in t[x] if l) for x in g], flush=True)
    pickle.dump(uus, open(sys.argv[5], 'wb'))
