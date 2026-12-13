"""Kurrendi GT ühine teisendus (v8, 07.12.2026; SEIS §3.4n, reeglid docs/gt-stiil.md).

Üks koht kõigile kurrendi-ehitajatele — enne v8 oli `kurrendi_kuju` kolmes ehitajas eraldi
(aa_kant, vasar, rieger/klapitus) ja `fw_kuju` build_kurrent_v7-s; koopiad hakkasid triivima.

Kaks kihti:
  * ALLIKAPÕHINE (ehitaja kutsub, kui allikas seda vajab):
      vutt_kurrendiks(t)  — VUTT-i eksport → kurrendi kuju (clean_markup, ⸗/= → ¬, <catch> maha)
      u_kaar(t)           — u-kaar (ū/ŭ) → u; AINULT allikad, mis u-kaart märgivad (READ Bozen),
                            sest meie GT-s on ū lühendusmärk (makron), mitte u-kaar
      toimetaja_valja(t)  — editsiooni lisandused välja (Frauen*, Fanny …); None = leht välja
  * ÜHINE (build_kurrent_v8 rakendab KÕIGILE ridadele, ka v7 baasile):
      yhtlusta(t)         — ſ → s, rea lõpu täitekriips → —, HTML-olemid lahti, rea lõpu tühik maha
      fw_kuju(t)          — lehenumber → <fw> (v7 reegel, muutmata)
      poolitus(t)         — v9: tähe järel rea lõpu -/=/⸗ → ¬ tingimusteta, nagu gt-stiil (välisülevaatus
                            13.12: v7 pärandis 7431 lehte allika tavaga, nt bergskollegium_rel 16 185 „-")

Juhis (KURRENT_INSTRUCTION_V7) jääb v8-s samaks: täitekriipsust ta ei räägi, seega ei ole vastuolu.

Testid: `venv/bin/python scripts/test_kurrent_kuju.py`.
"""
import re

from convert_marginalia import clean_markup


# --- allikapõhine -----------------------------------------------------------------------------

def vutt_kurrendiks(t):
    """VUTT → kurrendi GT: clean_markup teeb ¬ → - (trükipoole reegel) — ¬ kaitstakse;
    rea lõpu ⸗/= → ¬ (KURRENT_INSTRUCTION p 3, nagu build_kurrent_v5); <catch> maha, <fw> jääb (v7 juhis p 8)."""
    t = clean_markup(t.replace("¬", "")).replace("", "¬")
    t = re.sub(r"[⸗=]$", "¬", t, flags=re.M)
    return re.sub(r"</?catch>", "", t)


_U_KAAR = re.compile("ū|ŭ|ū|ŭ|Ū|Ŭ|Ū|Ŭ")


def u_kaar(t):
    """u-kaar (u kohal olev kaar, eristab u-d n-ist) → u. gt-stiil.md p 4: meie GT seda ei märgi."""
    return _U_KAAR.sub(lambda m: "U" if m.group(0)[0] in "ŪŬU" else "u", t)


# Editsiooni lisandused, mida lehel EI ole (gt-stiil.md p 5)
_TOIM_VALJA = re.compile(
    r"\[(?:ca\.|um|nach|vor)?\s*\d{3,4}[^\]]{0,20}\]"                 # dateering [ca. 1900]
    r"|\[(?:korrigiert|verbessert|gebessert) aus:[^\]]*\]"             # vana kuju välja
    r"|\[durchgestrichen:[^\]]*\]"
    r"|\[\?\]"
    r"|\[\d+ (?:Wort|Wörter|Zeichen|Buchstaben?)[^\]]*\]"              # [1 Wort unleserlich]
    r"|\[(?:unleserlich|unles\.)\]")
_TOIM_YLE = re.compile(r"\S*\[überschrieben mit:\s*([^\]]*)\]")       # ülekirjutus → lõplik tekst
_TOIM_TAIENDUS = re.compile(r"(\w)\[(\w{1,6})\]")                     # Protector[in] → Protector
_LABI = re.compile("\\S*[\u0336\u0338]\\S*\\s?")                         # läbikriipsutatud sõna välja (U+0336, U+0338)
_ALLAJOON = re.compile("[\u0332\u0333\u035f]")                          # allajoonimine: lehel on, meie GT ei märgi


def toimetaja_valja(t):
    """Toimetaja märkused välja. → puhastatud tekst või None, kui leht tuleb välja jätta
    (alles jääb nurksulg, mida ei oska kindlalt liigitada — lehel päriselt olevad sulud on harvad).
    Ka kombineerivad märgid: allajoonimine maha (sõna jääb), läbikriipsutatud sõna välja."""
    t = _ALLAJOON.sub("", t)
    t = _TOIM_YLE.sub(lambda m: m.group(1).strip(), t)
    t = _TOIM_VALJA.sub("", t)
    t = _TOIM_TAIENDUS.sub(r"\1", t)
    t = _LABI.sub("", t)
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = "\n".join(l.strip() for l in t.split("\n"))
    t = re.sub(r"\n{2,}", "\n", t).strip("\n")
    if "[" in t or "]" in t:
        return None
    return t


# --- ühine (kõigile ridadele) -----------------------------------------------------------------

# Sama definitsioon mis eval_kurrent.TAITEKRIIPS: eraldi märk (rea alguses või tühiku järel) rea lõpus.
# Sõna tähe külge kirjutatud - / = / ⸗ on poolitus (¬), mitte täitekriips — seda see EI puuduta.
TAITEKRIIPS = re.compile(r"(^|\s)[_—–\-=~]+[ \t]*$", re.M)
_OLEM = re.compile(r"&(#x[0-9a-fA-F]+|#\d+|amp|lt|gt|quot|apos);")
_OLEMID = {"amp": "&", "lt": "<", "gt": ">", "quot": '"', "apos": "'"}


def _olem(m):
    k = m.group(1)
    if k.startswith("#x"):
        return chr(int(k[2:], 16))
    if k.startswith("#"):
        return chr(int(k[1:]))
    return _OLEMID[k]


def yhtlusta(t):
    """v8 ühtlustus kõigile allikatele (gt-stiil.md): ſ → s; rea lõpu täitekriips → — (p 1, kasutaja 24.11);
    HTML-olemid lahti (ainult numbrilised + 5 XML-i oma — „&c." ja muud nimed jäävad puutumata);
    rea lõpu tühik maha. Märgendeid (<m>, <add>, <fw>) ei puuduta."""
    t = _OLEM.sub(_olem, t)
    t = t.replace("ſ", "s")
    t = re.sub(r"[ \t]+$", "", t, flags=re.M)
    return TAITEKRIIPS.sub(lambda m: m.group(1) + "—", t)


# --- poolitus (v9, 13.12.2026; gt-stiil.md: poolitus rea lõpus = ¬) -------------------------------

# Tähe järel rea lõpus -, = või ⸗, võimalik sulgev </m> / </add> järel.
_POOL = re.compile(r"(?<=[^\W\d_])[-=⸗]((?:</(?:m|add)>)*)$", re.M)
_ALGUS = re.compile(r"^(?:\s|<[^>]+>)*")


def _liik(rida):
    r = rida.lstrip()
    return "m" if r.startswith("<m>") else ("fw" if r.startswith("<fw>") else "p")


def poolitus(t):
    """Rea lõpu poolitus tähe järel → ¬, TINGIMUSTETA (gt-stiil; nii on ehitatud kõik ¬-allikad: ka
    suurtähelise jätkuga liitsõna „Kosten¬ / Verschlag", „Brüder¬ / Kirche" ja lehe viimane rida).
    → (uus tekst, Counter jätkurea liigi järgi — aruandeks: väike / suur / muu / puudu).

    Jätkurida = järgmine SAMA liiki rida (<m> → <m>; põhirida → põhirida, veeris ja <fw> vahelt vahele)."""
    from collections import Counter
    L = t.split("\n"); st = Counter()
    for i, l in enumerate(L):
        m = _POOL.search(l)
        if not m:
            continue
        liik = _liik(l)
        j = next((k for k in range(i + 1, len(L)) if _liik(L[k]) == liik), None)
        jatk = L[j][_ALGUS.match(L[j]).end():] if j is not None else ""
        st["puudu" if j is None else "väike" if jatk[:1].islower() else "suur" if jatk[:1].isupper() else "muu"] += 1
        L[i] = l[:m.start()] + "¬" + m.group(1)
    return "\n".join(L), st


# --- lehenumber (v7 reegel, toodud build_kurrent_v7-st muutmata) ---------------------------------

FW_NR = re.compile(r"[-–—\s]*(\d{1,4})[.,]?[-–—\s]*")


def _nr(rida):
    """Ainult numbrist koosneva rea (ka <m>-is) number; aastaarv 1600–1999 ei ole lehenumber."""
    m = FW_NR.fullmatch(re.sub(r"</?m>", "", rida.strip()))
    if not m or (len(m.group(1)) == 4 and 1600 <= int(m.group(1)) <= 1999):
        return None
    return int(m.group(1))


def fw_kuju(t):
    """Lehenumber → <fw>…</fw> (tekstipõhine, geomeetriat v6-s enam ei ole). → (uus tekst, teisendatud ridu).

    Lehe esimene numbririda (esimesel real või teisel, kui esimene on <m>) on lehenumber, v.a kui hiljem on
    ka N+1 JA N+2 eraldi real — siis on see lõigu-/tunnistajanumber (aaeb, hanse: „33 / 34 / 35"; v6-s 32 lk).
    Spread (kaks lehekülge pildil, bergskollegium 430 … 431): parema lehe N+1 täpselt üks kord → samuti <fw>.
    Mõõdetud 24.11 (v6 + VUTT-allikad): fw 1 750, + spreadi parem 1 233, nummerdus 32. Pildivalim 16 lehest
    14 õiged; teadaolev viga: üksik tunnistaja-/lõigunumber lehe alguses (aaeb „10"), kui järgmisi samal lehel pole."""
    if "<fw>" in t:
        return t, 0
    L = t.split("\n")
    k = None
    for i, l in enumerate(L[:2]):
        if _nr(l) is not None:
            k = i; break
        if not l.strip().startswith("<m>"):
            break
    if k is None:
        return t, 0
    n = _nr(L[k]); rest = [_nr(l) for l in L[k + 1:]]
    if n + 1 in rest and n + 2 in rest:
        return t, 0
    sihid = [k] + ([k + 1 + rest.index(n + 1)] if rest.count(n + 1) == 1 else [])
    for i in sihid:
        L[i] = f"<fw>{re.sub(r'</?m>', '', L[i]).strip()}</fw>"
    if k:                                    # juhise järgi lehe esimeseks reaks (eespool olnud <m> järele)
        L.insert(0, L.pop(k))
    return "\n".join(L), len(sihid)
