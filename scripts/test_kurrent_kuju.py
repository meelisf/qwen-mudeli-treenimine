"""Kurrendi ühise teisenduse testid (kurrent_kuju.py, v8 07.12.2026; reeglid docs/gt-stiil.md).

Käivitus: `venv/bin/python scripts/test_kurrent_kuju.py` (või pytest, kui paigaldatud).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kurrent_kuju import fw_kuju, toimetaja_valja, u_kaar, vutt_kurrendiks, yhtlusta  # noqa: E402


def test_taitekriips_rea_lopus():
    assert yhtlusta("Summa -\nweiter") == "Summa —\nweiter"
    assert yhtlusta("Summa –") == "Summa —"
    assert yhtlusta("Summa __") == "Summa —"
    assert yhtlusta("Summa =") == "Summa —"
    assert yhtlusta("Summa ~  ") == "Summa —"
    assert yhtlusta("—") == "—"


def test_poolitust_ei_puuduta():
    assert yhtlusta("Pfar¬\nrer") == "Pfar¬\nrer"
    assert yhtlusta("Pfar-\nrer") == "Pfar-\nrer"        # tähe külge kirjutatud: ehitaja asi (¬), mitte täitekriips
    assert yhtlusta("a - b") == "a - b"                   # rea sees


def test_pikk_s_ja_tyhik():
    assert yhtlusta("Gnadeſ  \nſo") == "Gnades\nso"


def test_olemid():
    assert yhtlusta("Bruder&#x27;s &amp; &#39;x") == "Bruder's & 'x"
    assert yhtlusta("&c. &not &para;") == "&c. &not &para;"   # nimelised olemid peale XML-i 5 jäävad


def test_margendid_jaavad():
    t = "<fw>12</fw>\n<m>Nota -</m>\nText <add>x</add>"
    assert yhtlusta(t) == t


def test_u_kaar():
    assert u_kaar("zū Ūrkund") == "zu Urkund"
    assert u_kaar("zū ŭnd") == "zu und"
    assert u_kaar("dē nō") == "dē nō"                   # muud makronid = lühendusmärk, jäävad


def test_toimetaja_valja():
    assert toimetaja_valja("Liebe Fanny [ca. 1830]\nDein Brief") == "Liebe Fanny\nDein Brief"
    assert toimetaja_valja("Protector[in] der Sache") == "Protector der Sache"
    assert toimetaja_valja("das [korrigiert aus: der] Haus") == "das Haus"
    assert toimetaja_valja("alt[überschrieben mit: neu] Haus") == "neu Haus"
    assert toimetaja_valja("ein [1 Wort unleserlich] Tag") == "ein Tag"
    assert toimetaja_valja("ein [?] Tag") == "ein Tag"
    assert toimetaja_valja("ein w̶o̶r̶t̶ Tag") == "ein Tag"
    assert toimetaja_valja("ein [seltsam] Tag") is None   # liigitamata nurksulg → leht välja
    assert toimetaja_valja("ein T̲a̲g̲") == "ein Tag"     # allajoonimine maha, sõna jääb
    assert toimetaja_valja("ein w̸o̸rt Tag") == "ein Tag"      # ̸-läbikriipsutus = välja


def test_vutt_kurrendiks():
    assert vutt_kurrendiks("Pfar⸗\nrer") == "Pfar¬\nrer"
    assert vutt_kurrendiks("Pfar¬\nrer") == "Pfar¬\nrer"
    assert vutt_kurrendiks("<catch>Wort</catch>") == "Wort"


def test_fw_kuju():
    assert fw_kuju("12\nText") == ("<fw>12</fw>\nText", 1)
    assert fw_kuju("<m>Nota</m>\n12\nText") == ("<fw>12</fw>\n<m>Nota</m>\nText", 1)
    assert fw_kuju("33\na\n34\nb\n35") == ("33\na\n34\nb\n35", 0)   # nummerdus, mitte lehenumber
    assert fw_kuju("1765\nText") == ("1765\nText", 0)               # aastaarv
    assert fw_kuju("<fw>3</fw>\nText") == ("<fw>3</fw>\nText", 0)


if __name__ == "__main__":
    n = 0
    for nimi, f in sorted(globals().items()):
        if nimi.startswith("test_") and callable(f):
            f(); n += 1
    print(f"OK, {n} testi")
