"""Klingeri lehe v4 read ↔ Riegeri kirja tekst: poolglobaalne märgijoondus, read lõigatakse Riegerist välja."""
import json, re, sys, glob, os, unicodedata

ALL = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ALL)
from vastavus import norm, parim, kirjad, kT  # noqa: E402

def vrd(c):
    """Üks-ühele võrdlusvorm (indeksid säilivad)."""
    if c in '\n\t': return ' '
    if c == 'ſ': return 's'
    d = unicodedata.normalize('NFKD', c.lower())
    d = ''.join(x for x in d if not unicodedata.combining(x)) or c
    d = d[0]
    return {'y': 'i', 'ÿ': 'i'}.get(d, d)

def riegeri_tekst(k):
    """Kirja keha üheks jooneks: poolitused liidetud, allmärkuse tärnid ja kursiivitägid maha."""
    read = list(k['read'])
    if k['datum'] and not k['datum'].startswith('('):
        read = [k['datum']] + read
    t = ''
    for r in read:
        r = re.sub(r'</?i>', '', r).rstrip()
        r = re.sub(r'\[eingeflickt:\s*([^\]]*)\]?', r'\1', r, flags=re.I)
        r = re.sub(r'(?<=\S)\*+', '', r)
        if t.endswith('⸗') or (t.endswith('-') and r.lstrip()[:1].islower()):
            t = t[:-1] + r.lstrip()
        else: t = (t + ' ' + r.strip()) if t else r.strip()
    # toimetaja märkused: [lies …], (Mst. …), tühjad sulud
    t = re.sub(r'\s*\[lies [^\]\s,.]*\]?', '', t)
    t = re.sub(r'\s*\(Mst\.[^)]*\)\.?', '', t)
    return re.sub(r' +', ' ', t)

def joonda(P, R):
    """Poolglobaalne: P tervikuna, R otsad vabad. Tagastab P-indeks → R-indeks (vahe korral järgmine R)."""
    p = [vrd(c) for c in P]; r = [vrd(c) for c in R]
    n, m = len(p), len(r)
    eel = [0] * (m + 1)
    tb = [bytearray(m + 1) for _ in range(n + 1)]  # 0 diag, 1 üles (P lisand), 2 vasak (R lisand)
    for i in range(1, n + 1):
        cur = [i] + [0] * m; tb[i][0] = 1; pi = p[i - 1]; tbi = tb[i]
        for j in range(1, m + 1):
            d = eel[j - 1] + (pi != r[j - 1]); u = eel[j] + 1; l = cur[j - 1] + 1
            if d <= u and d <= l: cur[j] = d
            elif u <= l: cur[j] = u; tbi[j] = 1
            else: cur[j] = l; tbi[j] = 2
        eel = cur
    j = min(range(m + 1), key=lambda x: eel[x]); lopp = j
    i = n; kaart = [0] * (n + 1); kaart[n] = j
    while i > 0:
        t = tb[i][j]
        if t == 0: i -= 1; j -= 1
        elif t == 1: i -= 1
        else: j -= 1; continue
        kaart[i] = j
    kaart[0] = j
    return kaart, j, lopp

def lev(a, b):
    a = [vrd(c) for c in a]; b = [vrd(c) for c in b]
    eel = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for jj, y in enumerate(b, 1):
            cur.append(min(eel[jj] + 1, cur[-1] + 1, eel[jj - 1] + (x != y)))
        eel = cur
    return eel[-1]

POOLITUS = '-=‗⸗¬'

def makronid(mudel, seg):
    """Rieger laiendab nn/mm-makroni; ADR 0062 järgi jääb käsikirja makron alles."""
    asendus = {}
    for t in re.findall(r'\S*[a-zäöüß]\u0304\S*', mudel):
        laiend = re.sub(r'([a-zäöüß])\u0304', r'\1\1', t)
        asendus[laiend.strip('.,;:!?()')] = t.strip('.,;:!?()')
    for laiend, t in asendus.items():
        seg = re.sub(r'(?<!\w)' + re.escape(laiend) + r'(?!\w)', t, seg)
    return seg

def leht(f, k_i, a1):
    read = [x for x in open(f, encoding='utf-8').read().split('\n')]
    while read and not read[-1].strip(): read.pop()
    P = '\n'.join(read)
    R = riegeri_tekst(kirjad[k_i])
    # aken: vastavuse nihe on normaliseeritud tekstis → ligikaudne; võtame laia varu
    suhe = len(R) / max(len(kT[k_i]), 1)
    alg = max(0, int(a1 * suhe) - 1200); lp = min(len(R), int((a1 + len(norm(P)) * 1.3) * suhe) + 1200)
    kaart, rs, re_ = joonda(P, R[alg:lp])
    piirid = [0]; pos = 0
    for rida in read[:-1]:
        pos += len(rida); piirid.append(pos + 1); pos += 1
    piirid.append(len(P))
    # reapiirid R-is; ilma poolituseta rea lõige nihkub lähima tühikuni (±4)
    lõiked = [kaart[x] for x in piirid[:-1]] + [re_]
    for li in range(1, len(read)):
        if read[li - 1].rstrip()[-1:] in POOLITUS: continue
        b = lõiked[li]; Rw = R[alg:lp]
        for d in (0, 1, -1, 2, -2, 3, -3, 4, -4):
            x = b + d
            if 0 < x <= len(Rw) and (x == len(Rw) or Rw[x - 1] == ' ' or Rw[x] == ' '):
                lõiked[li] = x; break
    tul = []
    for li, rida in enumerate(read):
        a = lõiked[li]; b = lõiked[li + 1]
        seg = R[alg + a: alg + b].strip()
        # mudelirea lõpu poolitusmärk: kui Riegeris lõige kukub sõna sisse, kanna märk üle
        if rida.rstrip() and rida.rstrip()[-1] in POOLITUS and alg + b < len(R) and R[alg + b - 1:alg + b].isalpha():
            seg += rida.rstrip()[-1]
        seg = makronid(rida, seg)
        cer = lev(rida.strip(), seg) / max(len(rida.strip()), 1)
        tul.append((rida, seg.replace('ſ', 's'), cer))
    return tul, alg + rs, alg + re_, len(R)

if __name__ == '__main__':
    import pickle
    valik = sys.argv[3:] if len(sys.argv) > 3 else None
    koik = {}
    for f in sorted(glob.glob(os.path.join(sys.argv[1], '*', '*.txt'))):
        w = re.search(r'-(\w{6})-(\d{3})\.txt$', f); kood = f"{w.group(1)}-{w.group(2)}"
        if valik and kood not in valik: continue
        p = norm(open(f, encoding='utf-8').read())
        if len(p) < 60: continue
        t = parim(p); s1, i1, a1 = t[0]
        if s1 < 0.4: continue
        tul, rs, re_, rl = leht(f, i1, a1)
        koik[kood] = dict(kiri=kirjad[i1]['nr'], s1=s1, rs=rs, re=re_, rl=rl, read=tul)
        cers = [c for _, _, c in tul]
        print(f"{kood} {kirjad[i1]['nr']:<8} R[{rs}:{re_}]/{rl}  read {len(tul):2d}  max {max(cers):.2f}  kesk {sum(cers)/len(cers):.2f}", flush=True)
    pickle.dump(koik, open(sys.argv[2], 'wb'))
