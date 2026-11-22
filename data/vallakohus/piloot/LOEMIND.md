# Vallakohtute piloot (22.11.2026)

Rahvusarhiivi ühistranskribeerimine (ra.ee/vallakohtud, 228 077 protokolli, reavahetusteta, originaalortograafia,
isiku/koha märgendid) + Saaga pildid (VAU-sisselogimine; kasutaja Chrome-sessioonis 6 kaadrit, ainult testiks).
Raamat EAA.2779.1.4 Virtsu vallakohus 1889–1890, kaadrid 3–8 (laotused 4000×2836 → lehed a/b), 19 protokolli.

- `vk_piloot.py` lõikab + OCR (8081 kurrent-20261013); `vk_read2.py` joondab kaadri kaupa (aa_kant/klapi.kiri).
- Transkriptsioon tuleb `div.text_striped`-ist (`<p>` = lõik); esimene katse võttis kohtunike tabeli jäägid → vale.
- Tulemus: mudel eesti keelel ~20–25 % CER; read ≤0,35: 34 %, >0,60: 52 % (vorm, istungi päis, kohtunikud,
  allkirjad transkriptsioonis puudu/metaandmetes). Reapiiri vead ka väikese CER-iga („ise"/„ära").
- Järeldus: segu-GT praegu EI kõlba. Tee: Rahvusarhiivi Transkribuse GT (176 lk PAGE XML, „View only",
  mudel 48361) → treening → piloot uuesti. Litsents vallakohtute tekstidele/piltidele leidmata — küsida.
