"""Three-way Ottoman calendar converter: Hijri (Kamerî) <-> Rumi (Malî) <-> Gregorian (Milâdî).

Supports Ottoman month abbreviations (M, S, Ra, R, Ca, C, B, Ş, N, L, Za, Z),
range terms (Gurre, Evâ'il, Evâsıt, Evâhir, Selh), and the 1 March 1333 (1917)
Rumi calendar reform (Julian before reform, Gregorian after reform).
"""

from __future__ import annotations

import datetime
from typing import Any

TTK_URL = "https://www.ttk.gov.tr/tarih-cevirme-kilavuzu/"

HICRI_AY_ADLARI = [
    "", "Muharrem", "Safer", "Rebîülevvel", "Rebîülâhir",
    "Cemâziyelevvel", "Cemâziyelâhir", "Receb", "Şa‘bân",
    "Ramazân", "Şevvâl", "Zilkade", "Zilhicce",
]

HICRI_AYLAR = {
    "m": 1, "muharrem": 1, "1": 1,
    "s": 2, "safer": 2, "2": 2,
    "ra": 3, "rebiulevvel": 3, "rebîülevvel": 3, "3": 3,
    "r": 4, "rebiulahir": 4, "rebîülâhir": 4, "4": 4,
    "ca": 5, "cemaziyelevvel": 5, "cemâziyelevvel": 5, "5": 5,
    "c": 6, "cemaziyelahir": 6, "cemâziyelâhir": 6, "6": 6,
    "b": 7, "receb": 7, "recep": 7, "7": 7,
    "ş": 8, "saban": 8, "şaban": 8, "şa'ban": 8, "şa‘bân": 8, "8": 8,
    "n": 9, "ramazan": 9, "ramazân": 9, "9": 9,
    "l": 10, "sevval": 10, "şevval": 10, "şevvâl": 10, "10": 10,
    "za": 11, "zilkade": 11, "11": 11,
    "z": 12, "zilhicce": 12, "12": 12,
}

RUMI_AY_ADLARI = {
    1: "Kânûn-ı Sânî (Ocak)", 2: "Şubat", 3: "Mart", 4: "Nisan",
    5: "Mayıs", 6: "Haziran", 7: "Temmuz", 8: "Ağustos",
    9: "Eylül", 10: "Teşrîn-i Evvel (Ekim)", 11: "Teşrîn-i Sânî (Kasım)", 12: "Kânûn-ı Evvel (Aralık)",
}

RUMI_AYLAR = {
    "mart": 3, "3": 3,
    "nisan": 4, "4": 4,
    "mayis": 5, "mayıs": 5, "5": 5,
    "haziran": 6, "6": 6,
    "temmuz": 7, "7": 7,
    "agustos": 8, "ağustos": 8, "8": 8,
    "eylul": 9, "eylül": 9, "9": 9,
    "tesrinievvel": 10, "teşrinievvel": 10, "ekim": 10, "10": 10,
    "tesrinisani": 11, "teşrinisani": 11, "kasim": 11, "kasım": 11, "11": 11,
    "kanunuevvel": 12, "kânûnuevvel": 12, "kanunievvel": 12, "aralik": 12, "aralık": 12, "12": 12,
    "kanunusani": 1, "kânûnusânî": 1, "kanunisani": 1, "ocak": 1, "1": 1,
    "subat": 2, "şubat": 2, "2": 2,
}

TR_AYLAR = [
    "", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
]
TR_GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]

RANGE_TERMS = {
    "gurre": (1, 1, "Gurre (Ayın 1. günü)"),
    "evail": (1, 10, "Evâ'il (Ayın ilk 10 günü)"),
    "evâil": (1, 10, "Evâ'il (Ayın ilk 10 günü)"),
    "evâ'il": (1, 10, "Evâ'il (Ayın ilk 10 günü)"),
    "evasit": (11, 20, "Evâsıt (Ayın orta 10 günü)"),
    "evâsıt": (11, 20, "Evâsıt (Ayın orta 10 günü)"),
    "evahir": (21, 29, "Evâhir (Ayın son 10 günü)"),
    "evâhir": (21, 29, "Evâhir (Ayın son 10 günü)"),
    "selh": (29, 30, "Selh (Ayın son günü)"),
}


def hijri_to_jdn(year: int, month: int, day: int) -> int:
    return (
        day
        + (295001 * (month - 1) + 9900) // 10000
        + (year - 1) * 354
        + (3 + 11 * year) // 30
        + 1948439
    )


def jdn_to_hijri(jdn: int) -> tuple[int, int, int]:
    l = jdn - 1948440 + 10632
    n = (l - 1) // 10631
    l = l - 10631 * n + 354
    j = ((10985 - l) // 5316) * ((50 * l) // 17719) + (l // 5670) * ((43 * l) // 15238)
    l = l - ((30 - j) // 15) * ((17719 * j) // 50) - (j // 16) * ((15238 * j) // 43) + 29
    month = (24 * l) // 709
    day = l - (709 * month) // 24
    year = 30 * n + j - 30
    return year, month, day


def gregorian_to_jdn(year: int, month: int, day: int) -> int:
    a = (14 - month) // 12
    y = year + 4800 - a
    m = month + 12 * a - 3
    return day + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045


def jdn_to_gregorian(jdn: int) -> datetime.date:
    a = jdn + 32044
    b = (4 * a + 3) // 146097
    c = a - (146097 * b) // 4
    d = (4 * c + 3) // 1461
    e = c - (1461 * d) // 4
    m = (5 * e + 2) // 153
    day = e - (153 * m + 2) // 5 + 1
    month = m + 3 - 12 * (m // 10)
    year = 100 * b + d - 4800 + (m // 10)
    return datetime.date(year, month, day)


def julian_to_jdn(year: int, month: int, day: int) -> int:
    a = (14 - month) // 12
    y = year + 4800 - a
    m = month + 12 * a - 3
    return day + (153 * m + 2) // 5 + 365 * y + y // 4 - 32083


def jdn_to_julian(jdn: int) -> tuple[int, int, int]:
    b = 0
    c = jdn + 32082
    d = (4 * c + 3) // 1461
    e = c - (1461 * d) // 4
    m = (5 * e + 2) // 153
    day = e - (153 * m + 2) // 5 + 1
    month = m + 3 - 12 * (m // 10)
    year = b * 100 + d - 4800 + (m // 10)
    return year, month, day


def rumi_to_jdn(year: int, month: int, day: int) -> int:
    # 1 Mart 1333 (1917) Takvim Islahı sonrası Rûmî = Gregoryen + 584 (Ocak-Şubat 1334 sonrası yılbaşı 1 Ocak)
    if (year > 1333) or (year == 1333 and month >= 3):
        greg_year = year + 584
        return gregorian_to_jdn(greg_year, month, day)
    # 1333 öncesi: Rûmî yıl Mart'ta başlar, Jülyen gün sayısı kullanılır
    jul_year = year + 584 if month >= 3 else year + 585
    return julian_to_jdn(jul_year, month, day)


def jdn_to_rumi(jdn: int) -> tuple[int, int, int]:
    reform_jdn = gregorian_to_jdn(1917, 3, 1)
    if jdn >= reform_jdn:
        g = jdn_to_gregorian(jdn)
        rumi_year = g.year - 584
        return rumi_year, g.month, g.day
    jy, jm, jd = jdn_to_julian(jdn)
    rumi_year = jy - 584 if jm >= 3 else jy - 585
    return rumi_year, jm, jd


def format_triple_from_jdn(jdn: int) -> dict[str, Any]:
    g = jdn_to_gregorian(jdn)
    hy, hm, hd = jdn_to_hijri(jdn)
    ry, rm, rd = jdn_to_rumi(jdn)
    return {
        "jdn": jdn,
        "miladi_iso": g.isoformat(),
        "miladi": f"{g.day:02d} {TR_AYLAR[g.month]} {g.year} ({TR_GUNLER[g.weekday()]})",
        "hicri": f"{hd:02d} {HICRI_AY_ADLARI[hm]} {hy}",
        "rumi": f"{rd:02d} {RUMI_AY_ADLARI[rm]} {ry}",
        "ttk_url": TTK_URL,
    }


def convert_hijri(day_or_term: str | int, month_str: str | int, year: int) -> dict[str, Any]:
    key = str(month_str).strip().lower()
    if key not in HICRI_AYLAR:
        raise ValueError(f"Tanınmayan Hicrî ay: '{month_str}'. Örnek: M, S, Ra, R, Ca, C, B, Ş, N, L, Za, Z veya 1–12.")
    month = HICRI_AYLAR[key]
    term_key = str(day_or_term).strip().lower()
    if term_key in RANGE_TERMS:
        d1, d2, label = RANGE_TERMS[term_key]
        start = format_triple_from_jdn(hijri_to_jdn(year, month, d1))
        end = format_triple_from_jdn(hijri_to_jdn(year, month, d2))
        return {
            "input": f"{label} · {HICRI_AY_ADLARI[month]} {year}",
            "is_range": True,
            "start": start,
            "end": end,
            "miladi": f"{start['miladi']} — {end['miladi']}",
            "hicri": f"{d1:02d}–{d2:02d} {HICRI_AY_ADLARI[month]} {year}",
            "rumi": f"{start['rumi']} — {end['rumi']}",
            "ttk_url": TTK_URL,
        }
    day = int(day_or_term)
    if not (1 <= day <= 30):
        raise ValueError("Hicrî gün 1–30 arasında olmalıdır.")
    res = format_triple_from_jdn(hijri_to_jdn(year, month, day))
    res["input"] = f"Hicrî {day:02d} {HICRI_AY_ADLARI[month]} {year}"
    res["is_range"] = False
    return res


def convert_rumi(day: int, month_str: str | int, year: int) -> dict[str, Any]:
    key = str(month_str).strip().lower().replace("-", "").replace(" ", "")
    if key not in RUMI_AYLAR:
        raise ValueError(f"Tanınmayan Rûmî ay: '{month_str}'. Örnek: Mart, Kanunuevvel, Tesrinisani veya 1–12.")
    month = RUMI_AYLAR[key]
    if not (1 <= int(day) <= 31):
        raise ValueError("Rûmî gün 1–31 arasında olmalıdır.")
    res = format_triple_from_jdn(rumi_to_jdn(int(year), month, int(day)))
    res["input"] = f"Rûmî {int(day):02d} {RUMI_AY_ADLARI[month]} {year}"
    res["is_range"] = False
    return res


def convert_gregorian(iso_or_dmy: str) -> dict[str, Any]:
    s = iso_or_dmy.strip()
    if "-" in s and len(s.split("-")[0]) == 4:
        y, m, d = [int(x) for x in s.split("-")]
    else:
        sep = "/" if "/" in s else "."
        parts = [int(x) for x in s.split(sep)]
        if len(parts) != 3:
            raise ValueError("Milâdî tarih YYYY-AA-GG veya GG/AA/YYYY biçiminde olmalıdır.")
        d, m, y = parts
    # Validate real calendar date
    datetime.date(y, m, d)
    res = format_triple_from_jdn(gregorian_to_jdn(y, m, d))
    res["input"] = f"Milâdî {d:02d}/{m:02d}/{y}"
    res["is_range"] = False
    return res
