"""Genealogy & 'Kütük Duvarı' analyzer, BOA strategy recommender, and 1905 petition generator."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from .models import DossierProject, PersonRow
from .text_utils import tr_title, tr_upper


def analyze_project(project: DossierProject) -> dict[str, Any]:
    """Compute complete statistics, Kütük Duvarı roots, regional distribution, and 1905 petitions."""
    rows = project.rows
    if not rows:
        return {
            "subject": project.kisi,
            "total_people": 0,
            "max_generation": 0,
            "earliest_year": None,
            "paternal_count": 0,
            "maternal_count": 0,
            "surnames_paternal": [],
            "surnames_maternal": [],
            "regions": [],
            "kutuk_wall_paternal": [],
            "kutuk_wall_maternal": [],
            "petitions_1905": [],
            "boa_search_terms": [],
            "recommended_fonds": [],
        }

    years = [r.birth_year for r in rows if r.birth_year is not None]
    earliest_year = min(years) if years else None
    max_gen = max(r.generation for r in rows)

    paternal = [r for r in rows if r.side == "paternal"]
    maternal = [r for r in rows if r.side == "maternal"]
    subject_row = next((r for r in rows if r.side == "self"), rows[-1])

    def _surnames(group: list[PersonRow]) -> list[str]:
        seen = []
        for r in group:
            s = r.soyad.strip()
            if s and s not in {"-", "—"} and s not in seen:
                seen.append(s)
        return seen

    # Region distribution by İl / İlçe / Mahalle-Köy
    region_counter: Counter[str] = Counter()
    region_sides: dict[str, set[str]] = defaultdict(set)
    for r in rows:
        if r.kutuk and r.kutuk != "-":
            region_counter[r.kutuk] += 1
            if r.side in {"paternal", "maternal"}:
                region_sides[r.kutuk].add("Baba Tarafı" if r.side == "paternal" else "Anne Tarafı")

    regions = [
        {
            "kutuk": k,
            "count": c,
            "sides": sorted(region_sides[k]),
            "il": k.split("/")[0].strip() if "/" in k else k,
            "ilce": k.split("/")[1].strip() if len(k.split("/")) > 1 else "-",
            "koy": k.split("/")[2].strip() if len(k.split("/")) > 2 else "-",
        }
        for k, c in region_counter.most_common()
    ]

    # Identify Kütük Duvarı roots (leaf ancestors whose parents are NOT in the e-Devlet table)
    path_set = {r.lineage_path for r in rows}

    def _find_wall_roots(group: list[PersonRow]) -> list[dict[str, Any]]:
        roots = []
        for r in group:
            p = r.lineage_path
            father_exists = f"{p}-B" in path_set
            mother_exists = f"{p}-A" in path_set
            if not father_exists or not mother_exists:
                missing = []
                if not father_exists and r.baba not in {"-", ""}:
                    missing.append(f"Baba: {r.baba}")
                if not mother_exists and r.ana not in {"-", ""}:
                    missing.append(f"Ana: {r.ana}")
                roots.append(
                    {
                        "sira": r.sira,
                        "name": r.full_name,
                        "baba": r.baba,
                        "ana": r.ana,
                        "birth_year": r.birth_year,
                        "dogum_tarihi": r.dogum_tarihi,
                        "dogum_yeri": r.dogum_yeri,
                        "kutuk": r.kutuk,
                        "chb": r.chb,
                        "generation": r.generation,
                        "missing_parents": missing,
                    }
                )
        roots.sort(key=lambda x: (x["birth_year"] or 9999, x["sira"]))
        return roots

    wall_paternal = _find_wall_roots(paternal)
    wall_maternal = _find_wall_roots(maternal)

    # Group Cilt-Hâne pairs by İlçe Nüfus Müdürlüğü for 1905 Esas Defteri petitions
    petitions_by_district: dict[tuple[str, str], dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    district_ancestors: dict[tuple[str, str], list[str]] = defaultdict(list)

    for r in rows:
        il, ilce, koy = r.kutuk_parts
        cilt, hane = r.cilt_hane
        if il == "-" or ilce == "-" or cilt == "-" or hane == "-":
            continue
        # Prioritize oldest / wall ancestors and surname anchors
        if r.generation >= 4 or (r.birth_year and r.birth_year <= 1915):
            petitions_by_district[(il, ilce)][f"{koy} · Cilt {cilt}"].add(hane)
            if r.birth_year and r.birth_year <= 1885:
                district_ancestors[(il, ilce)].append(f"{r.full_name} ({r.birth_year}, b. {r.baba}, {r.chb})")

    petitions_1905 = []
    for (il, ilce), village_map in sorted(petitions_by_district.items()):
        cilt_hane_lines = []
        for village_cilt, hanes in sorted(village_map.items()):
            sorted_hanes = sorted(hanes, key=lambda h: int(h) if h.isdigit() else 99999)
            cilt_hane_lines.append(f"{village_cilt} · Hâne {', '.join(sorted_hanes)}")
        summary_str = "; ".join(cilt_hane_lines)
        draft_text = (
            f"T.C. {tr_upper(il)} VALİLİĞİ — {tr_upper(ilce)} İLÇE NÜFUS MÜDÜRLÜĞÜ'NE\n\n"
            f"Konu: 1905 (Rûmî 1320) Esas Nüfus Defteri kapalı kayıtları ve sülâle/lakap bilgisi talebi.\n\n"
            f"e-Devlet Alt-Üst Soy Belgemde kayıtlı bulunan ve kütüğü {summary_str} olan üst soyuma ait "
            f"1905 (Rûmî 1320) Esas Nüfus Defteri kapalı kayıtlarının; özellikle hâne başındaki eski "
            f"Osmanlıca lakap/sülâle adı ile e-Devlet ekranında görünmeyen bir önceki kuşak baba/ana "
            f"adlarının incelenerek tarafıma vukuatlı suret / bilgi verilmesini saygılarımla arz ederim."
        )
        petitions_1905.append(
            {
                "il": il,
                "ilce": ilce,
                "mudurluk": f"{il} / {ilce} İlçe Nüfus Müdürlüğü",
                "targets": cilt_hane_lines,
                "key_ancestors": district_ancestors[(il, ilce)][:5],
                "draft_text": draft_text,
            }
        )

    # Generate recommended BOA search keywords (deduplicated villages + birthplaces + districts)
    search_terms: list[str] = []
    for r in rows:
        il, ilce, koy = r.kutuk_parts
        clean_koy = koy.replace("MAHALLESİ", "").replace("KÖYÜ", "").strip()
        for cand in (clean_koy, r.dogum_yeri.strip(), ilce):
            if cand and cand not in {"-", "KÖYÜ", "MERKEZ"} and len(cand) >= 3:
                title = tr_title(cand)
                if title not in search_terms:
                    search_terms.append(title)

    recommended_fonds = [
        {
            "fon": "NFS.d",
            "donem": "1831–1845 (H. 1246–1261)",
            "amac": "İlk Osmanlı Müslim nüfus sayımları — hâne numarası, baba adı, eşkâl, yaş ve lakaplar.",
        },
        {
            "fon": "ML.VRD.TMT.d",
            "donem": "1844–1845 (H. 1260–1261)",
            "amac": "Temettuat (gelir-vergi) defterleri — hâne bazlı tarla, bağ, hayvan, meslek, yıllık kuruş geliri ve köy mühürleri.",
        },
        {
            "fon": "A.}DVN. / MVL / C..EV..",
            "donem": "1750–1875",
            "amac": "Köy mahzarları (imzalı dilekçeler), cami/vakıf beratları, padişah hatt-ı hümâyûnları ve vergi yazışmaları.",
        },
        {
            "fon": "TT.d / MAD.d",
            "donem": "1500–1700",
            "amac": "Tapu Tahrir ve Avârız defterleri — köyün 16.–17. yüzyıldaki eski adı, aşiret/cemaat kökeni ve hâne sayısı.",
        },
    ]

    return {
        "subject": subject_row.full_name if subject_row else project.kisi,
        "subject_kutuk": subject_row.kutuk if subject_row else "-",
        "total_people": len(rows),
        "max_generation": max_gen,
        "earliest_year": earliest_year,
        "paternal_count": len(paternal),
        "maternal_count": len(maternal),
        "surnames_paternal": _surnames(paternal),
        "surnames_maternal": _surnames(maternal),
        "regions": regions,
        "kutuk_wall_paternal": wall_paternal,
        "kutuk_wall_maternal": wall_maternal,
        "petitions_1905": petitions_1905,
        "boa_search_terms": search_terms[:16],
        "recommended_fonds": recommended_fonds,
    }
