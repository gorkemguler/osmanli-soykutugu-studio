"""Tests for the local-first FastAPI Web Studio endpoints."""

import io
from fastapi.testclient import TestClient
from PIL import Image

from soykutugu_studio.web.app import app

client = TestClient(app)


def test_health_and_index():
    r = client.get("/")
    assert r.status_code == 200
    assert "Osmanlı Soykütüğü Stüdyosu" in r.text

    h = client.get("/api/health")
    assert h.status_code == 200
    data = h.json()
    assert data["status"] == "ok"
    assert data["local_only"] is True


def test_demo_and_calendar_and_plate_crop():
    demo = client.get("/api/demo")
    assert demo.status_code == 200
    bundle = demo.json()
    assert bundle["analysis"]["total_people"] == 25
    assert "<svg" in bundle["svg_paternal"]

    cal = client.post("/api/calendar", json={"mode": "hicri", "day": "29", "month": "Z", "year": 1256})
    assert cal.status_code == 200
    assert "1841" in cal.json()["miladi"]

    buf = io.BytesIO()
    Image.new("RGB", (600, 400), (245, 240, 228)).save(buf, format="JPEG")
    buf.seek(0)
    crop = client.post(
        "/api/plate/crop",
        files={"file": ("scan.jpg", buf, "image/jpeg")},
        data={"mode": "right"},
    )
    assert crop.status_code == 200
    assert crop.json()["preview_data_url"].startswith("data:image/jpeg;base64,")

    html_exp = client.post("/api/export/html", json=bundle["project"])
    assert html_exp.status_code == 200
    assert "Ali Demir" in html_exp.text
