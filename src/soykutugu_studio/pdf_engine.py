"""Publication-grade luxury A4 PDF report generator & Ghostscript visual QA rasterizer."""

from __future__ import annotations

import base64
import html as html_lib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from .analyzer import analyze_project
from .models import DossierProject, PersonRow
from .svg_pedigree import build_side_svg
from .text_utils import tr_title


def _esc(text: str) -> str:
    return html_lib.escape(str(text or ""))


def _badge_cls(conf: str) -> str:
    c = conf.upper()
    if "KESİN" in c:
        return "b-kesin"
    if "ÇOK GÜÇLÜ" in c or "ÇİFT" in c:
        return "b-guclu"
    if "1905" in c:
        return "b-edev"
    return "b-iz"


def _embed_image_src(image_path: str, base_dir: Path | None = None) -> str:
    p = Path(image_path)
    if not p.is_absolute() and base_dir is not None:
        p = (base_dir / p).resolve()
    if not p.exists():
        return ""
    mime = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _short_kutuk(k: str) -> str:
    parts = [p.strip() for p in k.split("/") if p.strip()]
    if len(parts) >= 3:
        koy = tr_title(parts[2].replace("MAHALLESİ", "").replace("KÖYÜ", "").strip())
        return f"{koy} ({parts[1][:4]}.)"
    return k


def _short_durum(d: str) -> str:
    return (
        d.replace("Ölümün Tespiti -", "Ölüm Tespiti")
         .replace("Ölüm -", "Ö. (tarihsiz)")
         .replace("Ölüm ", "Ö. ")
    )


def _short_yakinlik(r: PersonRow) -> str:
    if r.side == "self":
        return "1. Kuşak · Kendisi"
    lbl = "Baba" if r.side == "paternal" else ("Anne" if r.side == "maternal" else "Diğer")
    return f"{r.generation}. Kuşak · {lbl} ({r.lineage_path})"


def render_report_html(
    project: DossierProject,
    base_dir: Path | None = None,
) -> str:
    """Build self-contained publication-grade A4 HTML for any DossierProject."""
    stats = analyze_project(project)
    svg_baba = build_side_svg(project, side="paternal")
    svg_anne = build_side_svg(project, side="maternal")

    pat_surnames = " · ".join(stats["surnames_paternal"]) or "—"
    mat_surnames = " · ".join(stats["surnames_maternal"]) or "—"
    earliest = str(stats["earliest_year"]) if stats["earliest_year"] else "—"

    highlight_body = project.highlight_body.strip() or (
        f"Bu dosya, <strong>{_esc(project.kisi)}</strong> için resmi e-Devlet Alt-Üst Soy Belgesi'ndeki "
        f"<strong>{stats['total_people']} kişilik ({stats['max_generation']} kuşak)</strong> kütük verilerini analiz ederek "
        f"en eski <strong>{earliest}</strong> yılına kadar kütük duvarını, baba/anne soy ağaçlarını, "
        f"Devlet Arşivleri (BOA) tarama stratejisini ve <strong>{len(stats['petitions_1905'])} İlçe Nüfus Müdürlüğü</strong> "
        f"için 1905 (Rûmî 1320) Esas Defteri dilekçe taslaklarını bir araya getirmektedir."
    )

    # Finding cards
    finding_cards_html = ""
    if project.findings:
        cards = []
        for idx, fnd in enumerate(project.findings, start=1):
            top_cls = " gold-top" if fnd.accent == "gold" else ""
            ref_str = f" · <code>{_esc(fnd.boa_ref)}</code>" if fnd.boa_ref else ""
            cards.append(
                f'<div class="finding-card{top_cls}">'
                f'<div class="finding-title">{idx}. {_esc(fnd.title)} '
                f'<span class="badge {_badge_cls(fnd.confidence)}">{_esc(fnd.confidence)}</span></div>'
                f'<p>{_esc(fnd.summary)}{ref_str}</p>'
                f'</div>'
            )
        finding_cards_html = f'<div class="findings-grid">{"".join(cards)}</div>'

    # Regions table
    region_rows_html = []
    for reg in stats["regions"][:8]:
        sides = ", ".join(reg["sides"]) if reg["sides"] else "Kendisi"
        region_rows_html.append(
            f"<tr>"
            f"<td><strong>{_esc(reg['il'])} / {_esc(reg['ilce'])}</strong></td>"
            f"<td>{_esc(reg['koy'])}</td>"
            f"<td>{_esc(sides)}</td>"
            f"<td style='text-align:center;font-weight:700;'>{reg['count']}</td>"
            f"</tr>"
        )

    # Wall root tables
    def _wall_table(roots: list[dict], notes: dict[str, str]) -> str:
        if not roots:
            return "<p style='color:#666;'>Bu kolda kütük duvarı kaydı bulunamadı.</p>"
        trs = []
        for item in roots[:8]:
            trs.append(
                f"<tr>"
                f"<td><strong>{_esc(item['name'])}</strong><br><span style='color:#666;'>{item['generation']}. Kuşak · {_esc(item['dogum_tarihi'])}</span></td>"
                f"<td>Baba: <strong>{_esc(item['baba'])}</strong><br>Ana: {_esc(item['ana'])}</td>"
                f"<td>{_esc(_short_kutuk(item['kutuk']))}<br><code>{_esc(item['chb'])}</code></td>"
                f"<td>{_esc(', '.join(item['missing_parents']) or 'Üst kuşak açık')}</td>"
                f"</tr>"
            )
        return (
            "<table><thead><tr>"
            "<th style='width:27%;'>En Eski e-Devlet Atası</th>"
            "<th style='width:24%;'>Anne / Baba Kaydı</th>"
            "<th style='width:24%;'>Kütük &amp; C-H-B</th>"
            "<th style='width:25%;'>1905 / BOA Hedefi</th>"
            "</tr></thead><tbody>" + "".join(trs) + "</tbody></table>"
        )

    # Evidence plates pages (2 plates per page cleanly)
    plates_sections_html = []
    valid_plates = [p for p in project.plates if _embed_image_src(p.image_path, base_dir)]
    for i in range(0, len(valid_plates), 2):
        chunk = valid_plates[i : i + 2]
        codes = " · ".join(p.code for p in chunk)
        blocks = []
        for pl in chunk:
            src = _embed_image_src(pl.image_path, base_dir)
            blocks.append(
                f'<div class="plate">'
                f'<div class="plate-head">'
                f'<span class="plate-title">Levha {_esc(pl.code)} · {_esc(pl.title)}</span>'
                f'<span class="plate-ref">{_esc(pl.boa_ref)}</span>'
                f'</div>'
                f'<img src="{src}" style="max-height:92mm;" alt="{_esc(pl.title)}"/>'
                f'<div class="plate-cap">{_esc(pl.caption)}</div>'
                f'</div>'
            )
        plates_sections_html.append(
            f'<section class="page-break">'
            f'<div class="sec-head">'
            f'<div><span class="sec-num">1:1 Arşiv Kanıt Levhaları</span>'
            f'<h2>Osmanlıca Belge Kesitleri &amp; Paleografi Notları</h2></div>'
            f'<span class="sec-tag">Levha {_esc(codes)}</span>'
            f'</div>'
            f'{"".join(blocks)}'
            f'</section>'
        )

    # Origins section (optional)
    origins_section_html = ""
    if project.origins:
        cards = []
        for idx, org in enumerate(project.origins, start=1):
            acc = f" {org.accent}" if org.accent != "burgundy" else ""
            cards.append(
                f'<div class="origin-card{acc}">'
                f'<h4>{idx}. {_esc(org.title)}</h4>'
                f'<p>{_esc(org.body)}</p>'
                f'</div>'
            )
        summary_box = (
            f'<div class="callout crimson" style="margin-top:2.5mm;">'
            f'<div class="callout-title">Köken &amp; Yerleşim Özeti</div>'
            f'{_esc(project.origins_summary)}</div>'
            if project.origins_summary
            else ""
        )
        origins_section_html = (
            f'<section class="page-break">'
            f'<div class="sec-head">'
            f'<div><span class="sec-num">Tarihî Köken &amp; Göç Atlası</span>'
            f'<h2>Bölge Tarihi, Yerleşim Katmanları &amp; Köken Değerlendirmesi</h2></div>'
            f'<span class="sec-tag">Tarihsel Çerçeve</span>'
            f'</div>'
            f'<div class="origin-grid">{"".join(cards)}</div>'
            f'{summary_box}'
            f'</section>'
        )

    # Full e-Devlet table rows
    edev_trs = []
    for r in project.rows:
        row_cls = "row-self" if r.side == "self" else ("row-baba" if r.side == "paternal" else "row-anne")
        edev_trs.append(
            f'<tr class="{row_cls}">'
            f'<td class="c-num">{r.sira}</td>'
            f'<td class="c-sex">{_esc(r.c)}</td>'
            f'<td><strong>{_esc(r.full_name)}</strong></td>'
            f'<td>{_esc(r.baba)} / {_esc(r.ana)}</td>'
            f'<td>{_esc(r.dogum_yeri)} · {_esc(r.dogum_tarihi)}</td>'
            f'<td>{_esc(_short_kutuk(r.kutuk))}</td>'
            f'<td class="c-chb">{_esc(r.chb)}</td>'
            f'<td>{_esc(_short_durum(r.durum))}</td>'
            f'<td class="c-rel">{_esc(_short_yakinlik(r))}</td>'
            f'</tr>'
        )

    # e-Satış table
    esatis_html = ""
    if project.esatis_items:
        etrs = [
            f"<tr><td><strong><code>{_esc(it.fon_no)}</code></strong></td>"
            f"<td>{_esc(it.tarih)}</td>"
            f"<td><code>{_esc(it.mi_list)}</code></td>"
            f"<td>{_esc(it.reason)}</td></tr>"
            for it in project.esatis_items
        ]
        esatis_html = (
            '<h3>1. Bütçeli BOA e-Satış Sipariş Listesi (Nokta Atışı <code>Mi</code> Pozları)</h3>'
            '<table><thead><tr><th style="width:22%;">BOA Fon / Defter</th><th style="width:13%;">Tarih</th>'
            '<th style="width:19%;">Önerilen Mi</th><th style="width:46%;">İçerik ve Öncelik</th></tr></thead>'
            '<tbody>' + "".join(etrs) + '</tbody></table>'
        )
    else:
        ftrs = [
            f"<tr><td><strong><code>{_esc(f['fon'])}</code></strong></td>"
            f"<td>{_esc(f['donem'])}</td>"
            f"<td>{_esc(f['amac'])}</td></tr>"
            for f in stats["recommended_fonds"]
        ]
        esatis_html = (
            '<h3>1. Önerilen Devlet Arşivleri (BOA) Defter Serileri</h3>'
            '<table><thead><tr><th style="width:22%;">Fon Kodu</th><th style="width:22%;">Dönem</th>'
            '<th style="width:56%;">Araştırma Amacı</th></tr></thead>'
            '<tbody>' + "".join(ftrs) + '</tbody></table>'
        )

    # 1905 Petitions table + sample draft
    pet_trs = []
    for idx, pet in enumerate(stats["petitions_1905"], start=1):
        targets_html = "<br>".join(_esc(t) for t in pet["targets"])
        anc_html = "<br>".join(_esc(a) for a in pet["key_ancestors"][:3]) or "Üst soy lakap/baba adı doğrulaması"
        pet_trs.append(
            f"<tr><td><strong>{idx}. {_esc(pet['mudurluk'])}</strong></td>"
            f"<td>{targets_html}</td><td>{anc_html}</td></tr>"
        )
    sample_petition = (
        stats["petitions_1905"][0]["draft_text"].replace("\n", "<br>")
        if stats["petitions_1905"]
        else "İlçe Nüfus Müdürlüğü'ne 1905 (Rûmî 1320) Esas Nüfus Defteri sülâle/lakap inceleme talebi."
    )

    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<title>{_esc(project.kisi)} — Osmanlı Arşivi Soykütüğü Raporu</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 12mm 13mm 14mm 13mm;
    @top-left {{ content: ""; }}
    @top-center {{ content: ""; }}
    @top-right {{ content: ""; }}
    @bottom-left {{
      content: "{_esc(project.kisi)} · Osmanlı Soykütüğü Stüdyosu ({_esc(project.date_span)})";
      font-family: -apple-system, "Helvetica Neue", Arial, sans-serif;
      font-size: 7.2pt;
      color: #7A7066;
    }}
    @bottom-right {{
      content: "Sayfa " counter(page) " / " counter(pages);
      font-family: -apple-system, "Helvetica Neue", Arial, sans-serif;
      font-size: 7.2pt;
      color: #7A7066;
      font-weight: 600;
    }}
  }}
  @page :first {{
    margin: 0;
    @top-left {{ content: ""; }}
    @top-center {{ content: ""; }}
    @top-right {{ content: ""; }}
    @bottom-left {{ content: none; }}
    @bottom-right {{ content: none; }}
  }}

  :root {{
    --burgundy: #7A1E2B;
    --burgundy-dark: #4E111A;
    --burgundy-soft: #F9F1F2;
    --gold: #B48A3E;
    --gold-soft: #FBF7EE;
    --ink: #24201C;
    --muted: #5F564E;
    --parchment: #FAF7F2;
    --border: #E4DACA;
    --green: #1B6B46;
    --green-bg: #EBF7F1;
    --amber: #9A5B13;
    --amber-bg: #FEF6E7;
    --blue: #234E7A;
    --blue-bg: #EDF4FB;
  }}

  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, "SF Pro Text", "Helvetica Neue", Arial, sans-serif;
    font-size: 8.6pt;
    line-height: 1.42;
    color: var(--ink);
    background: #FFFFFF;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}

  .cover {{
    width: 210mm; height: 297mm;
    background: linear-gradient(165deg, #2D0B12 0%, #5B1521 48%, #3B0E17 100%);
    color: #FAF6EF; position: relative;
    padding: 16mm 16mm 14mm 16mm;
    display: flex; flex-direction: column; justify-content: space-between;
    page-break-after: always; overflow: hidden;
  }}
  .cover-frame {{ position: absolute; inset: 9mm; border: 1.4pt solid rgba(212,175,106,0.55); pointer-events: none; }}
  .cover-frame-inner {{ position: absolute; inset: 11.5mm; border: 0.6pt solid rgba(212,175,106,0.30); pointer-events: none; }}
  .cover-top {{
    display: flex; justify-content: space-between; align-items: center;
    border-bottom: 0.7pt solid rgba(212,175,106,0.40);
    padding-bottom: 4.5mm; font-size: 7.8pt; letter-spacing: 1.6pt;
    text-transform: uppercase; color: #E3C78C;
  }}
  .cover-kicker {{
    display: inline-block; background: rgba(212,175,106,0.16);
    border: 0.8pt solid rgba(212,175,106,0.55); color: #F2DBAA;
    padding: 3.8pt 10.5pt; border-radius: 999px; font-size: 7.8pt;
    letter-spacing: 1.1pt; text-transform: uppercase; margin-bottom: 6mm;
  }}
  .cover h1 {{
    font-family: Georgia, "Times New Roman", serif;
    font-size: 26pt; line-height: 1.16; font-weight: 700;
    color: #FFFFFF; margin-bottom: 4.5mm;
  }}
  .cover-sub {{
    font-family: Georgia, "Times New Roman", serif;
    font-size: 11pt; line-height: 1.46; color: #EBDAC2;
    max-width: 170mm; margin-bottom: 6mm;
  }}
  .cover-divider {{ width: 44mm; height: 2pt; background: linear-gradient(90deg,#D4AF6A,rgba(212,175,106,0.1)); margin: 4mm 0 6mm 0; }}
  .cover-surnames {{
    font-size: 8.7pt; color: #F3E6D3; line-height: 1.6;
    background: rgba(255,255,255,0.06); border-left: 2.5pt solid #D4AF6A;
    padding: 4mm 5.5mm; border-radius: 0 5pt 5pt 0;
  }}
  .cover-surnames strong {{ color: #F4D79A; }}
  .cover-stats {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 3.8mm; margin-top: 7mm; }}
  .stat-card {{
    background: rgba(255,255,255,0.075); border: 0.7pt solid rgba(212,175,106,0.35);
    border-radius: 6pt; padding: 4.2mm 3.8mm;
  }}
  .stat-num {{ font-family: Georgia, serif; font-size: 17pt; font-weight: 700; color: #F2D28B; line-height: 1.1; margin-bottom: 1.8mm; }}
  .stat-lbl {{ font-size: 7.4pt; color: #E7D9C8; line-height: 1.3; }}
  .cover-highlight {{
    background: rgba(250,246,239,0.96); color: var(--ink);
    border-radius: 7pt; padding: 4.8mm 5.8mm;
    border-left: 3.5pt solid #C89B45; margin-top: 6mm;
  }}
  .cover-highlight-title {{ font-size: 7.8pt; text-transform: uppercase; letter-spacing: 1pt; color: var(--burgundy); font-weight: 700; margin-bottom: 1.8mm; }}
  .cover-highlight p {{ font-size: 8.4pt; line-height: 1.45; color: #2E2722; margin: 0; }}
  .cover-footer {{
    display: flex; justify-content: space-between; align-items: flex-end;
    border-top: 0.7pt solid rgba(212,175,106,0.35);
    padding-top: 4mm; font-size: 8pt; color: #DFCBB0;
  }}
  .cover-footer strong {{ color: #FFFFFF; }}

  .page-break {{ page-break-before: always; }}
  .sec-head {{
    border-bottom: 1.4pt solid var(--burgundy); padding-bottom: 1.6mm; margin-bottom: 3mm;
    display: flex; justify-content: space-between; align-items: baseline; gap: 5mm; break-after: avoid;
  }}
  .sec-num {{ font-size: 7pt; letter-spacing: 1.2pt; text-transform: uppercase; color: var(--gold); font-weight: 700; display: block; margin-bottom: 0.6mm; }}
  h2 {{ font-family: Georgia, serif; font-size: 13pt; color: var(--burgundy-dark); font-weight: 700; line-height: 1.18; }}
  h3 {{ font-family: Georgia, serif; font-size: 9.5pt; color: var(--burgundy); margin: 2.5mm 0 1.2mm 0; break-after: avoid; }}
  .sec-tag {{ font-size: 7pt; color: var(--muted); background: var(--parchment); border: 0.6pt solid var(--border); padding: 1.6pt 6pt; border-radius: 999px; white-space: nowrap; }}
  p {{ margin-bottom: 2mm; }}

  .badge {{ display: inline-block; font-size: 6.4pt; font-weight: 700; padding: 0.9pt 4.6pt; border-radius: 999px; white-space: nowrap; }}
  .b-kesin {{ background: var(--green-bg); color: var(--green); border: 0.6pt solid #9BD4B8; }}
  .b-guclu {{ background: var(--amber-bg); color: var(--amber); border: 0.6pt solid #E9C484; }}
  .b-iz    {{ background: var(--blue-bg);  color: var(--blue);  border: 0.6pt solid #A7C6E3; }}
  .b-edev  {{ background: #F1EFEA; color: #4A433B; border: 0.6pt solid #D4CCC0; }}

  .findings-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 2.4mm; margin: 2mm 0 2.8mm 0; }}
  .finding-card {{
    background: var(--parchment); border: 0.7pt solid var(--border);
    border-top: 2pt solid var(--burgundy); border-radius: 5pt;
    padding: 2.2mm 3mm; break-inside: avoid;
  }}
  .finding-card.gold-top {{ border-top-color: var(--gold); }}
  .finding-title {{ font-family: Georgia, serif; font-size: 8.5pt; font-weight: 700; color: var(--burgundy-dark); margin-bottom: 0.9mm; display: flex; justify-content: space-between; align-items: center; gap: 4pt; }}
  .finding-card p {{ font-size: 7.6pt; margin-bottom: 0; line-height: 1.35; }}

  .callout {{
    background: var(--gold-soft); border: 0.7pt solid #E2CCA0; border-left: 3pt solid var(--gold);
    border-radius: 4pt; padding: 2.2mm 3.2mm; margin: 2mm 0; font-size: 7.8pt; line-height: 1.38; break-inside: avoid;
  }}
  .callout.crimson {{ background: var(--burgundy-soft); border-color: #E2BFC4; border-left-color: var(--burgundy); }}
  .callout-title {{ font-weight: 700; color: var(--burgundy-dark); margin-bottom: 0.6mm; font-size: 8.1pt; }}

  table {{ width: 100%; border-collapse: collapse; margin: 1.8mm 0 2.5mm 0; font-size: 7.3pt; }}
  th {{ background: var(--burgundy-dark); color: #FAF6EF; text-align: left; padding: 2.6pt 4.2pt; font-weight: 600; font-size: 7pt; border: 0.5pt solid var(--burgundy-dark); }}
  td {{ padding: 2.3pt 4.2pt; border: 0.5pt solid var(--border); vertical-align: top; line-height: 1.3; }}
  tr:nth-child(even) td {{ background: #FCFAF6; }}

  table.edev-tbl {{ font-size: 6.05pt; margin: 0.8mm 0; }}
  table.edev-tbl th {{ padding: 1.8pt 2.6pt; font-size: 6.1pt; }}
  table.edev-tbl td {{ padding: 1.25pt 2.4pt; line-height: 1.15; border-color: #E8DFD1; white-space: nowrap; }}
  table.edev-tbl tr.row-self td {{ background: #F5E6E8; font-weight: 600; }}
  table.edev-tbl tr.row-baba td {{ background: #FFFFFF; }}
  table.edev-tbl tr.row-anne td {{ background: #FBF9F4; }}
  .c-num {{ text-align: center; width: 16pt; font-weight: 700; color: var(--burgundy); }}
  .c-sex {{ text-align: center; width: 12pt; font-weight: 600; }}
  .c-chb {{ font-family: ui-monospace, Menlo, monospace; font-size: 6pt; white-space: nowrap; }}
  .c-rel {{ font-size: 5.9pt; color: var(--muted); white-space: nowrap; }}

  .svg-wrap {{ background: #FCF9F4; border: 0.75pt solid var(--border); border-radius: 6pt; padding: 1.4mm; margin: 1.5mm 0 2.2mm 0; break-inside: avoid; }}

  .plate {{ background: var(--parchment); border: 0.75pt solid var(--border); border-radius: 5pt; padding: 2mm; margin: 2.2mm 0; break-inside: avoid; }}
  .plate-head {{ display: flex; justify-content: space-between; align-items: center; gap: 4mm; margin-bottom: 1.4mm; padding-bottom: 1.1mm; border-bottom: 0.5pt solid var(--border); }}
  .plate-title {{ font-family: Georgia, serif; font-size: 8.3pt; font-weight: 700; color: var(--burgundy-dark); }}
  .plate-ref {{ font-family: ui-monospace, Menlo, monospace; font-size: 6.7pt; color: var(--muted); }}
  .plate img {{ display: block; width: 100%; height: auto; border: 0.5pt solid #D8CEBC; border-radius: 3pt; object-fit: contain; background: #F6F2EA; }}
  .plate-cap {{ font-size: 7.3pt; color: #3D352E; line-height: 1.36; margin-top: 1.4mm; }}

  .origin-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 2.5mm; margin: 2mm 0; }}
  .origin-card {{ background: var(--parchment); border: 0.7pt solid var(--border); border-left: 2.8pt solid var(--burgundy); border-radius: 4pt; padding: 2.4mm 3mm; break-inside: avoid; }}
  .origin-card.gold {{ border-left-color: var(--gold); }}
  .origin-card.green {{ border-left-color: var(--green); }}
  .origin-card.blue {{ border-left-color: var(--blue); }}
  .origin-card h4 {{ font-family: Georgia, serif; font-size: 8.5pt; color: var(--burgundy-dark); margin-bottom: 1mm; }}
  .origin-card p {{ font-size: 7.55pt; line-height: 1.36; margin-bottom: 0; }}

  .petition-box {{ background: #FDFBF7; border: 0.8pt dashed #B89D72; border-radius: 5pt; padding: 2.6mm 3.4mm; font-size: 7.4pt; line-height: 1.38; margin: 2mm 0; break-inside: avoid; }}
  .colophon {{ margin-top: 2.8mm; padding: 2.3mm 3.2mm; background: var(--parchment); border: 0.7pt solid var(--border); border-top: 2pt solid var(--gold); border-radius: 4pt; font-size: 7.1pt; color: var(--muted); line-height: 1.36; break-inside: avoid; }}
</style>
</head>
<body>

<section class="cover">
  <div class="cover-frame"></div>
  <div class="cover-frame-inner"></div>
  <div class="cover-top">
    <span>Osmanlı Soykütüğü Stüdyosu · Local-First Arşiv Raporu</span>
    <span>{_esc(project.date_span)}</span>
  </div>

  <div class="cover-hero">
    <div class="cover-kicker">e-Devlet Alt-Üst Soy &amp; Osmanlı Arşivi Dosyası</div>
    <h1>{_esc(project.kisi)}<br>Soykütüğü &amp; Arşiv Raporu</h1>
    <div class="cover-sub">{_esc(project.subtitle)}</div>
    <div class="cover-divider"></div>

    <div class="cover-surnames">
      <strong>Baba Tarafı Soyadları ({stats['paternal_count']} kişi):</strong> {_esc(pat_surnames)}<br>
      <strong>Anne Tarafı Soyadları ({stats['maternal_count']} kişi):</strong> {_esc(mat_surnames)}
    </div>

    <div class="cover-stats">
      <div class="stat-card">
        <div class="stat-num">{stats['total_people']} Kişi</div>
        <div class="stat-lbl">e-Devlet Alt-Üst Soy belgesinden doğrulanan toplam kayıt</div>
      </div>
      <div class="stat-card">
        <div class="stat-num">{stats['max_generation']} Kuşak</div>
        <div class="stat-lbl">En eski doğum yılı <strong>{_esc(earliest)}</strong> tarihine uzanan soy derinliği</div>
      </div>
      <div class="stat-card">
        <div class="stat-num">{len(valid_plates)} Levha</div>
        <div class="stat-lbl">Rapora gömülü 1:1 yüksek çözünürlüklü arşiv kanıt kesiti</div>
      </div>
      <div class="stat-card">
        <div class="stat-num">{len(stats['petitions_1905'])} İlçe</div>
        <div class="stat-lbl">1905 (Rûmî 1320) Esas Defteri başvurusu için hazır müdürlük</div>
      </div>
    </div>

    <div class="cover-highlight">
      <div class="cover-highlight-title">{_esc(project.highlight_title)}</div>
      <p>{highlight_body}</p>
    </div>
  </div>

  <div class="cover-footer">
    <div>
      <strong>Araştırma Sahibi:</strong> {_esc(project.kisi)}<br>
      <strong>Kayıtlı Kütük:</strong> {_esc(stats['subject_kutuk'])}
    </div>
    <div style="text-align:right;">
      <strong>Osmanlı Soykütüğü Stüdyosu</strong><br>
      Paylaşılabilir A4 Arşiv Sürümü
    </div>
  </div>
</section>

<section>
  <div class="sec-head">
    <div>
      <span class="sec-num">Bölüm 01 · Yönetici Özeti &amp; Kütük Dağılımı</span>
      <h2>Arşiv Bulguları &amp; Coğrafi Kütük Haritası</h2>
    </div>
    <span class="sec-tag">{stats['total_people']} Kişi · {stats['max_generation']} Kuşak</span>
  </div>

  {finding_cards_html}

  <h3>Kayıtlı Kütük Bölgeleri (İl / İlçe / Mahalle-Köy)</h3>
  <table>
    <thead>
      <tr>
        <th style="width:30%;">İl / İlçe</th>
        <th style="width:34%;">Mahalle / Köy</th>
        <th style="width:24%;">Aile Kolu</th>
        <th style="width:12%;text-align:center;">Kişi</th>
      </tr>
    </thead>
    <tbody>
      {"".join(region_rows_html)}
    </tbody>
  </table>

  <div class="callout">
    <div class="callout-title">Önerilen BOA Katalog Arama Anahtar Kelimeleri</div>
    <code>{_esc(" · ".join(stats["boa_search_terms"]))}</code>
  </div>
</section>

<section class="page-break">
  <div class="sec-head">
    <div>
      <span class="sec-num">Bölüm 02 · Baba Tarafı Soy Ağacı</span>
      <h2>Baba Tarafı Dinamik Şecere &amp; Kütük Duvarı</h2>
    </div>
    <span class="sec-tag">{stats['paternal_count']} Kişi · {_esc(pat_surnames)}</span>
  </div>
  <div class="svg-wrap">{svg_baba}</div>
  <h3>Baba Tarafı Kütük Duvarı Kökleri (1905 / BOA Öncelikli Atalar)</h3>
  {_wall_table(stats["kutuk_wall_paternal"], project.paternal_archival_notes)}
</section>

<section class="page-break">
  <div class="sec-head">
    <div>
      <span class="sec-num">Bölüm 03 · Anne Tarafı Soy Ağacı</span>
      <h2>Anne Tarafı Dinamik Şecere &amp; Kütük Duvarı</h2>
    </div>
    <span class="sec-tag">{stats['maternal_count']} Kişi · {_esc(mat_surnames)}</span>
  </div>
  <div class="svg-wrap">{svg_anne}</div>
  <h3>Anne Tarafı Kütük Duvarı Kökleri (1905 / BOA Öncelikli Atalar)</h3>
  {_wall_table(stats["kutuk_wall_maternal"], project.maternal_archival_notes)}
</section>

{"".join(plates_sections_html)}
{origins_section_html}

<section class="page-break">
  <div class="sec-head" style="margin-bottom:1.8mm;">
    <div>
      <span class="sec-num">Tam Doğrulanmış Kütük Dökümü</span>
      <h2>e-Devlet Alt-Üst Soy Belgesi — {stats['total_people']} / {stats['total_people']} Kişi</h2>
    </div>
    <span class="sec-tag">Programatik Doğrulamalı Liste</span>
  </div>
  <table class="edev-tbl">
    <thead>
      <tr>
        <th style="width:18pt;text-align:center;">No</th>
        <th style="width:14pt;text-align:center;">C</th>
        <th style="width:19%;">Adı Soyadı</th>
        <th style="width:17%;">Baba / Ana</th>
        <th style="width:18%;">Doğum Yeri &amp; Tarihi</th>
        <th style="width:16%;">Kütük</th>
        <th style="width:9%;">C-H-B</th>
        <th style="width:11%;">Durum</th>
        <th style="width:12%;">Kuşak / Hat</th>
      </tr>
    </thead>
    <tbody>
      {"".join(edev_trs)}
    </tbody>
  </table>
</section>

<section class="page-break">
  <div class="sec-head">
    <div>
      <span class="sec-num">Uygulama Rehberi · Sonraki Adımlar</span>
      <h2>BOA Arşiv Listesi &amp; 1905 Nüfus Müdürlüğü Dilekçe Rehberi</h2>
    </div>
    <span class="sec-tag">Rûmî 1320 (1905) Esas Defteri</span>
  </div>

  {esatis_html}

  <h3>2. 1905 (Rûmî 1320) Esas Nüfus Defteri Başvuru Tablosu</h3>
  <table>
    <thead>
      <tr>
        <th style="width:28%;">İlçe Nüfus Müdürlüğü</th>
        <th style="width:34%;">Sorgulanacak Cilt &amp; Hâneler</th>
        <th style="width:38%;">Öncelikli Kök Atalar</th>
      </tr>
    </thead>
    <tbody>
      {"".join(pet_trs) or "<tr><td colspan='3'>Kütük verisi eklendiğinde otomatik oluşturulur.</td></tr>"}
    </tbody>
  </table>

  <div class="petition-box">
    <strong>Örnek 1905 Nüfus Müdürlüğü Dilekçesi:</strong><br><br>
    {sample_petition}
  </div>

  <div class="colophon">
    <strong>Gizlilik &amp; Doğrulama Notu:</strong> Bu rapor <strong>Osmanlı Soykütüğü Stüdyosu</strong> ile %100 yerel ortamda üretilmiştir;
    hiçbir aile kütüğü veya arşiv verisi dış sunuculara gönderilmez.
  </div>
</section>

</body>
</html>
"""


def find_chrome_binary() -> str | None:
    """Locate a headless Chrome/Chromium binary across macOS, Linux, and Windows."""
    candidates = [
        os.environ.get("CHROME_BIN", ""),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        shutil.which("google-chrome") or "",
        shutil.which("chromium") or "",
        shutil.which("chromium-browser") or "",
    ]
    for cand in candidates:
        if cand and Path(cand).exists():
            return cand
    return None


def build_pdf_report(
    project: DossierProject,
    output_pdf: str | Path,
    base_dir: Path | None = None,
    save_html_path: str | Path | None = None,
) -> Path:
    """Render a DossierProject into a publication-grade A4 PDF via Headless Chrome."""
    html_str = render_report_html(project, base_dir=base_dir)
    out_pdf = Path(output_pdf).resolve()
    out_pdf.parent.mkdir(parents=True, exist_ok=True)

    chrome = find_chrome_binary()
    if not chrome:
        raise RuntimeError(
            "Headless PDF üretimi için Google Chrome veya Chromium bulunamadı. "
            "CHROME_BIN ortam değişkenini ayarlayın veya tarayıcıdan HTML çıktısını PDF olarak yazdırın."
        )

    if save_html_path:
        html_file = Path(save_html_path).resolve()
        html_file.parent.mkdir(parents=True, exist_ok=True)
        html_file.write_text(html_str, encoding="utf-8")
        cleanup = False
    else:
        tmp = tempfile.NamedTemporaryFile(suffix=".html", delete=False, mode="w", encoding="utf-8")
        tmp.write(html_str)
        tmp.close()
        html_file = Path(tmp.name)
        cleanup = True

    try:
        cmd = [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--allow-file-access-from-files",
            "--print-to-pdf-no-header",
            f"--print-to-pdf={out_pdf}",
            f"file://{html_file}",
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0 or not out_pdf.exists() or out_pdf.stat().st_size < 10_000:
            raise RuntimeError(f"PDF üretimi başarısız (exit={res.returncode}): {res.stderr.strip()}")
    finally:
        if cleanup and html_file.exists():
            html_file.unlink(missing_ok=True)

    return out_pdf


def rasterize_pdf_for_qa(pdf_path: str | Path, output_dir: str | Path, dpi: int = 135) -> list[Path]:
    """Rasterize every page of a generated PDF to PNG using Ghostscript for visual QA."""
    gs_bin = shutil.which("gs") or "/opt/homebrew/bin/gs"
    if not Path(gs_bin).exists():
        raise RuntimeError("Ghostscript ('gs') bulunamadı. macOS: brew install ghostscript")
    out_dir = Path(output_dir).resolve()
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        gs_bin,
        "-dNOPAUSE",
        "-dBATCH",
        "-sDEVICE=png16m",
        f"-r{dpi}",
        f"-sOutputFile={out_dir / 'page_%02d.png'}",
        str(Path(pdf_path).resolve()),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return sorted(out_dir.glob("page_*.png"))
