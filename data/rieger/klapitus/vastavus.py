"""VUTT Klingeri lehed ↔ Riegeri kirjad: lehepikkune aken kirja sees, märgi-5-grammide katvus."""
import json, re, sys, glob, os, unicodedata

def norm(t):
    t = re.sub(r'</?[a-z]+/?>', ' ', t)
    t = t.replace('ſ', 's')
    t = re.sub(r'[⸗¬=-]\s*\n\s*', '', t)
    t = unicodedata.normalize('NFKD', t.lower())
    t = ''.join(c for c in t if not unicodedata.combining(c))
    t = t.replace('ß', 'ss').replace('th', 't').replace('y', 'i').replace('ck', 'k')
    return re.sub(r'[^a-z]+', '', t)

N = 5
def grammid(t):
    return {t[i:i+N] for i in range(len(t) - N + 1)}

KIRJAD = os.environ.get('RIEGER_KIRJAD', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rieger_kirjad.json'))
kirjad = json.load(open(KIRJAD))
kT = [norm('\n'.join(k['read'])) for k in kirjad]

def parim(p):
    g = grammid(p); L = len(p); samm = max(L // 4, 20)
    tul = []
    for i, t in enumerate(kT):
        best = (0, 0)
        for a in range(0, max(len(t) - L, 0) + 1, samm):
            s = len(g & grammid(t[a:a + int(L * 1.3)])) / len(g)
            if s > best[0]: best = (s, a)
        tul.append((best[0], i, best[1]))
    tul.sort(reverse=True)
    return tul

if __name__ == '__main__':
    for f in sorted(glob.glob(os.path.join(sys.argv[1], '*', '*.txt'))):
        w = re.search(r'-(\w{6})-(\d{3})\.txt$', f)
        p = norm(open(f, encoding='utf-8').read())
        if len(p) < 60:
            print(f"{w.group(1)} {w.group(2)}  tühi/lühike ({len(p)})"); continue
        t = parim(p); (s1, i1, a1), (s2, _, _) = t[0], t[1]
        k = kirjad[i1]
        print(f"{w.group(1)} {w.group(2)}  {s1:.2f} {s2:.2f} {len(p):5d}  {k['nr']:<8} {k['an'][:12]:<12} @{a1/max(len(kT[i1]),1):.2f}  {(k['datum'] or '')[:28]}")
