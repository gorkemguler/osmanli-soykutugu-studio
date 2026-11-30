"""Tests for plate builder, dynamic SVG pedigree, and end-to-end A4 PDF rendering."""

from pathlib import Path
import pytest
from PIL import Image

from soykutugu_studio.parser import parse_json_payload
from soykutugu_studio.pdf_engine import build_pdf_report, find_chrome_binary, render_report_html
from soykutugu_studio.plate_builder import crop_fraction, hstack, save_pdf_plate, split_spread
from soykutugu_studio.svg_pedigree import build_side_svg

DEMO_JSON = Path(__file__).resolve().parents[1] / "examples" / "sentetik_proje_demo.json"


def test_plate_crop_split_and_hstack(tmp_path: Path):
    img = Image.new("RGB", (1000, 600), (240, 232, 215))
    right, left = split_spread(img)
    assert right.width > 480 and left.width > 480
    cropped = crop_fraction(img, 0.1, 0.1, 0.9, 0.9)
    assert cropped.size == (800, 480)
    joined = hstack([left, right], target_h=400)
    assert joined.height == 400
    out = save_pdf_plate(joined, tmp_path / "test_plate.jpg", max_width=800)
    assert out.exists() and out.stat().st_size > 1000


def test_dynamic_svg_pedigrees():
    proj = parse_json_payload(DEMO_JSON.read_bytes())
    svg_pat = build_side_svg(proj, side="paternal")
    svg_mat = build_side_svg(proj, side="maternal")
    assert "<svg " in svg_pat and "SÜLEYMAN" in svg_pat
    assert "<svg " in svg_mat and "HÜSEYİN" in svg_mat
    assert "BOA ARŞİV İZİ" in svg_pat


def test_render_html_and_optional_pdf(tmp_path: Path):
    proj = parse_json_payload(DEMO_JSON.read_bytes())
    html_str = render_report_html(proj, base_dir=DEMO_JSON.parent)
    assert "Ali Demir" in html_str
    assert "data:image/jpeg;base64," in html_str

    if find_chrome_binary():
        pdf_out = tmp_path / "demo_report.pdf"
        built = build_pdf_report(proj, pdf_out, base_dir=DEMO_JSON.parent)
        assert built.exists() and built.stat().st_size > 30_000
        assert built.read_bytes()[:4] == b"%PDF"
