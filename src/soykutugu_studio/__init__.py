"""Osmanlı Soykütüğü Stüdyosu — Local-first Turkish genealogy & Ottoman archival research engine."""

from .models import (
    ArchivalFinding,
    DossierProject,
    EsatisItem,
    EvidencePlate,
    OriginSection,
    PersonRow,
)

__version__ = "1.0.0"

__all__ = [
    "__version__",
    "PersonRow",
    "EvidencePlate",
    "ArchivalFinding",
    "OriginSection",
    "EsatisItem",
    "DossierProject",
]
