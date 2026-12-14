# Kurrendi v8 ja trükimudeli ülevaatus ning soovitused v9 jaoks

13.12.2026 · LOSS · `~/Dokumendid/LLM/qwen3.5` · Git `b0d83db`

**Soovitus on jätta v8 tootmisse ning treenida v9 sama baasmudeli ja põhiretseptiga.** Suurimad võimalused on treeningandmete ühtlustamine, uute käekirjade lisamine ja raskete lehekülgede käsitlemine. Enne järgmise täistreeningu alustamist tasub parandada poolituste märkimine ning mõõta hindamise korratavust.

Ülevaatus hõlmab treenimiskoodi, juhiseid, pilditöötlust, andmestike koostamist, dokumentatsiooni ja hindamist. Kontrollisin tegelikku `kurrent_v8/metadata.csv` andmestikku ja arvutasin v7 ning v8 kõigi 363 testlehe CER-i salvestatud transkriptsioonidest uuesti. Uut treeningut ega inferentsi ülevaatuse käigus ei tehtud. Allpool esitatud katsed on ettepanekud.

Lähteandmed on LOSSis `/data/datasets/kurrent_v8/` all. Võrdlus kasutab katalooge `eval/kurrent-20261124-Q8_0` ja `eval/kurrent-20261207-Q8_0`. Varasema valimi määrab `data/kurrent_v7/holdout.txt`. Projekti tausta kirjeldavad [SEIS §3.4m–§3.5](SEIS.md) ja [GT stiilijuhend](gt-stiil.md).

## 1. Mida v8 parandas?

Jaotasin hindamistulemused kaheks, et eristada varasemate oskuste paranemist uute allikate omandamisest.

| Testivalim | Lehti | v7 CER | v8 CER |
|---|---:|---:|---:|
| Kõik lehed | 363 | 6,26% | **5,67%** |
| Vana v7 testivalim | 270 | **6,05%** | 6,49% |
| Vana valim ilma Leibnizi kordusleheta | 269 | 5,69% | **5,07%** |
| Uued allikad | 93 | 6,88% | **3,30%** |
| Uued allikad ilma trükitekstideta | 74 | 6,37% | **3,95%** |
| Kõigi lehtede CER-i mediaan | 363 | 3,50% | **2,58%** |
| Kõigi lehtede WER | 363 | 17,54% | **14,49%** |

Tabelis on lehekülgede märgenditeta täheveamäärade (CER) ja sõnaveamäärade (WER) aritmeetilised keskmised, välja arvatud mediaani real. Korpuse CER ehk vigade koguarv jagatuna võrdlusteksti märkide koguarvuga oli kõigil 363 lehel **8,32% → 7,71%**, vanal 270 lehel 8,77% → 9,38% ja uuel 93 lehel 6,87% → 2,33%.

V8 suurim võit tuleb uutelt allikatelt. Ka ilma trükitekstideta vähenes nende keskmine CER suhteliselt umbes 38%. Vana valimi mediaan peaaegu ei muutunud (2,87% → 2,93%). Vana valimi keskmise muutuse suund sõltub ühest kordusse jäänud lehest `leibniz_val_0006`. Põhitulemusse tuleb see leht alles jätta ja näidata kõrval tundlikkust üksiku tõrke suhtes.

Tulemused toetavad mitmekesisema materjali lisamist v9-sse. Tüüpilise juba tuttava materjali lugemisel pole näha sama suurt üldist edasiminekut.

## 2. Poolitused on treeningandmetes süstemaatiliselt erinevad

`docs/gt-stiil.md` ja `KURRENT_INSTRUCTION_V7` nõuavad sõna poolitamisel rea lõpus märki `¬`. V8 andmestikus leidus sõnamärgile vahetult järgnevaid realõpumärke järgmiselt. Tabel hõlmab ka testlehti.

| Allikas | `-` | `¬` | `=` |
|---|---:|---:|---:|
| bergskollegium_rel_seg | 16 189 | 1 | 0 |
| dta_kosmos_1827 | 10 238 | 0 | 0 |
| xix_read_1800_49 | 4 483 | 7 282 | 128 |
| truk_vutt | 861 | 13 623 | 0 |
| ra_et | 25 | 3294 | 0 |

Alternatiivseid realõpumärke `-`, `=` või `⸗` leidus **7397 treeninglehel**, ligikaudu kolmandikul treeningmaterjalist enne pikkusepiirangut. Loendus arvestas ka rea lõpus olevat sulgevat `</m>` märgendit. Treeningosas oli 39 762 juhtumit, kus tähe järel oli selline märk ja järgmine rida algas väiketähega. Need on kontrollikandidaadid. Arv ei näita kinnitatud vigade hulka.

Näiteid DTA ja Rootsi materjalist:

```text
Ent-
fernung

Jupi-
tertrabanten

Bei-
spiele

til-
låta

berät-
telse

befal-
la
```

### Mudel järgib allika tava

| Testiallika realõpud | GT | v8 väljund |
|---|---:|---:|
| DTA Kosmos `-` | 48 | 47 |
| Bergskollegium `-` | 92 | 87 |
| ra_et `¬` | 94 | 93 |

Need koguarvud viitavad sellele, et mudel on õppinud allikate erinevaid transkriptsioonitavasid. Märkide asukohti tabelis eraldi ei joondatud.

`scripts/kurrent_kuju.py` funktsioon `yhtlusta()` ühtlustab täitekriipsud, pika s-i ja HTML-olemid, aga vanast andmestikust pärit sõnapoolitusi seal üldiselt ei muudeta. Soome kohtudokumentide ehitajas `scripts/fin_kohtud_gt.py` on osa vajalikust loogikast juba olemas.

### Soovitus enne v9 täistreeningut

1. Viia poolituse normaliseerimine ühisesse moodulisse ja rakendada seda ka kogu v7-st pärandatud materjalile.
2. Eristada sõnapoolitust, täitekriipsu, arvude järel kasutatud kriipsu ja päris sidekriipsu.
3. Arvestada ka `</m>` ja teiste märgenditega rea lõpus.
4. Kontrollida enne massilist teisendamist iga suurema allika näiteid pildi järgi.
5. Säilitada algtekst ja teisenduste logi. Uue GT korral arvutada v8 ja v9 skoorid sama GT vastu, säilitades ka ajaloolise võrdluse.

## 3. Hindamismetoodika

### 3.1. Sama mudeli kordusjooksud annavad erinevaid tulemusi

Kolmel v7 hindamisjooksul oli sama mudelinimi, sama juhis, 5,12 MP pildieelarve, Lanczos, batch 4 ja maksimaalselt 4096 väljundtokenit. SHA-256 kontroll kinnitas, et v7 ja v8 andmestiku kõik 270 ühist testpilti on bait-baidilt identsed.

| V7 hindamisjooks | CER samal 270 lehel |
|---|---:|
| Algne v7 hindamine | 6,69% |
| Resolutsioonikatse 5,12 MP | 6,57% |
| V8-ga koos tehtud hindamine | 6,05% |

Algse ja viimase jooksu vahel erines transkriptsioon **116 lehel 270-st**. Neist 38 lehel oli väljundite vaheline redigeerimiskaugus üle 0,5% GT pikkusest. Leibnizi 0006 lehe CER oli sama v7 mudeli kolmes jooksus vastavalt 352%, 318% ja 101%.

Võimalikud põhjused on paralleelsete päringute järjestus, GPU arvutuste ümardamine, serveriversioon või muud salvestamata käivitustingimused. Täpset põhjust olemasolevate failide põhjal kindlaks teha ei saanud.

- Teha 50–100 lehega kolm jooksu seadega `-np 1` ja kolm seadega `-np 4`.
- Salvestada llama.cpp versioon, mudeli ja mmproj kontrollsummad, serveri lipud ja juhise räsi.
- Hoida eraldi raskete ja ebastabiilsete lehtede testikomplekti.
- Tõlgendada üksikut 0,2–0,4 protsendipunkti erinevust ettevaatlikult, kuni kordusjooksude hajuvus on teada.

### 3.2. Testivalim mõõdab osaliselt tuttava dokumendi lugemist

`scripts/make_holdout.py` algne valim on lehepõhine. Hilisemad ehitajad eraldavad sagedamini terveid dokumente. Failinimedest tuletatud tunnused andsid järgmise tulemuse.

| Allikas | Testlehti | Sama dokumenditunnus ka treeningus |
|---|---:|---:|
| xix_read | 36 | 31 |
| DTA Kosmos | 10 | 10 |
| mkn_herrnhut | 20 | 0 |

Ühine dokumenditunnus ei tõenda identse lehekülje leket. Mudel võib siiski olla näinud sama kirjutaja käekirja, köite vormistust ja sõnavara. Tunnused tasub enne uue jaotuse lukustamist allikaandmete järgi üle kontrollida.

| Test | Mida see mõõdab |
|---|---|
| Senine 363 lk | Võrreldavus varasemate mudelitega |
| Täiesti uued dokumendid ja käed | Üldistamisvõime |
| VUTT-i tegelik sihtmaterjal | Kasutaja parandustöö vähenemine |

Eriti väärtuslik oleks 150–300 lehekülge VUTT-i materjalist, mille teoseid mudel treeningus ei näe.

### 3.3. Riksarkiveti võrdluses on mõõdikud segamini

`docs/SEIS.md` §3.4o võrdleb 13,3% ja 9,6% korpuse CER-ina. Fail `data/riks_ood/kurrent-20261207-Q8_0/kokkuvote.md` annab järgmised arvud.

| Mõõdik | V8 | Riksarkivet |
|---|---:|---:|
| Korpuse CER | 13,29% | — |
| 18 arhiivi CER-i aritmeetiline keskmine | 15,93% | 9,63% |

Võrreldavad arvud on **15,93% ja 9,63%**. Katse hindab üksikuid väljalõigatud ridu. V8 on treenitud tervetel lehekülgedel, Riksarkiveti mudel ridadel. Tervete lehekülgede transkribeerimise erinevust sellest katsest järeldada ei saa. Rootsi materjali lisamise vajadust toetavad siiski mitme arhiivi tulemused.

### 3.4. Eesti õ ja lühendusmärk

`scripts/lyhend_makron.py` sisaldab vana eeldust, et kurrendi materjalis eesti keelt pole. `scripts/eval_kurrent.py` rakendab funktsiooni `makroniks()` ka eestikeelsetele tekstidele. Seetõttu muutub hindamisel `õ` märgiks `ō`.

V8 testivalimis leidus 522 õ-tähte. Kontrollitud jooksudes ei muutnud makronite normaliseerimise eemaldamine nende lehtede vigade koguarvu. Edaspidi võib õ/ō segiajamine jääda hindamisel märkamatuks. Lisada keelepõhine kaitse ning eraldi õ-tähe täpsuse mõõdik.

## 4. Andmestiku tasakaal ja v9 koosseis

V8-s on 22 540 lehekülge, neist 363 testlehed. Pärast pikkusefiltrit jäi treeningusse 22 163 näidet.

| Allikas | Treeninglehti enne pikkusefiltrit |
|---|---:|
| xix_read kokku | 5558 |
| dta_kosmos_1827 | 2438 |
| aaeb_xiv_xvii | 1568 |
| ra_et | 1421 |
| bergskollegium_rel_seg | 1343 |

XIX READ ja DTA Kosmos annavad kokku ligikaudu 36% treeninglehtedest. `scripts/build_kurrent_v8.py` 1500 lehe kvoot kehtib ainult uutele allikatele.

### Saksa materjali kvoot

Ühtlane 1500 lehe ülempiir võib kaotada väärtuslikku mitmekesisust. XIX READ võib sisaldada palju erinevaid käekirju. Arvestada keelt, sajandit, dokumenti või kirjutajat ning teksti ja käekirja tüüpi. Näiteks 2000 lehekülge 300 kirjutajalt võib olla väärtuslikum kui 1000 lehekülge ühelt kirjutajalt.

Rakendada kvooti esmalt üleesindatud köidete ja kirjutajate kaupa. Lisaks lehekülgede arvule arvutada iga allika vastusetokenite osakaal.

### Uute andmete prioriteedid

| Prioriteet | Materjal | Põhjendus |
|---|---|---|
| 1 | Soome kohtudokumendid | Ette valmistatud, lisab 459 treeningkärbet |
| 2 | Rootsi 18.–19. saj dokumentatsioon | Kõige selgemalt mõõdetud nõrkus |
| 3 | Eesti vallakohtud ja muud kontrollitud eestikeelsed käsikirjad | VUTT-i otsene kasutusvajadus |
| 4 | 17. saj ladinakeelsed käsikirjad | Leibnizi ja teiste raskete ladina tekstide probleem |
| 5 | Uued saksa käekirjad | Eelistada seni esindamata käsi |
| 6 | Prantsuskeelne kirjavahetus | Väike sihitud osa Kanti ja Tartu materjali jaoks |

Soome kohtumaterjali nelja testdokumendi 89 lehte hoida eraldi. Trükilehed käsikirjamudelis säilitada. Nende tulemus 8,9% → 0,7% on väga hea ning vanal käsikirjavalimil ei ilmne selget üldist kvaliteedikadu.

## 5. Treeninguretsept ja hüperparameetrid

Lähtekohaks on `scripts/rocket/train_v8.sbatch` ja `scripts/train_kurrent.py`.

| Parameeter | Praegu | Soovitus v9 |
|---|---|---|
| Baasmudel | Qwen3.5-9B | Säilitada |
| Täpsus | bf16 | Säilitada |
| LoRA rank | 64 | Säilitada |
| LoRA alpha | 64 | Säilitada |
| Learning rate | 2e-4 | Esialgu säilitada |
| Scheduler | cosine | Säilitada |
| Warmup | 80 sammu | Säilitada |
| Efektiivne batch | 8 | Säilitada |
| Epohhid | 2 | Võrrelda 1, 1,5 ja 2 |
| Pildieelarve | 5,12 MP | Säilitada |
| MAX_SEQ | 8192 | Säilitada |
| Loss | Ainult vastusel | Säilitada |

A/B/C piloodid ei toeta praegu Base-mudeli ja mergeri lisamise katse kordamist. Olemasolevad tulemused ei anna piisavat põhjust minna üle 27B mudelile või LoRA rank 128-le.

### 5.1. Treeningukiirus H200-l

Pikimate näidete testis oli kasutusel umbes 28,5 GB mälu 141 GB-st. `train_kurrent.py` toetab juba lippe `--batch`, `--grad-acc` ja `--no-gc`. Enne järgmist täistreeningut võiks võrrelda järgmisi konfiguratsioone.

| Katse | Batch | Grad accum | Gradient checkpointing |
|---|---:|---:|---|
| A | 1 | 8 | sees |
| B | 1 | 8 | väljas |
| C | 2 | 4 | sees |
| D | 2 | 4 | väljas |
| E | 4 | 2 | sees |

Mõõta tipumälu pikimatel näidetel ja kiirust eraldi representatiivsel 100–200 sammu valimil. Võrrelda lehekülgi ja treenitud tokeneid sekundis. Suurem batch võib põhjustada erineva pikkusega lehtede tõttu palju padding'ut. Proovida ka sarnase tokenipikkusega näidete grupeerimist. Kiirusevõidu suurus vajab mõõtmist.

### 5.2. Salvestada ka 1,5 epohhi adapter

Praegu säilitatakse esimese ja teise epohhi adapterid. Salvestada adapter ka 1,5 epohhi järel, et võrrelda kolme varianti ühe treeningu hinnaga. Valida checkpoint eraldi valideerimisvalimil ja hoida lõplik testivalim sõltumatuna. Treeningu loss 0,12 ei näita üksi, kas raske uue käekirja lugemine teise epohhi lõpuni paraneb.

### 5.3. Kontrollida tegelikke treeningtokeneid

`train_kurrent.py` hindab pikkust käsitsi funktsiooniga `_pilditokenid()` ning jätab vestlusmallile 32 tokenit. `imaging.py` sisaldab täielikumat võrearvutust ja Unslothi collator teeb tegeliku tokeniseerimise.

Lisada test, mis kontrollib collator'ist väljuvas batch'is pildi- ja vastusetokenite arvu, juhise täielikku eemaldamist loss'ist, vastuse viimase tokeni ja lõpetusmarkeri säilimist ning võimalikku kärpimist. Praegu jäi 8192 tokeni tõttu välja ainult 14 näidet. Selle pärast ei tasu konteksti üldiselt pikendada.

## 6. Pilditöötlus ja vahelejäetud lõigud

`scripts/imaging.py` on projekti üks tugevamaid osi. Lanczos, täpne 32-piksline võre ja PNG kasutamine inferentsil on hästi läbi mõeldud. Senine resolutsioonikatse toetab praeguse pildieelarve säilitamist.

### Kahelehelised pildid

```text
Kahe leheküljega skann
          │
    köitekoha leidmine
       ┌──┴──┐
       │     │
     vasak  parem
       │     │
      OCR   OCR
       └──┬──┘
     ühendamine
```

Nii saab kumbki lehekülg oma pildieelarve ning mudel ei pea genereerima korraga väga pikka teksti. Proovida seda kõigil kümnel Leibnizi testlehel ja mõnekümnel muul kahelehelisel skannil, jälgides eriti köitekohas oleva teksti säilimist. Üksiklehti kasutada kontrollrühmana.

### Vaikne tekstikadu

| Leht | Väljundi pikkus võrreldes GT-ga |
|---|---:|
| kantiana_65fgpj-495 | 77,1% |
| hanse17_0009_1662-05-28… | 81,3% |
| koenigsfelden 114243 | 70,5% |

Kantiana kuue rea vahelejätmine on dokumentatsioonis juba tuvastatud. Ülejäänud kaks vajavad pildipõhist kontrolli. Lühike väljund üksi ei tõenda teksti kadu.

Tootmises puudub GT. Katsetada järgmist töövoogu.

1. Hinnata pildilt ligikaudne tekstiridade arv.
2. Võrrelda seda OCR-i väljastatud ridade arvuga.
3. Suure lahknevuse korral teha korduslugemine näiteks kahe kattuva horisontaalse kärpega.
4. Kui lugemid erinevad oluliselt, märkida leht VUTT-is kontrollimist vajavaks.

Kordusloopide tuvastamine on teenuses juba olemas. Vaikne lõigu vahelejätmine võib kasutajale kergesti märkamata jääda, sest ülejäänud tekst võib olla väga veenev.

## 7. Märgenduse kvaliteet

`scripts/eval_kurrent.py` arvutab märgenditeta ja märgenditega CER-i ning loendab märgendeid.

| Märgend | GT | v7 | v8 |
|---|---:|---:|---:|
| `<m>` | 330 | 998 | 368 |
| `<add>` | 67 | 67 | 65 |
| `<fw>` | 112 | 57 | 78 |

Veeriste osas on v8 koguarv palju lähemal GT-le. Samas erineb `<add>` märgendite arv v8 puhul GT-st 27 leheküljel, kuigi koguarv on peaaegu sama. 38 leheküljel sisaldab GT vähemalt üht `<fw>` märgendit, aga mudel ei väljasta ühtegi. Neist kümme on Jõgeveri materjalis.

Lisada hindamisse järgmised mõõdikud.

- `<m>`, `<add>` ja `<fw>` precision, recall ning F1.
- Märgendisisese teksti CER.
- Lehenumbri täpne kokkulangevus.
- Vigase või sulgemata märgenduse osakaal.
- Puuduvate ja lisatud ridade arv.
- Kordusloopide ja olulise tekstikaoga lehtede osakaal.

Märgendite hindamisel joondada ka nende asukohad põhitekstis. Sama arv veerisemärkusi ei näita veel, kas need on paigutatud õige lõigu juurde.

## 8. Juhis KURRENT_INSTRUCTION_V7

Praegust juhist ei tasu ulatuslikult ümber kirjutada. Mudel on sellega harjunud ning senine rootsi keele vihje ei andnud selget kasu. Järgmises juhiseversioonis võiks teha neli täpsustust.

1. Lisada eesti keel sõnaselgelt keelte hulka.
2. Arvestada trükitud tekstiga. Treeningus on juba ligi tuhat trükilehte.
3. Täpsustada täitekriipsu ja poolituse erinevust.
4. Ühtlustada läbikriipsutuste käsitlemine andmestiku reeglitega.

Võimalik väljavõte tulevasest juhisest:

```text
Transcribe all visible handwritten and printed text on the page,
preserving the original spelling, capitalization and line breaks.

The text may be in German, Swedish, Latin, Estonian, Finnish,
French or other historical languages. Do not translate.

Use ¬ when a word is divided across two lines.
Use — for a separate filler stroke at the end of a line.

Omit crossed-out text. Preserve the final intended reading.
```

Viimast reeglit rakendada alles pärast kontrolli, et see vastab kõigi suuremate allikate GT-le. Hinnata juhisemuutust eraldi piloodiga. V9 andmestiku suure muutuse ajal võib praeguse juhise säilitamine aidata andmete mõju paremini tõlgendada. Juhise vahetamisel uuendada korraga treening, teenus, reocr ja eval.

## 9. Trükimudel

Võrdluse alus on `scripts/train_markup.py`, `scripts/rocket/train_print.sbatch` ja käsikirjamudeli vastavad skriptid.

| Omadus | Käsikiri | Trükk |
|---|---|---|
| Baasi laadimine Rocketis | bf16 | 4-bit |
| LoRA rank | 64 | 64 |
| Loss ainult vastusel | Jah | Praeguses koodis seadistamata |
| Liiga pikkade näidete eelkontroll | Jah | Puudub |
| Puuduva holdout'i korral peatumine | Jah, puuduva faili puhul | Ainult hoiatus |
| Test pikimate näidetega | Jah | Puudub |
| Weight decay | 0,01 | 0,001 |

### Esimene katse võiks olla trükimudeli loss'i maskimine

`train_markup.py` kasutab praegu järgmist seadistust.

```python
UnslothVisionDataCollator(
    model, tokenizer,
    resize="max",
    max_seq_length=8192,
)
```

LOSSis paigaldatud Unslothi versioonis on `train_on_responses_only` vaikeväärtus `False`. Kontrollida ka Rocketi versiooni. Võrrelda praegust lahendust käsikirjamudeli seadistusega.

```python
UnslothVisionDataCollator(
    model,
    tokenizer,
    resize="max",
    max_seq_length=8192,
    train_on_responses_only=True,
    instruction_part="<|im_start|>user\n",
    response_part="<|im_start|>assistant\n",
)
```

Trükijuhise pikkust arvestades tasub seda A/B-katses proovida. Teise eraldi katsena proovida bf16 treeningut H200-l. Säilitada esialgu `--keep-m-italics` ja `--valitud-lehekyljed`, sest nende valimiseks on varasemad sisulised põhjendused.

Trüki testivalimis on ainult 20 lehekülge. Laiendada seda vähemalt 100 leheküljeni, eraldi fraktuuri, antiikva, kreeka, kursiivi, tiheda veerise ja segakirjaga lehtedega.

## 10. Koodiparandused enne järgmist treeningut

| Fail | Probleem | Soovitus |
|---|---|---|
| `train_kurrent.py:87` | Vaikimisi `data/kurrent_v5m`, juhis V7 | Nõuda `--data-dir` või kasutada ajakohast konfiguratsiooni |
| `train_kurrent.py` | Tühi või sobimatu holdout võib anda ainult hoiatuse | Kontrollida, et kõik oodatud testlehed tõesti eemaldati |
| `train_markup.py` | Puuduv holdout ei peata treeningut | Katkestada, välja arvatud selgesõnalise `--no-holdout` korral |
| `build_kurrent_v8.py` | Topeltkontrolli ebaõnnestumine ainult prindib vea | Tagastada veakood ja jätta andmestik valmiks märkimata |
| `build_kurrent_v8.py` | V7 baas ei läbi kõiki uute allikate kontrolle | Rakendada lõplik valideerimine kogu ühendatud andmestikule |
| `eval_kurrent.py` | `--resume` usaldab olemasolevaid väljundfaile | Kontrollida mudeli, juhise ja parameetrite räsi |
| `eval_kurrent.py` | Ebaõnnestunud päring võib kokkuvõttest kaduda | Kontrollida testivalimi täielikkust |
| `textmetrics.py` | Mõõdikukood on mitmes kohas dubleeritud | Ühendada ühised funktsioonid koos regressioonitestidega |
| `imaging.py` ja `train_kurrent.py` | Pildieelarve ja võrearvutus osaliselt dubleeritud | Üks ühine konstant ja mõõtude arvutamise funktsioon |
| `docs/SEIS.md` §3.5 | Kordamisjuhend sisaldab v2 ja v7 eeldusi | Kirjutada eraldi kehtiv v8/v9 retsept |

Tegelikus andmestikus leidus üks ootamatu märgend.

```text
images/23904_xixr_099702_0030_3826347.jpg
... große Freude - herrliche<s> Wetter:
```

`<s>` tähendust tuleks kontrollida algallikast. Kasutada lubatud märgendite nimekirja ja pesastuse kontrolli.

Iga treeningu juurde võiks kuuluda manifest, mis sisaldab vähemalt järgmisi andmeid.

- Git commit ja baasmudeli täpne revisjon.
- Unslothi, Torch'i, TRL-i ja Transformersi versioonid.
- `metadata.csv` ja `holdout.txt` kontrollsummad.
- Juhise kontrollsumma.
- Andmestiku koostamise ja väljajäetud lehtede nimekirjad.
- Tegelikud treeninguparameetrid.

Praegu on näiteks `jata.txt` failid väljaspool Giti ning nende kaotamisel ei pruugi sama andmestikku enam täpselt taastada.

## 11. V9 tööplaan

| Järjekord | Tegevus | Hinnanguline kasu |
|---|---|---|
| 1 | Poolituste ühtlustamine kogu andmestikus | Väga suur potentsiaal |
| 2 | Hindamise korratavus, märgendite F1, korpuse CER | Väga suur |
| 3 | Soome ja Rootsi uute materjalide lisamine | Väga suur |
| 4 | Sõltumatu dokumentide ja VUTT-i testivalim | Väga suur |
| 5 | Kaheleheliste skannide eraldi lugemine | Suur raskel materjalil |
| 6 | Vahelejäetud teksti automaatne tuvastamine | Suur praktiline kasu |
| 7 | H200 batch'i ja checkpointing'u kiiruskatse | Võimalik kulusääst |
| 8 | Trükimudeli vastusepõhise loss'i ja bf16 katsed | Paljulubav |
| 9 | LoRA r=128 või suurem baasmudel | Praegu madal prioriteet |

### Pakutav v9 põhikonfiguratsioon

```text
Baasmudel       Qwen3.5-9B
Treening        bf16 LoRA
Rank / alpha    64 / 64
Learning rate   2e-4 cosine
Warmup          80
Batch kokku     8
Epohhid         2
Adapterid       1,0 / 1,5 / 2,0
Pildieelarve    5 120 000
MAX_SEQ         8192
Loss            ainult vastusel
Andmestik       umbes 25 000–30 000 hoolikalt valitud lehte
```

Andmestiku maht on esialgne ettepanek. Valikut peaks juhtima käekirjade mitmekesisus ja transkriptsioonide kvaliteet. Senised tulemused toetavad just nende parandamist enne suurema mudeli katsetamist.
