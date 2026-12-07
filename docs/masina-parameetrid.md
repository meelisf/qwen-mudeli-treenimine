# Masina parameetrid

## Komponendid (ostudokumentide põhjal)

| Komponent | Mudel | Detailid |
|-----------|-------|---------|
| Protsessor | Intel Core i7-14700F | 2.1GHz, 20 tuuma (8P+12E), BX8071514700F |
| Jahutus | DeepCool AK620 | R-AK620-BKNNMT-G |
| Emaplaat | Gigabyte B760 GAMING X WIFI6E | DDR5, PCIe Gen 5 |
| Mälu | G.Skill DDR5 64GB | 2×32GB, 6000MHz CL36, F5-6000J3636F32GX2-R |
| SSD | Samsung 990 EVO Plus 2TB | M.2 PCIe 4.0, MZ-V9S2T0BW |
| SSD 2 (alates 07.12.2026) | Samsung 990 PRO 4TB | ext4, `/data` (fstab `nofail`): `models/`, `datasets/`, `hf-cache/`, `backups/vutt/` |
| Korpus | be quiet! Silent Base 802 | EATX, BGW39 |
| GPU | Gigabyte RTX 5090 Windforce OC 32GB | GV-N5090WF3OC-32GD |
| PSU | Gigabyte UD1000GM PG5 1000W | ATX 3.0, 80+ Gold, natiivne 16-pin GPU juhe, GP-UD1000GMPG5 |

## GPU võimsuspiirid

- GPU TDP: 575W
- Vaikimisi power limit: 575W
- **Seatud limiit: 400W** (miinimum) — alaliselt, ka inferentsi ajal
  - 450W alates 10.2026 (~8h treeningutel sustained 559W tekitas muret kaablite/PSU kohta),
    22.10.2026 langetatud 400W-le: 16-pin pistiku sulamisjuhtumid tulenevad voolu ebaühtlasest
    jaotusest kontaktide vahel, piir annab ainult varu. Vahe 450W-ga on treeningul väike;
    suured treeningud käivad praegu niikuinii Rocketis.
- Persistence mode on sees (`nvidia-persistenced`, enabled)

## Võimsuspiiride püsivus (alates 02.10.2026)

Kuni 02.10.2026 seati piirid käsitsi ja need lähtestusid rebooti peal.
Nüüd seab need stardil systemd-üksus **`loss-voimsuspiirid.service`**
(koopia `systemd/loss-voimsuspiirid.service`), mis käivitub enne
`ocr-service`-it ja llama-servereid:

- GPU: `nvidia-smi -pl 400`
- CPU: turbo väljas (`echo 1 > /sys/devices/system/cpu/intel_pstate/no_turbo`)

CPU RAPL PL1/PL2 = 65/219 W on i7-14700F tehase vaikeväärtused, mitte meie
piirang; turbo väljas olles PL2 ei rakendu. Treeningule CPU-piirang ei loe
(`dataloader_num_workers=0`, töö on GPU-l).

Kontroll: `nvidia-smi --query-gpu=power.limit --format=csv` → 400 W;
`cat /sys/devices/system/cpu/intel_pstate/no_turbo` → 1.
Muutmine: muuda üksust `/etc/systemd/system/`-is JA koopiat repos.

## Süsteemi kogutarbimine treeningu ajal

| Komponent | ~Tarbimine |
|-----------|-----------|
| RTX 5090 (400W limiidiga) | ~400W |
| i7-14700F (koormusel) | ~100W |
| Emaplaat + RAM + SSD | ~50W |
| **Kokku** | **~550W** |

550W / 1000W PSU = 55% koormus – optimaalne efektiivsuse tsoon.

## PSU ohutusinfo

- **ATX 3.0** sertifikaat: projekteeritud uue põlvkonna GPU transientkoormuste jaoks
- Natiivne 16-pin GPU väljund (600W nimivõimsus) – 400W limiidiga on varu
- Juhtme ja pistiku vaatas üle ülikooli IT (teatatud 07.12.2026, pildid IT-l): juhe õige ja korras

## UPS

| | Väärtus |
|--|--|
| Mudel | CyberPower PR1500ELCD (ID: 506696) |
| Nimivõimsus | 1500VA / **1350W** (power factor 0.9) |
| Tüüp | Line-interactive, pure sine wave |

**Koormusanalüüs (mõõdetud NUT-iga):**
- Praegune koormus: **42%** × 1350W ≈ 567W seinast
- UPS max 1350W → varu ~783W (väga mugav)
- Aku täis (100%), runtime praegusel koormusel ~33 min
- Ilma power limit-ita (575W GPU) oleks koormus ~55% – ikka OK

**Jälgimine Linuxis:**
```bash
# NUT (Network UPS Tools) – soovituslik
sudo apt install nut
# CyberPower pwrstat alternatiiv
which pwrstat
```

## GPU konnektor

Gigabyte RTX 5090 WF OC kasutab **12V-2x6** konnektorit (uuem, parandatud versioon 12VHPWR-st).
PSU UD1000GM PG5 on natiivse 16-pin GPU väljundiga (ATX 3.0-aegne, PSU-poolne pesa võib olla
vanem 12VHPWR). Ülikooli IT kinnitas ülevaatusel (teatatud 07.12.2026), et kasutusel on õige juhe ja
see on korras. Varajane rikkemärk: katkenud treening / Xid-viga (`journalctl -k | grep -i xid`);
`nvidia-smi` 16-pin sisendpinget ei näita.
