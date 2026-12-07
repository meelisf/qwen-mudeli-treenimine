# Kurrendi GT stiilijuhend (elav dokument, alates 24.11.2026)

**Eesmärk (kasutaja 24.11):** võimalikult puhas treeningmaterjal, mis vastab meie vajadustele ja stiilile.
Iga treeninguring toob välja uusi ebajärjekindlusi. Need kirjutatakse SIIA reeglina (mitte SEIS-i
lõikudesse), et järgmise ringi ehitaja rakendaks need KÕIGILE allikatele korraga.

Reegel kehtib siis, kui (1) ehitajad/teisendus teevad selle ja (2) `KURRENT_INSTRUCTION_*` ütleb sama.
Hindamine (`eval_kurrent.py`) loeb samaväärseks ainult selle, mida treening-GT veel ühtselt ei kanna.

## Kehtivad reeglid (v7)

| Nähtus | Kuju | Kus tehakse | Alates |
|---|---|---|---|
| Poolitus rea lõpus | `¬` (sõna tähe järel `-`/`=`/`⸗` → `¬`) | ehitajad, `kurrendi_kuju`, `ra_et_gt` | v4 |
| Pikk s | `s` (mitte `ſ`) | ehitajad; eval `ſ`→`s` | v4 (06.10) |
| Lühendusmärk | makron U+0304 (mitte tilde) | `lyhend_makron.makroniks`; eval sama | v4 (ADR 0062) |
| Veeris | `<m>…</m>` iga rida eraldi, peremehe sees esimese allpool / samal kõrgusel oleva rea ees; kõrvuti veerud plokkidena | v6 `build_kurrent_v6`, `ra_et_gt` | v5/v6 |
| Lõigunumber veerisveerus (`§ 20`) | `<m>` oma lõigu ees | `ra_et_gt` (ainult ra_et) | v7 |
| Interlineaarne lisandus | `<add>…</add>` lisamiskohas | v6 reegel, `ra_et_gt` | v5 (ADR 0067) |
| Lehenumber | `<fw>N</fw>` esimese reana (spreadil parema lehe oma oma lehe alguses) | `build_kurrent_v7.fw_kuju`, ra_et geomeetriast | v7 (ADR 0070) |
| Allkirjaristid | `+++` tavareana oma kohal (mitte `<m>`) | `ra_et_gt` | v7 |
| Tabelid | välja (konventsioon ootel, VUTT #871) | `ra_et_gt` jt | v7 |
| Masinkiri | välja | `ra_et_gt` | v7 |

## Järgmine ring (v8) — ühtlustada

**Teostus (07.12.2026):** kõik reeglid elavad ÜHES moodulis `scripts/kurrent_kuju.py` (testid
`scripts/test_kurrent_kuju.py`): `yhtlusta` (kõigile ridadele, ka v7 baasile: ſ → s, rea lõpu täitekriips → —,
HTML-olemid, rea lõpu tühik), `u_kaar` (ainult u-kaart märkivad allikad), `toimetaja_valja` (editsiooniallikad),
`vutt_kurrendiks` (VUTT-i eksport), `fw_kuju` (lehenumber). Uus reegel → sinna + test, mitte ehitajasse.
**Juhis jääb v8-s `KURRENT_INSTRUCTION_V7`** (otsus 07.12, tähtaeg): täitekriipsust juhis ei räägi → vastuolu ei ole;
juhise lause lisada alles koos järgmise juhisemuutusega (teenus + reocr + eval korraga).

1. **Rea lõpu täitekriips** (kirjutaja tõmbas rea lõppu kriipsu, eraldi märk sõna järel): v7 GT-s segamini —
   ra_et `-` 462 / `_` 3 / `–` 2; v6 jt `–` 802 / `-` 274 / `—` 99 / `_` 50 / `=` 25; Klinger `—` 25; Kantiana `-` 24.
   **Otsus (kasutaja 24.11): `—`** (kasutaja ühtlustas ra_et holdouti VUTT-is `—`-ks). Teisendus kõigis allikates
   ehitusel (`yhtlusta`, v8). Mõõdetud v7 peal 07.12: 1 669 rida / 1 100 lehte (dta_kosmos 401, xix_read_1850_99 221,
   ra_et 193 …). NB: ka rea lõpu **mõttekriips** („Die Eisenbahn –") saab `—` — tahtlik, eristada pildita ei saa.
   `eval_kurrent.taitekriips` loeb `- – — _ = ~` rea lõpus endiselt samaväärseks (vanad mudelid).
2. **Kõik VUTT-i Valmis käsikirjalehed** üldise allikana `vutt_kasikiri` (vt SEIS §3.4m p 5a).
3. **ra_et holdout VUTT-ist** (kogu `rahvusarhiiv-gt`, töökollektsioon `ws_66glk8`; üliõpilane parandab, Valmis
   → GT; vastavus `data/ra_et_v7/vutt_olek.json`). Üliõpilase/kasutaja leitud tavad → siia tabelisse.
4. **u-kaar** (kurrendi u kohal olev kaar, eristab u-d n-ist): meie GT-s ei märgita (v7-s `ū` ~36×, need on lühendid).
   READ Bozen märgib `ū` (9 632×) → ehitusel `ū` → `u`; teised makronid (lühendusmärgid) jäävad. Sama kontroll iga uue
   allika juures (DTA/Transkribuse GT võib u-kaart märkida ka `ŭ`/`ü`-na).
5. **Toimetaja märkused GT-s** (eScriptoriumi/editsiooni allikad, nt SBB Frauen* im Fokus, Fanny): nurksulgudes dateeringud `[ca. 1900]`, parandused `[korrigiert aus: …]`, `[überschrieben mit: …]`, `[durchgestrichen: …]`, ebakindlus `[?]`, `[1 Wort unleserlich]`, täiendused `Protector[in]`, läbikriipsutus U+0336. Lehel neid EI ole → treening-GT-sse ei tohi minna. Reegel: ülekirjutus → jääb lõplik tekst; läbikriipsutatud ja parandatud vana kuju välja; täiendus/dateering/ebakindlus välja; kui rida ei saa kindlalt puhastada → leht välja. Lehel päriselt olevad nurksulud (harv) jäävad. Ka HTML-olemid (`&#x27;`) lahti.
6. ra_et GT sõnavead (`data/ra_et_v7/sonavead.tsv`, ~0,07 % sõnadest): jäävad sisse (kasutaja 24.11), aga kui
   VUTT-i kontroll näitab süstemaatilist viga („jelle" → „selle"), parandada ehitusel nimekirjaga.
