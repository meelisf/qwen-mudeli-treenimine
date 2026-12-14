# Kas ühe lehekülje parandamine aitab lugeda järgmist?

**Diskussioonimärge · 14.12.2026 · VUTT ja käsikirjamudel Qwen v8**

Kui inimene parandab VUTT-is ühe kirja transkriptsiooni, võiks järgmise sama käega kirjutatud kirja lugemisel anda mudelile näidiseks parandatud kirja pildi koos kontrollitud tekstiga. Kas see vähendaks kasutaja parandustööd juba järgmisel lehel?

Seda saab katsetada olemasoleva mudeliga. Kontekstipõhise õppimise (*in-context learning*, ICL) korral jäävad mudeli kaalud samaks. Näited valib ja säilitab VUTT ning annab need uue päringuga uuesti kaasa. Ühe paranduse mõju ei jää mudelisse püsivalt.

## Mida me juba teame?

[Soome kohtudokumentide katse](../data/konteksti_katse_riba/kokkuvote.md) hõlmas 86 lehekülge ja 2766 põhitekstirida kolmest dokumendist. V8 luges sama teksti eri suurusega kärbetes. [Hindamiskood](../scripts/konteksti_katse.py) eemaldab veerise- ja lehenumbrimärgendites oleva teksti ning ühendab poolitatud sõnad. Kasutada tuleb baasjoonte järgi lõigatud ribade katset (`--riba`). Esimese katse polügoonimaskid lõikasid tähtede alapikendusi.

| Sisend | Korpuse CER |
|---|---:|
| Terve lehekülg | 4,20% |
| Terve põhitekstiplokk | 3,61% |
| 10 rida | 4,00% |
| 5 rida | 4,40% |
| Üks rida lehekülje skaalas | 6,20% |
| Üks rida algses mõõtkavas | 6,10% |

Üksikridade kaupa lugedes oli tulemus tervest põhitekstiplokist üle 0,2 protsendipunkti halvem 84 lehel 86-st (tervete lehtedega võrreldes 78 lehel 86-st, vt kokkuvõtte veergu „parem kui A / halvem”). Suund oli sama kõigis kolmes dokumendis. Terve põhitekstiploki ja algse lehekülje vahet mõjutas ka see, kas mudel märgendas põhitekstivälise teksti õigesti. Katse ei hinnanud marginaalide, kustoste ega lehenumbrite säilimist tervikuna.

**Lehekülje sees annab kontekst eelise. Veel on lahtine, kas teise lehe parandatud näide annab lisavõidu.** Praegust tulemust võivad selgitada lausete tähendus, sama kirjutaja korduvad tähekujud, mudelile tuttav leheküljeformaat ja kärpimise mõju. Näiteks võib raskesti loetav täht esineda teises sõnas, mille lugem on üheselt selge. Seda võimalikku mehhanismi tasub eraldi uurida.

## Kuidas see VUTT-is välja näeks?

1. Kasutaja parandab ühe lehekülje ja kinnitab transkriptsiooni.
2. Järgmise lehe lugemisel valib kasutaja või VUTT sama kirjutaja kontrollitud näite. Kasutaja näeb, millist näidet kasutati.
3. Mudel saab näidispildi, selle õige transkriptsiooni ja uue lehe pildi. Vastuseks küsitakse ainult uue lehe transkriptsiooni. Sihtleht jääb tervikuks, et säiliksid lugemisjärjekord, veerised, kustosed, lehenumbrid ja lisandused.
4. Uus inimkontrolli läbinud leht võib saada järgmiseks näidiseks. Päringu juurde salvestatakse näidislehe tunnus ja tekstiversioon, et tulemust saaks korrata.

Esimese katse jaoks piisab käsitsi valitud näidetest. Hiljem võiks VUTT otsida sobivaid pildi ja teksti paare kontrollitud materjalist (*visual retrieval-augmented generation*). Kõige väärtuslikum tunnus on kontrollitud kirjutajakäsi. Sama autori kirjad võivad olla eri kirjutajate käega ja ühes köites võib käsi vahetuda. Kui kirjutaja on teadmata, saab kandidaate otsida visuaalse sarnasuse, kantselei, ajastu ja keele järgi.

Näide võib aidata lugeda iseloomulikke tähekujusid, lühendeid, kirjaviisi ning koha- ja isikunimesid. Sama mehhanism võib põhjustada ka eksitusi. Eelmise kirja haruldane nimi võib ilmuda uude teksti isegi siis, kui pildil seisab teine nimi. Seetõttu tuleb jälgida, mida mudel näitest üle võtab. Kontrollimata OCR-i kasutamine võib korrata varasemaid vigu.

## Esimene katse ilma uue treeninguta

Valida näiteks 40 sihtlehte, millel on võimalik kinnitada sama käega kirjutatud näidis. Kasutada kõigis tingimustes samu terveid sihtlehti ning jätta näidislehed sihtvalimist välja. Näidiseks valida võimaluse korral mittekülgnev leht, millel puudub sihtlehega kattuv tekst. Soome kohtudokumendid sobivad tehniliseks piloodiks. Üldistamiseks tuleks kaasata rohkem kirjutajaid ja eri žanre.

| Katse | Sihtlehele lisatud kontekst | Mida võrdlus aitab hinnata? |
|---|---|---|
| A | Puudub, tavaline v8 | Senine lähtetase |
| B | Sama käega kirjutatud teise lehe kontrollitud tekst | Sõnavara ja kirjaviisi mõju |
| C | Sama käega kirjutatud teise lehe pilt | Visuaalse näite mõju ilma õige lugemita |
| D | Sama käega kirjutatud teise lehe pilt ja kontrollitud tekst (B ja C koos) | Pildi ning õige lugemi koosmõju |
| E | Teise kirjutaja pilt ja kontrollitud tekst, sobitatud keele, ajastu ja žanri järgi | Kas sama käsi annab lisavõidu? |
| F | Kaks sama kirjutaja kontrollitud tekstiplokki koos piltidega | Kas hajutatud näitevalik on kasulikum? |

Põhivõrdlused on D ja A, D ja B ning D ja E. Kui D edestab A-d, aga B annab sama tulemuse, võib piisata palju odavamast tekstikontekstist. Kui D edestab ka E-d, toetab see kirjutajaspetsiifilise kohanemise hüpoteesi. D ja F erinevad nii formaadi kui näidete arvu poolest. Näidete arvu mõju eristamiseks võrrelda edaspidi üht ja kaht plokki sama teksti- ja pildimahu juures.

Näidispaari võiks esitada varasema kasutaja ja assistendi sõnumina. Uue pildi juurde jääks [V7 transkriptsioonijuhis](../scripts/prompt.py). Võimalik lisajuhis sama käe puhul:

> Use the verified example to interpret letter forms and abbreviations. Transcribe only the new page. Preserve its spelling and layout. Do not copy names, dates or phrases from the example unless they are visible on the new page.

Kontrolltingimuses E ei tohi väita, et näide pärineb samalt kirjutajalt. D ja E võrdluseks sobib mõlemas sama neutraalne lisajuhis. Kui juhis ise muutub, kontrollida selle mõju ka näiteta päringul.

### Mida mõõta?

- Arvutada samade lehtede korpuse CER, lehekülgede mediaan ja muutus lehekülje ning kirjutaja kaupa. Näidata eraldi terve lehe ja põhiteksti tulemus.
- Kontrollida isiku- ja kohanimesid, kuupäevi, arve, lühendeid ning ainult näidises esinevate sõnade ekslikku ülekandmist. Vaadata ka üksikuid suuri halvenemisi.
- Mõõta ridade vahelejätmist, kordusi, enneaegset lõpetamist ning märgendite ja nende asukoha täpsust. Hoida ebaõnnestunud päringud aruandes.
- Logida näite tunnus, mudeli ja juhise versioon, sisend- ja väljundtokenid ning aeg lehekülje kohta. Kasutajakatse korral mõõta parandamisele kulunud aega.

Mõõdetud 14.12 (v8, `--image-max-tokens 5000`): üks leht koos juhisega on ~5 600 prompt-tokenit, terve näidisleht koos GT ja sihtlehega 11 600–11 750, vastus ~400–550 tokenit. Tootmisserveri slot on 16 384 tokenit (`-c 65536 -np 4`), seega mahub terve näidisleht koos sihtlehega ära; server töötleb mõlemat pilti ja sihtpilt saab sama eelarve kui üksi. Mitme näidislehe korral (F) slot enam ei mahu — siis kasutada lühemaid plokke või eraldi serverit. [V8 treeningul](../scripts/train_kurrent.py) kasutati ühe pildiga näiteid ja 8192 tokeni piiri. Kui terve näidisleht on liiga suur, kasutada näidisena 5–10 rea pikkust plokki ja säilitada terve sihtleht.

### Käimasolev piloot (14.12)

Skript [`scripts/konteksti_icl.py`](../scripts/konteksti_icl.py), väljund `data/konteksti_icl/` (log `logs/konteksti-icl-20261214.log`). Kõik 89 fin_kohtud holdout-lehte (3 dokumenti = 3 kirjutajat), ehitaja kärped nagu evalis, puhas V7 juhis ilma lisajuhiseta, temperature 0. Tingimused vastavad ülaltoodud tabeli ridadele:

- **A** — leht üksi.
- **D** (`ICL_sama`) — näidiseks sama dokumendi **naaberleht** (eelmine; esimesel lehel järgmine) koos GT-ga, eelneva kasutaja- ja assistendisõnumina.
- **E** (`ICL_muu`) — sama kuju, näide teisest dokumendist. Kõik kolm on 1860. aastate rootsikeelsed kohtuprotokollid, seega keel, ajastu ja žanr on sobitatud.

Hinnatakse põhiteksti CER-i (nagu kontekstikatses) ja täisteksti CER-i (märgendid maha, veerise sisu alles) ning `<m>`-ridade arvu väljundis. Erinevused ülaltoodud kavast: näidis on külgnev, mitte mittekülgnev leht — D võit võib osaliselt tulla lehtede vahel korduvatest nimedest ja asjaoludest; B, C ja F puuduvad. Kui D erineb A-st, järgnevad B ja C (kumbki 89 päringut) ning D kordus mittekülgneva näidisega.

Esimene tähelepanek: v8 ei võtnud näidise `<m>`-märgendust üle (Ahvenanmaa lehtedel jääb veeris märgendamata nii näitega kui ilma). See sobib oletusega, et treenimata mudel ei kasuta näidet järjekindlalt.

## Kuidas eristada visuaalset ja keelelist konteksti?

Eraldi diagnostilises katses hoida sihtrida muutumatuna ja võrrelda selle lugemit viies olukorras. Sihtrida võiks olla alati samas asukohas ning seda hinnataks ainsana.

- Sama lehe kümme järjestikust rida.
- Samad read segatud järjekorras, sihtrida paigal.
- Sama kirjutaja teiste lehtede read.
- Teiste kirjutajate samakeelsed read.
- Sihtrida üksi.

Kui segamine kaotab eelise, on lausejärg tõenäoliselt oluline. Kui sama käe kõrvalread aitavad ka segatuna rohkem kui teiste kirjutajate omad, tasub uurida visuaalset kohanemist. Kõikidel mitmerealistel piltidel hoida võrreldav mõõtkava, reavahe ja kujundus.

## Millal muuta treeningut?

Kui kontrollitud näited vähendavad parandustööd ja näitest kopeerimine on harv, võiks esmalt katsetada näidete automaatset valikut. Kui olemasolev mudel ei oska näiteid järjekindlalt kasutada, võib proovida väikest eraldi treeningupilooti. Üks võimalik lähtejaotus on 80% tavalisi lehekülgi, 15% ühe kontrollitud näitega sihtlehti ning 5% mitme lühikese näitega sihtlehti.

Treeningukadu arvutada ainult viimase sihtlehe vastuselt. Unsloth'i `train_on_responses_only` maskeerib kõik assistendi vastused kaasa arvatud näidisvastuse, seega vajab see eraldi kollaatorit (praegune `train_kurrent.py` seda ei tee); kontrollida tokenite tasemel, et näidisvastused jäävad kadust välja. Kõik sama dokumendi tuletised peavad jääma samasse andmejaotusse. Hinnata tulemust uutel kirjutajatel nii näitega kui ka ilma. Kogu lehepõhist korpust pole selleks vaja ridadeks lõigata.

## Kirjandus ja seos katsega

1. Eric Ayllon, Abel Gandia ja Jorge Calvo-Zaragoza (2026). [Exploring In-Context Learning for Handwritten Text Recognition](https://arxiv.org/abs/2609.37195). Eeltrükk käsitleb pildi ja teksti näidete kasutamist mudeli kaale muutmata nii sama kui ka teise kollektsiooni materjalil. Näidete valiku mõju tõttu tasub katset korrata eri näidistega.
2. Benjamin Gutteridge, Matthew Thomas Jackson, Toni Kukurin ja Xiaowen Dong (2025; v3 2026). [Judge a Book by its Cover: Investigating Multi-Modal LLMs for Multi-Page Handwritten Document Transcription](https://arxiv.org/abs/2502.20295). Meetod OCR+PAGE-1 (ja OCR+PAGE-N) ühendab dokumendi esialgse OCR-teksti esimese (või mõne) lehe pildiga. IAM-i katses oli sellest kasu. VUTT-i ettepanekus on oluline erinevus, sest näidistekst on inimese kontrollitud.
3. Ayan Kumar Bhunia jt (2021). [MetaHTR: Towards Writer-Adaptive Handwritten Text Recognition](https://openaccess.thecvf.com/content/CVPR2021/papers/Bhunia_MetaHTR_Towards_Writer-Adaptive_Handwritten_Text_Recognition_CVPR_2021_paper.pdf). CVPR 2021. Autorid kasutavad uue kirjutajaga kohanemiseks üht gradientuuendust. See on seotud metaõppe suund, kus mudeli parameetrid muutuvad.

**Lahtine otsus.** Kas sama käe kontrollitud pilt koos tekstiga annab rohkem kasu kui tekst üksi või teise käe näide? Sellest sõltub, kas VUTT-is tasub arendada käekirja järgi näidete otsimist.
