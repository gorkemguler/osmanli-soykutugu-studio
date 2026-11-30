"""Tests for the 3-way Hijri / Rumi / Gregorian Ottoman calendar converter."""

import pytest
from soykutugu_studio.calendar_conv import convert_gregorian, convert_hijri, convert_rumi


def test_hijri_to_gregorian_1840_census():
    res = convert_hijri(29, "Z", 1256)
    assert res["is_range"] is False
    assert "1841" in res["miladi"]
    assert "Zilhicce 1256" in res["hicri"]
    assert "1256" in res["rumi"]


def test_hijri_range_gurre_and_evail():
    gurre = convert_hijri("gurre", "M", 1265)
    assert gurre["is_range"] is True
    assert gurre["start"]["jdn"] == gurre["end"]["jdn"]

    evail = convert_hijri("evail", "Ra", 1260)
    assert evail["is_range"] is True
    assert evail["end"]["jdn"] - evail["start"]["jdn"] == 9


def test_rumi_before_and_after_1917_reform():
    # Pre-reform: 1 Mart 1320 (Julian 1904-03-01 = Gregorian 1904-03-14)
    pre = convert_rumi(1, "Mart", 1320)
    assert pre["miladi_iso"] == "1904-03-14"

    # Post-reform: 1 Mart 1333 (1917-03-01)
    post = convert_rumi(1, "Mart", 1333)
    assert post["miladi_iso"] == "1917-03-01"


def test_gregorian_roundtrip():
    res = convert_gregorian("1839-07-01")
    assert res["miladi_iso"] == "1839-07-01"
    assert "1255" in res["hicri"]
    assert "1255" in res["rumi"]


def test_invalid_month_raises():
    with pytest.raises(ValueError):
        convert_hijri(10, "BilinmeyenAy", 1256)
