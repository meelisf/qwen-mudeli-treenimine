# Kas VUTT-i käsikirjamudel vajab suuremat baasmudelit?

**Diskussioonimärge · 14.12.2026 · Qwen3.5-9B ja Qwen3.8-27B**

**Soovitus v9 jaoks on jätkata Qwen3.5-9B ja LoRA r=64-ga ning võrrelda seda väikestes pilootides r=128 ja Qwen3.8-27B-ga.** Praegused tulemused toetavad 9B kasutamist igapäevaseks lehekülgede transkribeerimiseks. Mudeli suuruse ega adapteri rank’i optimumi pole veel mõõdetud. Trükimudeli suurendamiseks on praegu vähe põhjust.

**Otsus (kasutaja, 14.12):** võtta 9B-st välja nii palju kui võimalik ja minna suuremale mudelile üle alles siis, kui on
selge, et treeningmaterjali lisamine enam võitu ei too. Põhjused: 9B on kiirem, kaks 9B mudelit mahuvad LOSSis kõrvuti
(27B korral tuleks mudeleid vahetada) ja treening on odavam. Eelistus on ühtlasem ja korrektsem GT (v9 ühtlustused), mitte
suurem baasmudel. Adapteri (rank'i) katse jääb samuti tulevikku: usaldusväärne vastus nõuab täistreeningut, piloot ei
piisa (vt jaotis 7, p 3).

Kõige huvitavam küsimus on, kas 27B oskab kontrollitud näidiste abil tundmatu kirjutajaga paremini kohaneda ja sihtlehte näidislehest usaldusväärsemalt eristada. See võib õigustada suurema mudeli kasutamist ka siis, kui tavalise lehekülje lugemisel jääb võit väikeseks.

## 1. Mida mudeli suurusega juurde saame?

Qweni ametlikud konfiguratsioonid näitavad, et kõigi kolme mudeli visuaalse enkooderi põhiosa on samade mõõtmetega.

| Parameeter | [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B/blob/main/config.json) | [Qwen3.5-27B](https://huggingface.co/Qwen/Qwen3.5-27B/blob/main/config.json) | [Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B/blob/main/config.json) |
|---|---:|---:|---:|
| Visuaalse enkooderi kihid | 27 | 27 | 27 |
| Peidetud kihi mõõde | 1152 | 1152 | 1152 |
| Vahekihi mõõde | 4304 | 4304 | 4304 |
| Tähelepanupead | 16 | 16 | 16 |
| Pildilaigu külg pikslites | 16 | 16 | 16 |
| Ruumilise ühendamise tegur | 2 | 2 | 2 |
| Visuaalse väljundi mõõde | 4096 | 5120 | 5120 |

Parameetreid lisandub peamiselt keelemudeli poolel. Visuaalse enkooderi võrdsed mõõtmed ei näita, kas kaalud, eeltreening ja tegelik tähekujude eristusvõime on samad. Uuema põlvkonna mudel võib pilti paremini tõlgendada. Selle ulatus vajab mõõtmist ajaloolistel käsikirjadel.

| Ülesanne | Millist eelist tasub 27B puhul kontrollida? |
|---|---|
| Rasked tähekujud ja pleekinud tint | Suurema mudeli eelis on teadmata. Mõõta samu visuaalselt raskeid kohti. |
| Ladina ja ajalooline saksa keel | Kas lausekontekst aitab lugeda ebaselgeid sõnu? |
| Ajalooline eesti kirjaviis ja mitmekeelsed lehed | Kas mudel säilitab kirjaviisi ning tunneb ära keelevahetused? |
| Veerised, interlineaarid ja pikk tekst | Kas lugemisjärjekord, märgendite asukohad ja kõik read säilivad? |
| Näidispilt koos parandatud tekstiga | Kas väheneb näidise kopeerimine ja paraneb uue käekirja lugemine? |

Diplomaatilise transkriptsiooni puhul võib tugevam keelemudel ka eksida just seal, kus ta oskab teksti hästi ennustada. Näiteks kui pildil seisab „Academiæ Gustauianæ Dorpattensis”, on ladusam „Academiæ Gustavianæ Dorpatensis” ikkagi vale lugem. See on illustratsioon. Katses tuleb kontrollida haruldasi isiku- ja kohanimesid, murdevorme, lühendeid, kirjutaja eksimusi, arve ja kuupäevi.

## 2. Kas 9B võimekus on ammendunud?

[Projekti seis, §3.4n](SEIS.md) ja [v8 ülevaatus](kurrent-v8-ulevaatus-20261213.md) näitavad, et sama baasmudel suutis uue treeningmaterjali lisamisel veel märgatavalt paraneda.

| Allikas | V7 CER | V8 CER |
|---|---:|---:|
| READ Bozen | 14,5% | 5,4% |
| Bergskollegium, relationer | 7,5% | 3,0% |
| FONDUE | 8,0% | 5,1% |
| Fanny | 6,6% | 4,1% |
| Herrnhut, v8 testivalim | 3,6% | 2,3% |
| Trükilehed käsikirjamudelis | 8,9% | 0,7% |

Tabelis on lehtede keskmine märgenditeta täheveamäär (CER). Kogu 363 lehe valimi mediaan paranes 3,50%-lt 2,58%-le. Varasema 270 lehe mediaan püsis peaaegu samal tasemel. Sama suurusega eraldi trükimudeli varasem 0,8% tulemus oma väikesel testivalimil näitab, et lehepõhine lahendus suudab trükki väga täpselt lugeda. Käsikirjade raskusastet sellest tuletada ei saa.

Mudeli mahupiiri kahtlus tugevneks, kui uue materjali õppimine põhjustaks järjekindlat vana materjali unustamist, keeled hakkaksid üksteist segama või täpsus sõltumatutel kirjutajatel enam ei paraneks ka kvaliteetsete lisanäidete ja suurema adapteri korral. Praegu on andmete katvus ja treeningu mõju mudeli suurusest veel eristamata.

## 3. Kas muuta kõigepealt LoRA rank’i?

Baasmudeli suurus ja peenhäälestamisel muudetavate adapterite maht on eri küsimused. Suurem rank annab adapterile rohkem vabadust. Pärast adapteri ühendamist 9B baasmudeliga jäävad lõpliku mudeli mõõtmed samaks. See teeb rank’i võrdluse LOSSis teenindamise seisukohalt atraktiivseks.

| Piloot | Baasmudel | Visuaalse osa r | Keelemudeli r | Uurimisküsimus |
|---|---|---:|---:|---|
| A | Qwen3.5-9B | 64 | 64 | Senine võrdlusalus |
| B | Qwen3.5-9B | 128 | 128 | Kas suurem adapter aitab? |
| C | Qwen3.5-9B | 128 | 64 | Kas eelis tuleb visuaalse osa kohandamisest? |
| D | Qwen3.8-27B | 64 | 64 | Kas suurem ja uuem mudel õigustab lisakulu? |

Esimeses voorus piisab A-st, B-st ja D-st. C on jätkukatse. [Praegune treenimiskood](../scripts/train_kurrent.py) kasutab ühist rank’i, seega vajab C eraldi seadistust. Hoida alpha ja rank’i suhe võrreldav ning logida treenitavate parameetrite arv. Varem katsetatud mergeri lisamine muutis treenitavate moodulite valikut, seega jääb rank’i küsimus avatuks. 3.12 pilootides (2500 lk, `docs/arhiiv/piloodid-abc-20261203.md`) oli mergeriga variant halvem (KOKKU 18,7 % vs v7 retsepti 12,6 %, rohkem tsükleid); see on põhjus, miks C on ainult jätkukatse.

## 4. Võrdluskatse

1. **Baasmudelite eelkatse.** Valida 100–150 lehekülge eri kirjutajatelt. Kaasata 17. sajandi ladina tekstid, rootsi ja saksa kurrent, ajalooline eesti keel, Kantiana, pleekinud kiri ning veeriste ja parandustega lehed. Võrrelda kolme tabelis nimetatud Qweni mudelit enne VUTT-i peenhäälestust. Qwen3.5-27B aitab eristada suuruse ja põlvkonna mõju. Eelkatse üksi ei otsusta, milline mudel pärast treeningut võidab.
2. **Peenhäälestuse piloodid.** Kasutada sama 2500–4000 lehekülje valimit, sama juhist, pildieelarvet ja ühtlustatud GT-d. Hoida testdokumendid treeningust väljas. Kui D edestab A-d, kontrollida vajaduse korral ka peenhäälestatud Qwen3.5-27B-d. Muidu jäävad suuruse ja põlvkonna mõjud omavahel seotuks.
3. **Kontekstikatse.** Võrrelda igal mudelil samu sihtlehti ilma näiteta, sama kirjutaja kinnitatud näitega ja teise käe näitega. Eristada kontrollitud kirjutajat sama dokumendi naaberlehest. Mõõta eraldi juhtumeid, kus väljund sarnaneb näidisega rohkem kui sihtlehega. Vt [kontekstipõhise õppimise arutelu](kontekstipohine-oppimine-20261214.md) ja [ICL-katse skripti](../scripts/konteksti_icl.py).
4. **Tootmiskatse.** Võrrelda esmalt sama kvantimistasemega mudeleid ja seejärel LOSSis reaalselt teenindatavaid variante. Nii saab eristada kvantimise mõju. Mõõta ka aega lehe kohta, GPU tipumälu, läbilaset, kasutatavat konteksti ning käsitsi parandamise aega.

Raporteerida korpuse CER, lehekülgede mediaan, tulemused kirjutajate ja keelte kaupa ning samadel lehtedel toimunud muutus. Näidata eraldi puuduvaid lõike, kordusi, näidise kopeerimist, kirjaviisi põhjendamatut muutmist ja märgendite asukoha vigu. Kõik ebaõnnestunud lehed peavad jääma põhitulemusse.

## 5. Teenindamine LOSSis

Ühel 32 GB RTX 5090-l töötavad praegu koos trüki- ja käsikirjamudel. [SEIS §3.4m](SEIS.md) annab 27B jaoks esialgse hinnangu, [masina parameetrid](masina-parameetrid.md) kirjeldavad kohalikku keskkonda.

| Konfiguratsioon | Praktiline hinnang enne uut mõõtmist |
|---|---|
| 9B Q8 + 9B Q8 | Praegune toimiv lahendus |
| 27B Q8 + 9B Q8 | Mõlema täielik GPU-le paigutamine ületab mälueelarve |
| 27B Q4 + 9B Q6 või Q8 | Vajab koos trükimudeliga mälutesti, eriti pikkade päringute korral |
| 27B Q8 eraldi | Konteksti ja paralleelsuse jaoks võib jääda vähe ruumi |
| 27B bf16 | Kaalud üksi ei mahu täielikult 32 GB GPU-le |

Arvestada tuleb ka visuaalse enkooderi, KV-vahemälu ja paralleelsete päringutega. Projekti varasem hinnang ligikaudu kolmekordsele lugemisajale ja treeningukulule on planeerimise lähtekoht. Qwen3.8-27B tegelik kiirus ja kulu tuleb mõõta. Eriti oluline on kontrollida, kas näidisleht ja terve sihtleht mahuvad korraga konteksti.

## 6. Millal tasub üle minna?

Allolev on aruteluks pakutud otsustusnäide eeldusel, et 9B CER on samal sõltumatul valimil 5,0%. Need pole mõõdetud tulemused ega universaalsed läved.

| 27B CER | Esialgne valik |
|---|---|
| 4,8% | Jätkata 9B-ga |
| 4,5% | Pigem jätkata 9B-ga |
| 4,0% | Kaaluda 27B kasutamist rasketel lehtedel |
| 3,5% | Tugev põhjus hinnata üleminekut |
| 3,0% | Väga tugev põhjus hinnata üleminekut |

Otsuses kaalub terve lõigu kadumine või vale nime lisandumine rohkem kui üksik kirjavahemärgiviga. Lõplik kriteerium on kasutaja parandustöö vähenemine vastuvõetava teeninduskulu juures.

Kui kasu koondub rasketele lehtedele, võiks 9B jääda igapäevaseks mudeliks. Kvaliteedikontrollis või kasutaja poolt märgitud lehed saaks lugeda eraldi voorus 27B-ga. Lugemite lahknevused võiks esitada kontrollimiseks koos algpildiga. Nii ei pea mõlemat käsikirjamudelit kogu aeg GPU-l hoidma.

## 7. Täiendused (ülevaatus 14.12)

1. **27B piloot on tehniliselt odav.** Konfid on kontrollitud (14.12): Qwen3.8-27B (august 2026, Apache-2.0) on sama
   arhitektuuritüübiga (`qwen3_5`, `Qwen3_5ForConditionalGeneration`) mis meie 9B; tekstiosa mõõtmed on samad mis
   Qwen3.5-27B-l (5120, 64 kihti). Treeningskript ja llama.cpp GGUF-teisendus peaksid töötama koodimuudatusteta; kontrollida
   transformersi versiooni (3.8 konfis `5.8.0.dev0`, 3.5-l `4.57.0.dev0`). 3.12 piloodid (2500 lk) võtsid 9B-ga ~3 h,
   27B-ga oleks ~9–10 h — Rocketi tööde ajalimiit (2 päeva) ei sega.
2. **Müra on valimis, mitte inferentsis.** Evali korratavus (SEIS §3.4o): korpuse CER kõigub jooksude vahel ~0,04 pp.
   Suurem määramatus tuleb lehtede ja kirjutajate valikust — 100–150 lehe valimil peab võrdlus olema paariline (samad
   lehed) koos bootstrap-usaldusvahemikuga, muidu jäävad jaotise 6 piirid (4,8 / 4,5 %) müra sisse.
3. **Piloodi järjestus ei pruugi kehtida täismahus.** Väike valim mõõdab suhtelist erinevust, aga suurem mudel või
   adapter võib lisaandmetest rohkem (või vähem) võita. Võitja tuleb kinnitada täistreeninguga.
4. **Keelemudeli „ladusus" on juba 9B-s nähtav.** Konteksti katsel (fin_kohtud, Ahvenanmaa) kirjutas v8 „twåtusen",
   „twenne", „hwilka", kuigi pildil ja GT-s on v. Mudel surub peale tuttavamat kirjaviisi. Mõõta eraldi veaklassina
   (kirjaviisi normaliseerimine) — 27B-s võib see tugevneda.
5. **Andmed enne mudelit.** Rank- ja 27B-piloodid teha v9 (ühtlustatud) andmetel, muidu segunevad GT ebaühtlus ja mudeli
   maht.
6. **Treenimata baasmudelite eelkatse (jaotis 4, p 1) annab vähe.** Väljundi vorm (märgendus, ſ, ¬, poolitus) erineb ja
   võrrelda saab ainult tugevalt normaliseeritud CER-iga; Inklingi test (21.11) näitas, et treenimata alusmudelid on
   kurrendis kõlbmatud. Jätta ära või teha väga väikesena.
7. **Kahetasandiline teenindus** (9B igapäevane, 27B rasketele lehtedele) on praktilisim kasutusviis, kui 27B kunagi
   võidab. VUTT-i taas-OCR valib praegu mudeli teose tüübi järgi (`print`/`hand`, `server/routers/reocr.py`); 27B vajaks
   kolmandat mudeliliiki ja eraldi teenust LOSSis (mitte samaaegselt GPU-l kahe 9B-ga).

**Lahtine küsimus.** Kas 27B suurim lisaväärtus on täpsem esmane transkriptsioon või oskus kasutada kontrollitud näiteid ja lahendada keerulisi kohti? Piloot peaks need kaks mõju eraldi välja tooma.
