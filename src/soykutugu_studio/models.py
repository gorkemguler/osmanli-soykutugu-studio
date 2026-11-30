"""Data models for e-Devlet genealogy trees, archival evidence, and PDF dossiers."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


ConfidenceLevel = Literal[
    "KESİN KANIT",
    "ÇOK GÜÇLÜ EŞLEŞME",
    "GÜÇLÜ ADAY",
    "1905 KÖPRÜSÜ",
    "KÖY/AŞİRET KANITI",
]


class PersonRow(BaseModel):
    """Single row from an official e-Devlet Alt-Üst Soy Bilgisi document."""

    sira: int = Field(..., ge=1, description="Satır numarası")
    c: str = Field(..., description="Cinsiyet (E / K)")
    yakinlik: str = Field(..., description="Yakınlık derecesi (ör. Kendisi, Babası, Annesinin Babası)")
    ad: str = Field(..., description="Adı")
    soyad: str = Field(default="-", description="Soyadı (1934 öncesi ölenlerde '-')")
    baba: str = Field(default="-", description="Baba adı")
    ana: str = Field(default="-", description="Ana adı")
    dogum_yeri: str = Field(default="-", description="Doğum yeri")
    dogum_tarihi: str = Field(default="-", description="Doğum tarihi (GG/AA/YYYY)")
    kutuk: str = Field(default="-", description="İl/İlçe/Mahalle-Köy kütüğü")
    chb: str = Field(default="-", description="Cilt-Hâne-BSN (ör. 27-85-1)")
    medeni: str = Field(default="-", description="Medeni hâli")
    durum: str = Field(default="-", description="Sağ / Ölüm GG/AA/YYYY")

    @property
    def full_name(self) -> str:
        if not self.soyad or self.soyad.strip() in {"-", "—"}:
            return self.ad.strip()
        return f"{self.ad.strip()} {self.soyad.strip()}"

    @property
    def birth_year(self) -> Optional[int]:
        if not self.dogum_tarihi:
            return None
        parts = self.dogum_tarihi.strip().replace(".", "/").split("/")
        for p in reversed(parts):
            if len(p) == 4 and p.isdigit():
                yr = int(p)
                if 1500 <= yr <= 2100:
                    return yr
        return None

    @property
    def generation(self) -> int:
        y = self.yakinlik.strip().lower()
        if y == "kendisi":
            return 1
        tokens = [t for t in y.split() if t.startswith(("baba", "anne"))]
        return max(2, len(tokens) + 1)

    @property
    def side(self) -> Literal["self", "paternal", "maternal", "other"]:
        y = self.yakinlik.strip().lower()
        if y == "kendisi":
            return "self"
        if y.startswith("baba"):
            return "paternal"
        if y.startswith("anne"):
            return "maternal"
        return "other"

    @property
    def lineage_path(self) -> str:
        """Compact binary path like '', 'B', 'A', 'B-A-B-B-B-B'."""
        y = self.yakinlik.strip().lower()
        if y == "kendisi":
            return ""
        steps = []
        for token in y.split():
            if token.startswith("baba"):
                steps.append("B")
            elif token.startswith("anne"):
                steps.append("A")
        return "-".join(steps)

    @property
    def kutuk_parts(self) -> tuple[str, str, str]:
        parts = [p.strip() for p in self.kutuk.split("/") if p.strip()]
        if len(parts) >= 3:
            return parts[0], parts[1], parts[2]
        if len(parts) == 2:
            return parts[0], parts[1], "-"
        if len(parts) == 1:
            return parts[0], "-", "-"
        return "-", "-", "-"

    @property
    def cilt_hane(self) -> tuple[str, str]:
        parts = [p.strip() for p in self.chb.split("-") if p.strip()]
        if len(parts) >= 2:
            return parts[0], parts[1]
        return "-", "-"


class ArchivalFinding(BaseModel):
    """Single verified BOA archival discovery card."""

    title: str
    confidence: ConfidenceLevel = "KESİN KANIT"
    boa_ref: str = ""
    date_label: str = ""
    summary: str
    accent: Literal["burgundy", "gold"] = "burgundy"


class EvidencePlate(BaseModel):
    """1:1 archival image plate with Ottoman paleography caption."""

    code: str = Field(..., description="Levha kodu (ör. L01)")
    title: str
    boa_ref: str
    image_path: str
    caption: str
    section: Literal["paternal", "maternal", "origins", "general"] = "general"


class OriginSection(BaseModel):
    """Historical origin / migration period card."""

    title: str
    body: str
    accent: Literal["burgundy", "gold", "green", "blue"] = "burgundy"


class EsatisItem(BaseModel):
    """Budget-friendly BOA e-Satış Mi entry."""

    fon_no: str
    tarih: str
    mi_list: str
    reason: str


class DossierProject(BaseModel):
    """Complete genealogy research project used by Web Studio, CLI, and PDF Engine."""

    kisi: str
    subtitle: str = "e-Devlet Alt-Üst Soy Analizi & Osmanlı Arşivi (BOA) Soykütüğü Raporu"
    date_span: str = "1831 – 2026"
    highlight_title: str = "Araştırmanın Öne Çıkan Özeti"
    highlight_body: str = ""
    rows: list[PersonRow] = Field(default_factory=list)
    findings: list[ArchivalFinding] = Field(default_factory=list)
    plates: list[EvidencePlate] = Field(default_factory=list)
    origins: list[OriginSection] = Field(default_factory=list)
    origins_summary: str = ""
    esatis_items: list[EsatisItem] = Field(default_factory=list)
    paternal_archival_notes: dict[str, str] = Field(default_factory=dict)
    maternal_archival_notes: dict[str, str] = Field(default_factory=dict)
