"""Parsers for official e-Devlet Alt-Üst Soy Bilgisi PDF, JSON, and CSV exports."""

from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path
from typing import BinaryIO

from .models import DossierProject, PersonRow
from .text_utils import tr_title

DATE_RE = re.compile(r"\b\d{2}/\d{2}/\d{4}\b")
CHB_RE = re.compile(r"\b\d{1,4}-\d{1,5}-\d{1,4}\b")
MARITAL_SET = {"Evli", "Bekâr", "Bekar", "Dul", "Boşanmış", "Boşanmıs"}
STATUS_RE = re.compile(r"(Sağ|Ölümün Tespiti\s*-?|Ölüm\s+\d{2}/\d{2}/\d{4}|Ölüm\s*-)")

# Match start of a row in extracted e-Devlet text: e.g. "1 E Babasının ... "
ROW_START_RE = re.compile(r"(?m)^\s*(\d{1,3})\s+([EK])\s+(Kendisi|Babasının|Annesinin|Babası|Annesi)")


def extract_pdf_text(source: str | Path | bytes | BinaryIO) -> str:
    """Extract raw text from an e-Devlet Alt-Üst Soy Bilgisi PDF using pypdf."""
    from pypdf import PdfReader

    if isinstance(source, (str, Path)):
        reader = PdfReader(str(source))
    elif isinstance(source, bytes):
        reader = PdfReader(io.BytesIO(source))
    else:
        reader = PdfReader(source)

    chunks = []
    for page in reader.pages:
        txt = page.extract_text() or ""
        chunks.append(txt)
    return "\n".join(chunks)


def _clean_spaces(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _split_name_and_parents(segment: str) -> tuple[str, str, str, str, str]:
    """Heuristic splitter for e-Devlet middle columns when extracted as flat text.

    e-Devlet columns between Yakınlık and Doğum Tarihi:
      Adı | Soyadı | Baba Adı | Ana Adı | Doğum Yeri
    Handles multi-word names and '-' surnames gracefully.
    """
    tokens = segment.split()
    if len(tokens) < 4:
        padded = tokens + ["-"] * (5 - len(tokens))
        return padded[0], padded[1], padded[2], padded[3], padded[4]
    if len(tokens) == 5:
        return tokens[0], tokens[1], tokens[2], tokens[3], tokens[4]
    # If '-' appears near index 1 or 2, that's the pre-1934 missing surname marker
    if "-" in tokens[1:4]:
        dash_idx = tokens.index("-", 1, 4)
        ad = " ".join(tokens[:dash_idx])
        rest = tokens[dash_idx + 1 :]
        if len(rest) >= 3:
            baba = rest[0]
            ana = rest[1]
            dogum_yeri = " ".join(rest[2:])
            return ad, "-", baba, ana, dogum_yeri
    # Fallback: last token = doğum yeri, preceding 2 = baba & ana, earlier = ad & soyad
    dogum_yeri = tokens[-1]
    ana = tokens[-2]
    baba = tokens[-3]
    head = tokens[:-3]
    if len(head) == 1:
        return head[0], "-", baba, ana, dogum_yeri
    return " ".join(head[:-1]), head[-1], baba, ana, dogum_yeri


def parse_edevlet_text(raw_text: str) -> list[PersonRow]:
    """Parse extracted text from an official e-Devlet Alt-Üst Soy Bilgisi PDF."""
    # Remove repeating header/footer noise
    cleaned_lines = []
    skip_phrases = (
        "NÜFUS VE VATANDAŞLIK İŞLERİ",
        "ALT-ÜST SOY BİLGİSİ",
        "Sıra C Yakınlık",
        "Bu belge ",
        "www.turkiye.gov.tr",
        "Barkodlu Belge",
    )
    for line in raw_text.splitlines():
        st = line.strip()
        if not st or any(p in st for p in skip_phrases):
            continue
        cleaned_lines.append(st)

    joined = "\n".join(cleaned_lines)
    matches = list(ROW_START_RE.finditer(joined))
    if not matches:
        raise ValueError(
            "e-Devlet Alt-Üst Soy satırları bulunamadı. Lütfen resmi e-Devlet 'Alt-Üst Soy Bilgisi Sorgulama' PDF'ini "
            "veya yapılandırılmış JSON/CSV dosyasını yükleyin."
        )

    rows: list[PersonRow] = []
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(joined)
        block = _clean_spaces(joined[start:end])

        sira = int(m.group(1))
        sex = m.group(2)

        # Strip leading "<sira> <sex> "
        body = re.sub(r"^\d{1,3}\s+[EK]\s+", "", block, count=1)

        # Extract Yakınlık chain (consecutive Babasının/Annesinin/Babası/Annesi/Kendisi)
        yakinlik_m = re.match(
            r"^(Kendisi|(?:(?:Babasının|Annesinin|Babası|Annesi)\s*)+)",
            body,
        )
        yakinlik = _clean_spaces(yakinlik_m.group(1)) if yakinlik_m else "-"
        after_y = body[yakinlik_m.end() :].strip() if yakinlik_m else body

        # Locate birth date
        date_m = DATE_RE.search(after_y)
        dogum_tarihi = date_m.group(0) if date_m else "-"
        before_date = after_y[: date_m.start()].strip() if date_m else after_y
        after_date = after_y[date_m.end() :].strip() if date_m else ""

        ad, soyad, baba, ana, dogum_yeri = _split_name_and_parents(before_date)

        # Extract Cilt-Hane-BSN (CHB)
        chb_m = CHB_RE.search(after_date)
        chb = chb_m.group(0) if chb_m else "-"
        kutuk = after_date[: chb_m.start()].strip() if chb_m else "-"
        tail = after_date[chb_m.end() :].strip() if chb_m else after_date

        # Extract marital status and life status
        medeni = "-"
        for ms in MARITAL_SET:
            if re.search(rf"\b{re.escape(ms)}\b", tail):
                medeni = "Bekâr" if ms == "Bekar" else ms
                tail = re.sub(rf"\b{re.escape(ms)}\b", "", tail, count=1).strip()
                break

        status_m = STATUS_RE.search(tail)
        durum = _clean_spaces(status_m.group(1)) if status_m else (tail or "-")

        rows.append(
            PersonRow(
                sira=sira,
                c=sex,
                yakinlik=yakinlik,
                ad=ad,
                soyad=soyad,
                baba=baba,
                ana=ana,
                dogum_yeri=dogum_yeri,
                dogum_tarihi=dogum_tarihi,
                kutuk=kutuk or "-",
                chb=chb,
                medeni=medeni,
                durum=durum,
            )
        )

    rows.sort(key=lambda r: r.sira)
    return rows


def parse_json_payload(data: str | bytes | dict | list) -> DossierProject:
    """Load either a full DossierProject JSON or a simple {kisi, rows} / [rows] JSON."""
    if isinstance(data, (str, bytes)):
        obj = json.loads(data.decode("utf-8") if isinstance(data, bytes) else data)
    else:
        obj = data

    if isinstance(obj, list):
        rows = [PersonRow.model_validate(item) for item in obj]
        subject = _infer_subject_name(rows)
        return DossierProject(kisi=subject, rows=rows)

    if isinstance(obj, dict):
        if "rows" in obj:
            # Fill subject name if omitted
            if not obj.get("kisi"):
                tmp_rows = [PersonRow.model_validate(item) for item in obj["rows"]]
                obj = {**obj, "kisi": _infer_subject_name(tmp_rows)}
            return DossierProject.model_validate(obj)

    raise ValueError("JSON formatı tanınmadı: 'rows' listesi veya satır dizisi bekleniyor.")


def parse_csv_bytes(raw: bytes) -> DossierProject:
    """Parse UTF-8 (with optional BOM) CSV export into a DossierProject."""
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    rows: list[PersonRow] = []
    for idx, rec in enumerate(reader, start=1):
        norm = {k.strip().lower(): (v or "").strip() for k, v in rec.items() if k}
        rows.append(
            PersonRow(
                sira=int(norm.get("sira") or norm.get("sıra") or idx),
                c=norm.get("c") or norm.get("cinsiyet") or "E",
                yakinlik=norm.get("yakinlik") or norm.get("yakınlık") or "Kendisi",
                ad=norm.get("ad") or norm.get("adı") or "-",
                soyad=norm.get("soyad") or norm.get("soyadı") or "-",
                baba=norm.get("baba") or norm.get("baba_adi") or "-",
                ana=norm.get("ana") or norm.get("ana_adi") or "-",
                dogum_yeri=norm.get("dogum_yeri") or "-",
                dogum_tarihi=norm.get("dogum_tarihi") or "-",
                kutuk=norm.get("kutuk") or norm.get("kütük") or "-",
                chb=norm.get("chb") or norm.get("cilt_hane_bsn") or "-",
                medeni=norm.get("medeni") or "-",
                durum=norm.get("durum") or "-",
            )
        )
    if not rows:
        raise ValueError("CSV dosyasında geçerli satır bulunamadı.")
    return DossierProject(kisi=_infer_subject_name(rows), rows=rows)


def parse_edevlet_pdf(source: str | Path | bytes | BinaryIO) -> DossierProject:
    """End-to-end parse of an official e-Devlet Alt-Üst Soy Bilgisi PDF."""
    text = extract_pdf_text(source)
    rows = parse_edevlet_text(text)
    return DossierProject(kisi=_infer_subject_name(rows), rows=rows)


def _infer_subject_name(rows: list[PersonRow]) -> str:
    for r in rows:
        if r.side == "self":
            return tr_title(r.full_name)
    return tr_title(rows[-1].full_name) if rows else "Soykütüğü Araştırması"
