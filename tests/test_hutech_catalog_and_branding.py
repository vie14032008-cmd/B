"""Tests for HUTECH (DKC) University Catalog endpoints and official HUTECH logo branding in DOCX/PDF exports."""

from __future__ import annotations

import io
import os
import sys
from pathlib import Path

import docx
import pymupdf
import pytest
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

DATA_GV = Path(os.environ.get("DATA_GV_DIR") or (REPO_ROOT.parent / "data_GV"))


@pytest.fixture()
def client(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "test_catalog_branding.db"
    monkeypatch.setenv("QT06_DB_PATH", str(db_file))
    monkeypatch.setenv("SERVICE_MODE", "embedded")
    monkeypatch.setenv("DATA_GV_DIR", str(DATA_GV))

    from services.shared.service_loader import load_service_module

    gw = load_service_module("api-gateway", "main")
    with TestClient(gw.app) as c:
        yield c


def test_hutech_catalog_summary_and_filters(client: TestClient):
    # Unauthenticated read-only summary
    r_sum = client.get("/api/v1/catalog/summary")
    assert r_sum.status_code == 200, r_sum.text
    summary = r_sum.json()
    assert summary["school_code"] == "DKC"
    assert summary["total_majors"] >= 55
    assert summary["total_subjects"] >= 24
    prefixes = {p["prefix"] for p in summary["prefixes"]}
    assert {"CMP", "COS", "INT"}.issubset(prefixes)

    # Filter majors by 7-digit MOET code 7480201
    r_m1 = client.get("/api/v1/catalog/majors", params={"q": "7480201"})
    assert r_m1.status_code == 200
    m1 = r_m1.json()
    assert len(m1) == 1
    assert m1[0]["code"] == "7480201"
    assert "Công nghệ thông tin" in m1[0]["name"]

    # Filter majors by Vietnamese name 'Khoa học dữ liệu'
    r_m2 = client.get("/api/v1/catalog/majors", params={"q": "Khoa học dữ liệu"})
    assert r_m2.status_code == 200
    m2 = r_m2.json()
    assert any(m["code"] == "7460108" for m in m2)

    # Filter subjects by prefix CMP
    r_sub = client.get("/api/v1/catalog/subjects", params={"prefix": "CMP"})
    assert r_sub.status_code == 200
    subs = r_sub.json()
    assert len(subs) >= 5
    assert all(s["prefix"] == "CMP" for s in subs)
    assert any(s["code"] == "CMP6086" and s["qt06_supported"] is True for s in subs)


def test_hutech_logo_embedded_in_docx_and_pdf_exports(client: TestClient):
    r_login = client.post(
        "/api/v1/auth/login",
        json={"username": "gv_cmp6086", "password": "demo1234"},
    )
    assert r_login.status_code == 200
    headers = {"Authorization": f"Bearer {r_login.json()['access_token']}"}

    r_demo = client.post("/api/v1/batches/demo/CMP6086", headers=headers)
    assert r_demo.status_code == 200, r_demo.text
    bid = r_demo.json()["id"]

    # 1. rubric_docx should have 1 embedded inline shape (HUTECH logo)
    r_rdocx = client.get(f"/api/v1/batches/{bid}/export/rubric_docx", headers=headers)
    assert r_rdocx.status_code == 200
    rd = docx.Document(io.BytesIO(r_rdocx.content))
    assert len(rd.inline_shapes) == 1

    # 2. so_theo_doi_docx should have 2 embedded inline shapes (HUTECH logo + Hình 1 CLO chart)
    r_sdocx = client.get(f"/api/v1/batches/{bid}/export/so_theo_doi_docx", headers=headers)
    assert r_sdocx.status_code == 200
    sd = docx.Document(io.BytesIO(r_sdocx.content))
    assert len(sd.inline_shapes) == 2

    # 3. rubric_pdf should embed >= 1 image on page 0 (HUTECH logo)
    r_pdf = client.get(f"/api/v1/batches/{bid}/export/rubric_pdf", headers=headers)
    assert r_pdf.status_code == 200
    pdoc = pymupdf.open(stream=r_pdf.content, filetype="pdf")
    assert len(pdoc) >= 1
    assert len(pdoc[0].get_images(full=True)) >= 1
