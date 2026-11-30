"""Tests for e-Devlet text, JSON, and CSV parsers."""

from pathlib import Path
import pytest

from soykutugu_studio.parser import parse_csv_bytes, parse_edevlet_text, parse_json_payload

DEMO_JSON = Path(__file__).resolve().parents[1] / "examples" / "sentetik_proje_demo.json"


def test_parse_demo_json():
    proj = parse_json_payload(DEMO_JSON.read_bytes())
    assert len(proj.rows) == 25
    assert proj.rows[0].ad == "SÜLEYMAN"
    assert proj.rows[0].birth_year == 1838
    assert proj.rows[-1].side == "self"


def test_parse_synthetic_edevlet_text():
    sample_text = """
    NÜFUS VE VATANDAŞLIK İŞLERİ GENEL MÜDÜRLÜĞÜ
    ALT-ÜST SOY BİLGİSİ SORGULAMA
    1 E Babasının Babası MEHMET DEMİR SÜLEYMAN HASİBE SİVRİHİSAR 12/05/1936 Eskişehir/Sivrihisar/KAYMAZ MAHALLESİ 14-42-21 Evli Ölüm 08/02/2008
    2 E Babası KEMAL DEMİR MEHMET ZEYNEP ESKİŞEHİR 10/02/1968 Eskişehir/Sivrihisar/KAYMAZ MAHALLESİ 14-42-35 Evli Sağ
    3 E Kendisi ALİ DEMİR KEMAL SEVGİ ESKİŞEHİR 15/05/1996 Eskişehir/Sivrihisar/KAYMAZ MAHALLESİ 14-42-44 Bekâr Sağ
    """
    rows = parse_edevlet_text(sample_text)
    assert len(rows) == 3
    assert rows[0].ad == "MEHMET" and rows[0].soyad == "DEMİR"
    assert rows[0].baba == "SÜLEYMAN" and rows[0].ana == "HASİBE"
    assert rows[0].chb == "14-42-21"
    assert rows[0].durum == "Ölüm 08/02/2008"
    assert rows[2].side == "self" and rows[2].durum == "Sağ"


def test_parse_csv_bytes():
    csv_data = (
        "sira,c,yakinlik,ad,soyad,baba,ana,dogum_yeri,dogum_tarihi,kutuk,chb,medeni,durum\n"
        "1,E,Babası,KEMAL,DEMİR,MEHMET,ZEYNEP,ESKİŞEHİR,10/02/1968,Eskişehir/Sivrihisar/KAYMAZ MAHALLESİ,14-42-35,Evli,Sağ\n"
        "2,E,Kendisi,ALİ,DEMİR,KEMAL,SEVGİ,ESKİŞEHİR,15/05/1996,Eskişehir/Sivrihisar/KAYMAZ MAHALLESİ,14-42-44,Bekâr,Sağ\n"
    ).encode("utf-8")
    proj = parse_csv_bytes(csv_data)
    assert len(proj.rows) == 2
    assert "Ali Demir" in proj.kisi


def test_parse_empty_text_raises():
    with pytest.raises(ValueError):
        parse_edevlet_text("Geçersiz boş metin")
