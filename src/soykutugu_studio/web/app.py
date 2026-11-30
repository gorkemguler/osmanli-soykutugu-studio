"""Local-first FastAPI backend for Osmanlı Soykütüğü Stüdyosu (127.0.0.1 only, zero telemetry)."""

from __future__ import annotations

import base64
import io
import json
import tempfile
import uuid
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel

from .. import __version__
from ..analyzer import analyze_project
from ..calendar_conv import convert_gregorian, convert_hijri, convert_rumi
from ..models import DossierProject
from ..parser import parse_csv_bytes, parse_edevlet_pdf, parse_json_payload
from ..pdf_engine import build_pdf_report, find_chrome_binary, render_report_html
from ..plate_builder import crop_fraction, save_pdf_plate, split_spread
from ..svg_pedigree import build_side_svg

from PIL import Image

STATIC_DIR = Path(__file__).parent / "static"
REPO_ROOT = Path(__file__).resolve().parents[3]
DEMO_JSON = REPO_ROOT / "examples" / "sentetik_proje_demo.json"

SESSION_TEMP_DIR = Path(tempfile.mkdtemp(prefix="soykutugu_studio_"))

app = FastAPI(
    title="Osmanlı Soykütüğü Stüdyosu",
    version=__version__,
    description="Yerel-öncelikli e-Devlet Alt-Üst Soy Analizi, SVG Soy Ağacı & A4 PDF Rapor Motoru",
)


class CalendarRequest(BaseModel):
    mode: Literal["hicri", "rumi", "miladi"]
    day: str = "1"
    month: str = "M"
    year: int = 1256
    date_str: str = "1840-03-05"


def _project_bundle(project: DossierProject) -> dict:
    return {
        "project": project.model_dump(),
        "analysis": analyze_project(project),
        "svg_paternal": build_side_svg(project, side="paternal"),
        "svg_maternal": build_side_svg(project, side="maternal"),
    }


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    html_path = STATIC_DIR / "index.html"
    if not html_path.exists():
        raise HTTPException(status_code=500, detail="Web Stüdyosu arayüz dosyası bulunamadı.")
    return HTMLResponse(html_path.read_text(encoding="utf-8"))


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "version": __version__,
        "local_only": True,
        "chrome_available": find_chrome_binary() is not None,
        "demo_available": DEMO_JSON.exists(),
    }


@app.get("/api/demo")
def load_demo() -> dict:
    if not DEMO_JSON.exists():
        raise HTTPException(status_code=404, detail="Örnek sentetik proje dosyası bulunamadı.")
    project = parse_json_payload(DEMO_JSON.read_bytes())
    # Resolve demo plate paths relative to examples/
    demo_dir = DEMO_JSON.parent
    for pl in project.plates:
        p = Path(pl.image_path)
        if not p.is_absolute():
            pl.image_path = str((demo_dir / p).resolve())
    return _project_bundle(project)


@app.post("/api/import")
async def import_file(file: UploadFile = File(...)) -> dict:
    raw = await file.read()
    name = (file.filename or "").lower()
    try:
        if name.endswith(".pdf"):
            project = parse_edevlet_pdf(raw)
        elif name.endswith(".json"):
            project = parse_json_payload(raw)
        elif name.endswith(".csv"):
            project = parse_csv_bytes(raw)
        else:
            raise ValueError("Desteklenen dosya türleri: .pdf (e-Devlet), .json veya .csv")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _project_bundle(project)


@app.post("/api/analyze")
def analyze_endpoint(project: DossierProject) -> dict:
    return _project_bundle(project)


@app.post("/api/calendar")
def calendar_endpoint(req: CalendarRequest) -> dict:
    try:
        if req.mode == "hicri":
            return convert_hijri(req.day, req.month, req.year)
        if req.mode == "rumi":
            return convert_rumi(int(req.day), req.month, req.year)
        return convert_gregorian(req.date_str)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/plate/crop")
async def crop_plate_endpoint(
    file: UploadFile = File(...),
    mode: str = Form("full"),
    x0: float = Form(0.0),
    y0: float = Form(0.0),
    x1: float = Form(1.0),
    y1: float = Form(1.0),
) -> dict:
    raw = await file.read()
    try:
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        if mode == "right":
            im, _ = split_spread(im)
        elif mode == "left":
            _, im = split_spread(im)
        else:
            im = crop_fraction(im, x0, y0, x1, y1)

        out_path = SESSION_TEMP_DIR / f"plate_{uuid.uuid4().hex[:10]}.jpg"
        save_pdf_plate(im, out_path, max_width=1350, quality=86)
        b64 = base64.b64encode(out_path.read_bytes()).decode("ascii")
        return {
            "image_path": str(out_path),
            "preview_data_url": f"data:image/jpeg;base64,{b64}",
            "width": im.width,
            "height": im.height,
        }
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Görüntü işlenemedi: {exc}") from exc


@app.post("/api/export/html")
def export_html_endpoint(project: DossierProject) -> Response:
    base_dir = DEMO_JSON.parent if DEMO_JSON.exists() else REPO_ROOT
    html_str = render_report_html(project, base_dir=base_dir)
    return Response(
        content=html_str.encode("utf-8"),
        media_type="text/html; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="Soykutugu_Raporu.html"'},
    )


@app.post("/api/export/pdf")
def export_pdf_endpoint(project: DossierProject) -> Response:
    base_dir = DEMO_JSON.parent if DEMO_JSON.exists() else REPO_ROOT
    out_pdf = SESSION_TEMP_DIR / f"rapor_{uuid.uuid4().hex[:8]}.pdf"
    try:
        build_pdf_report(project, out_pdf, base_dir=base_dir)
        pdf_bytes = out_pdf.read_bytes()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        out_pdf.unlink(missing_ok=True)

    safe_name = "".join(ch if ch.isalnum() else "_" for ch in project.kisi).strip("_") or "Soykutugu"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}_Soykutugu_Raporu.pdf"'},
    )
