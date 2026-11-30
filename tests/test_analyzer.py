"""Tests for Kütük Duvarı analyzer and 1905 petition draft generator."""

from pathlib import Path

from soykutugu_studio.analyzer import analyze_project
from soykutugu_studio.parser import parse_json_payload

DEMO_JSON = Path(__file__).resolve().parents[1] / "examples" / "sentetik_proje_demo.json"


def test_analyze_demo_project():
    proj = parse_json_payload(DEMO_JSON.read_bytes())
    res = analyze_project(proj)

    assert res["total_people"] == 25
    assert res["max_generation"] == 6
    assert res["earliest_year"] == 1838
    assert "DEMİR" in res["surnames_paternal"]
    assert "ÇELİK" in res["surnames_maternal"]
    assert len(res["regions"]) == 2
    assert len(res["petitions_1905"]) == 2

    mudurlukler = [p["mudurluk"] for p in res["petitions_1905"]]
    assert any("Sivrihisar" in m for m in mudurlukler)
    assert any("Taşköprü" in m for m in mudurlukler)
    assert "1905 (Rûmî 1320)" in res["petitions_1905"][0]["draft_text"]
