"""Tests for ZIP Vietnamese filename decoding, persistent users/registration, 4-tier isolation, and role-aware AI tools."""

from __future__ import annotations

import io
import os
import sys
from pathlib import Path

import openpyxl
import pytest
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

DATA_GV = Path(os.environ.get("DATA_GV_DIR") or (REPO_ROOT.parent / "data_GV"))


@pytest.fixture()
def client(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "test_auth_isolation.db"
    monkeypatch.setenv("QT06_DB_PATH", str(db_file))
    monkeypatch.setenv("SERVICE_MODE", "embedded")
    monkeypatch.setenv("DATA_GV_DIR", str(DATA_GV))

    from services.shared.service_loader import load_service_module

    gw = load_service_module("api-gateway", "main")
    with TestClient(gw.app) as c:
        yield c


def _login(client: TestClient, username: str, password: str) -> str:
    r = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def _build_course_xlsx(code: str, title: str, score: float = 8.5) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "QuaTrinh"
    ws["A1"] = f"Học phần: {code} - {title}"
    ws.append(["STT", "MSSV", "Họ và tên", "Bài tập (100% - CLO1)", "Điểm QT"])
    ws.append([1, "24801001", "Nguyễn Văn An", score, "=D3"])
    ws.append([2, "24801002", "Trần Thị Bình", 4.0, "=D4"])  # 50% class pass rate (<70%)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_zip_vietnamese_filename_decoding_no_mojibake(client: TestClient):
    token = _login(client, "gv_cmp6086", "demo1234")
    r = client.post(
        "/api/v1/batches/demo/CMP6086",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200, r.text
    docs = r.json()["extracted_documents"]
    filenames = [d["filename"] for d in docs]
    assert any("Nhập môn ngành" in fn for fn in filenames), f"Missing clean Vietnamese in {filenames}"
    for fn in filenames:
        assert "├" not in fn and "─É" not in fn, f"Mojibake found in {fn}"


def test_register_4tier_institutional_isolation_and_ai_roles(client: TestClient):
    # 0. Check org-units endpoint
    r_org = client.get("/api/v1/auth/org-units")
    assert r_org.status_code == 200
    fac_codes = {f["faculty_code"] for f in r_org.json()}
    assert {"CNTT", "KTQT", "KTXD", "LUAT"}.issubset(fac_codes)

    # 1. Register 2 new lecturers in separate departments under CNTT
    r_reg_a = client.post(
        "/api/v1/auth/register",
        json={
            "username": "gv_new_a",
            "password": "secret123",
            "full_name": "GV. Nguyễn Mới A",
            "email": "gv.new.a@hutech.edu.vn",
            "role": "lecturer",
            "faculty_code": "CNTT",
            "department_code": "BM_KHDL",
        },
    )
    assert r_reg_a.status_code == 200, r_reg_a.text
    assert r_reg_a.json()["user"]["department_code"] == "BM_KHDL"

    # Duplicate username rejected with 409
    r_dup = client.post(
        "/api/v1/auth/register",
        json={
            "username": "gv_new_a",
            "password": "secret123",
            "full_name": "Dup",
            "role": "lecturer",
            "faculty_code": "CNTT",
            "department_code": "BM_KHDL",
        },
    )
    assert r_dup.status_code == 409

    r_reg_b = client.post(
        "/api/v1/auth/register",
        json={
            "username": "gv_new_b",
            "password": "secret123",
            "full_name": "GV. Trần Mới B",
            "email": "gv.new.b@hutech.edu.vn",
            "role": "lecturer",
            "faculty_code": "CNTT",
            "department_code": "BM_KHMT",
        },
    )
    assert r_reg_b.status_code == 200, r_reg_b.text

    tok_a = _login(client, "gv_new_a", "secret123")
    tok_b = _login(client, "gv_new_b", "secret123")
    tok_tbm_khdl = _login(client, "tbm_khdl", "demo1234")
    tok_tbm_khmt = _login(client, "tbm_khmt", "demo1234")
    tok_khoa = _login(client, "khoa_cntt", "demo1234")
    tok_adm = _login(client, "admin", "admin1234")

    # 2. gv_new_a uploads unseen course DS501 (BM_KHDL)
    r_up_a = client.post(
        "/api/v1/batches/upload",
        headers={"Authorization": f"Bearer {tok_a}"},
        files={"file": ("DS501.xlsx", _build_course_xlsx("DS501", "Data Mining"))},
        data={"course_code": "AUTO"},
    )
    assert r_up_a.status_code == 200, r_up_a.text
    bid_a = r_up_a.json()["id"]
    assert r_up_a.json()["department_code"] == "BM_KHDL"
    assert r_up_a.json()["faculty_code"] == "CNTT"

    # gv_new_a sees DS501
    list_a = client.get("/api/v1/batches", headers={"Authorization": f"Bearer {tok_a}"}).json()
    assert [b["id"] for b in list_a] == [bid_a]
    assert client.get(f"/api/v1/batches/{bid_a}", headers={"Authorization": f"Bearer {tok_a}"}).status_code == 200

    # gv_new_b does NOT see DS501 and gets 403
    list_b_before = client.get("/api/v1/batches", headers={"Authorization": f"Bearer {tok_b}"}).json()
    assert list_b_before == []
    assert client.get(f"/api/v1/batches/{bid_a}", headers={"Authorization": f"Bearer {tok_b}"}).status_code == 403

    # tbm_khdl (same dept BM_KHDL) sees DS501 -> 200
    list_tbm_khdl = client.get("/api/v1/batches", headers={"Authorization": f"Bearer {tok_tbm_khdl}"}).json()
    assert any(b["id"] == bid_a for b in list_tbm_khdl)
    assert client.get(f"/api/v1/batches/{bid_a}", headers={"Authorization": f"Bearer {tok_tbm_khdl}"}).status_code == 200

    # tbm_khmt (other dept BM_KHMT) gets 403
    list_tbm_khmt = client.get("/api/v1/batches", headers={"Authorization": f"Bearer {tok_tbm_khmt}"}).json()
    assert all(b["id"] != bid_a for b in list_tbm_khmt)
    assert client.get(f"/api/v1/batches/{bid_a}", headers={"Authorization": f"Bearer {tok_tbm_khmt}"}).status_code == 403

    # gv_new_b uploads CS502 (BM_KHMT)
    r_up_b = client.post(
        "/api/v1/batches/upload",
        headers={"Authorization": f"Bearer {tok_b}"},
        files={"file": ("CS502.xlsx", _build_course_xlsx("CS502", "Compilers"))},
        data={"course_code": "AUTO"},
    )
    assert r_up_b.status_code == 200, r_up_b.text
    bid_b = r_up_b.json()["id"]

    # khoa_cntt (faculty_admin CNTT) sees BOTH BM_KHDL and BM_KHMT batches -> 200
    list_khoa = client.get("/api/v1/batches", headers={"Authorization": f"Bearer {tok_khoa}"}).json()
    khoa_ids = {b["id"] for b in list_khoa}
    assert {bid_a, bid_b}.issubset(khoa_ids)
    assert client.get(f"/api/v1/batches/{bid_a}", headers={"Authorization": f"Bearer {tok_khoa}"}).status_code == 200
    assert client.get(f"/api/v1/batches/{bid_b}", headers={"Authorization": f"Bearer {tok_khoa}"}).status_code == 200

    # admin sees all -> 200
    list_adm = client.get("/api/v1/batches", headers={"Authorization": f"Bearer {tok_adm}"}).json()
    assert {bid_a, bid_b}.issubset({b["id"] for b in list_adm})

    # 3. Test Role-Aware AI Tools
    # 3a. draft_improvement_report
    r_ai_draft = client.post(
        "/api/v1/agent/ask",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={"batch_id": bid_a, "question": "Soạn mục phân tích kết quả & giải pháp cải tiến cho Sổ theo dõi"},
    )
    assert r_ai_draft.status_code == 200, r_ai_draft.text
    draft_data = r_ai_draft.json()
    assert any(t["tool"] == "draft_improvement_report" for t in draft_data["tool_traces"])
    assert "DS501" in draft_data["answer"]
    assert "CLO1" in draft_data["answer"]

    # 3b. summarize_scope_governance strictly isolated per role
    r_gov_a = client.post(
        "/api/v1/agent/ask",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={"question": "Tổng hợp tiến độ và điểm nghẽn CLO dưới 70%"},
    )
    assert r_gov_a.status_code == 200
    gov_a = r_gov_a.json()["data"]["governance_summary"]
    assert gov_a["total_batches"] == 1

    r_gov_tbm = client.post(
        "/api/v1/agent/ask",
        headers={"Authorization": f"Bearer {tok_tbm_khdl}"},
        json={"question": "Tổng hợp tiến độ bộ môn các lớp chưa chốt"},
    )
    assert r_gov_tbm.status_code == 200
    gov_tbm = r_gov_tbm.json()["data"]["governance_summary"]
    assert gov_tbm["total_batches"] == 1
    assert gov_tbm["scope_label"] == "Bộ môn BM_KHDL"

    r_gov_khoa = client.post(
        "/api/v1/agent/ask",
        headers={"Authorization": f"Bearer {tok_khoa}"},
        json={"question": "Tổng hợp tiến độ toàn khoa các lớp chưa chốt"},
    )
    assert r_gov_khoa.status_code == 200
    gov_khoa = r_gov_khoa.json()["data"]["governance_summary"]
    assert gov_khoa["total_batches"] == 2
    assert gov_khoa["scope_label"] == "Khoa CNTT"
