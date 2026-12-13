"""Adversarial E2E test suite proving Zero-Template Universal Auto-Discovery for ANY unseen course."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import docx
import openpyxl
import pytest
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture()
def client(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "test_universal_qt06.db"
    monkeypatch.setenv("QT06_DB_PATH", str(db_file))
    monkeypatch.setenv("SERVICE_MODE", "embedded")

    from services.shared.service_loader import load_service_module

    gw = load_service_module("api-gateway", "main")
    with TestClient(gw.app) as c:
        yield c


def _login(client: TestClient, username: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _build_se2026_bytes() -> bytes:
    """SE2026: 40/60, 5 CLOs, multi-sheet QT+CK with header% vs formula weight swap anomaly."""
    wb = openpyxl.Workbook()
    ws_qt = wb.active
    ws_qt.title = "QuaTrinh"
    ws_qt["A1"] = "HỌC PHẦN: SE2026 - Software Engineering Capstone"
    ws_qt["A2"] = "Lớp: 26DKH_SE1"
    ws_qt.append([])
    ws_qt.append(["STT", "MSSV", "Họ và tên", "Lab 1 (15% - CLO1)", "Midterm Sprint (25% - CLO2, CLO3)", "Tổng QT"])
    rows_qt = [
        (1, "24801001", "Nguyễn Minh Anh", 8.0, 9.0, "=D5*0.8+E5*0.2"),  # intentional swap vs 15%/25% (37.5%/62.5%)
        (2, "24801002", "Trần Quốc Bảo", 7.0, 8.0, "=D6*0.8+E6*0.2"),
        (3, "24801003", "Lê Thảo Chi", 5.0, 6.0, "=D7*0.8+E7*0.2"),
    ]
    for r in rows_qt:
        ws_qt.append(list(r))

    ws_ck = wb.create_sheet("CuoiKy")
    ws_ck["A1"] = "HỌC PHẦN: SE2026 - Software Engineering Capstone"
    ws_ck.append([])
    ws_ck.append(["STT", "MSSV", "Họ và tên", "Architecture Exam (30% - CLO4)", "Defense Project (30% - CLO5)", "Tổng CK"])
    rows_ck = [
        (1, "24801001", "Nguyễn Minh Anh", 9.0, 8.0, "=D4*0.5+E4*0.5"),
        (2, "24801002", "Trần Quốc Bảo", 7.5, 8.5, "=D5*0.5+E5*0.5"),
        (3, "24801003", "Lê Thảo Chi", 6.0, 5.0, "=D6*0.5+E6*0.5"),
    ]
    for r in rows_ck:
        ws_ck.append(list(r))

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _build_ai3010_zip_bytes() -> bytes:
    """AI3010 ZIP: uses 'Rubric QT' / 'Rubric CK' sheets (like CMP6086) + DOCX syllabus."""
    wb = openpyxl.Workbook()
    ws_qt = wb.active
    ws_qt.title = "Rubric QT"
    ws_qt["A1"] = "Mã học phần: AI3010 - Applied Machine Learning"
    ws_qt["A2"] = "Lớp: 26DAI1"
    ws_qt.append(["STT", "MSSV", "Họ", "Tên", "Dataset Prep (20% - CLO1)", "Model Lab (30% - CLO2)", "Điểm QT"])
    ws_qt.append([1, "24902001", "Phạm Gia", "Huy", 8.5, 9.0, "=E4*0.4+F4*0.6"])
    ws_qt.append([2, "24902002", "Võ Ngọc", "Lan", 7.0, 8.0, "=E5*0.4+F5*0.6"])

    ws_ck = wb.create_sheet("Rubric CK")
    ws_ck["A1"] = "Mã học phần: AI3010 - Applied Machine Learning"
    ws_ck.append(["STT", "MSSV", "Họ và tên", "Capstone AI Report (50% - CLO3)", "Điểm CK"])
    ws_ck.append([1, "24902001", "Phạm Gia Huy", 9.0, "=D3"])
    ws_ck.append([2, "24902002", "Võ Ngọc Lan", 7.5, "=D4"])

    xls_buf = io.BytesIO()
    wb.save(xls_buf)

    d = docx.Document()
    d.add_paragraph("ĐỀ CƯƠNG CHI TIẾT HỌC PHẦN AI3010 - Applied Machine Learning")
    d.add_paragraph("Đánh giá quá trình: 50% ; Thi cuối kỳ: 50%")
    d.add_paragraph("CLO1: Chuẩn bị và tiền xử lý dữ liệu học máy (PLO2, PI2.1)")
    d.add_paragraph("CLO2: Huấn luyện và đánh giá mô hình học máy (PLO3, PI3.2)")
    d.add_paragraph("CLO3: Triển khai hệ thống AI thực tế (PLO4, PI4.1)")
    doc_buf = io.BytesIO()
    d.save(doc_buf)

    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("AI3010_Scores.xlsx", xls_buf.getvalue())
        zf.writestr("AI3010_DCCT.docx", doc_buf.getvalue())
    return zbuf.getvalue()


def _build_db2044_bytes() -> bytes:
    """DB2044: QT 40% + additive CK 60% summing raw question points (3 + 4 + 3 = 10) + absent 'V'."""
    wb = openpyxl.Workbook()
    ws_qt = wb.active
    ws_qt.title = "QuaTrinh"
    ws_qt["A1"] = "Học phần: DB2044 - Advanced Database Systems"
    ws_qt["A2"] = "Lớp: 26DDB1"
    ws_qt.append(["STT", "MSSV", "Họ và tên", "SQL Assignment (40% - CLO1)", "Điểm QT"])
    ws_qt.append([1, "24703001", "Đặng Hữu Phước", 8.0, "=D3"])
    ws_qt.append([2, "24703002", "Hoàng Mỹ Duyên", 7.0, "=D4"])

    ws_ck = wb.create_sheet("CuoiKy")
    ws_ck["A1"] = "Học phần: DB2044 - Advanced Database Systems"
    ws_ck.append([
        "STT",
        "MSSV",
        "Họ và tên",
        "Câu 1 (3.0đ) CLO2",
        "Câu 2 (4.0đ) CLO3",
        "Câu 3 (3.0đ) CLO4",
        "Tổng CK",
    ])
    ws_ck.append([1, "24703001", "Đặng Hữu Phước", 2.5, 3.5, 2.0, "=SUM(D3:F3)"])
    ws_ck.append([2, "24703002", "Hoàng Mỹ Duyên", "V", "V", "V", "V"])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _build_lab109_bytes() -> bytes:
    """LAB109: 100% QT single sheet with weights ONLY in Excel Total formula + 2 CLOs."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Diem_QT"
    ws["A1"] = "Học phần: LAB109 - Hardware Lab"
    ws["A2"] = "Lớp: 26DLAB1"
    ws.append(["STT", "MSSV", "Họ và tên", "Bài 1 CLO1", "Bài 2 CLO2", "Tổng QT"])
    ws.append([1, "24604001", "Bùi Tấn Tài", 8.0, 9.0, "=D3*0.3+E3*0.7"])
    ws.append([2, "24604002", "Lý Kim Ngân", 6.0, 8.0, "=D4*0.3+E4*0.7"])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_unseen_se2026_40_60_5_clos_auto_infer_swap_and_exports(client: TestClient):
    token = _login(client, "admin", "admin1234")
    headers = {"Authorization": f"Bearer {token}"}
    raw_bytes = _build_se2026_bytes()

    # 1. Inspect via /api/v1/courses/infer first (Zero-Template Discovery)
    r_inf = client.post(
        "/api/v1/courses/infer",
        headers=headers,
        files={"file": ("SE2026_Grades.xlsx", raw_bytes)},
    )
    assert r_inf.status_code == 200, r_inf.text
    inf = r_inf.json()
    preset = inf["preset"]
    assert preset["code"] == "SE2026"
    assert abs(preset["qt_weight"] - 0.4) < 0.01
    assert abs(preset["ck_weight"] - 0.6) < 0.01
    assert len(preset["clos"]) == 5
    assert [c["code"] for c in preset["clos"]] == ["CLO1", "CLO2", "CLO3", "CLO4", "CLO5"]
    assert any(a["code"] == "FORMULA_ANOMALY" for a in inf["anomalies"])

    # 2. Upload with course_code=AUTO -> persists preset into DB & runs calculation
    r_up = client.post(
        "/api/v1/batches/upload",
        headers=headers,
        files={"file": ("SE2026_Grades.xlsx", raw_bytes)},
        data={"course_code": "AUTO"},
    )
    assert r_up.status_code == 200, r_up.text
    b = r_up.json()
    assert b["course_code"] == "SE2026"
    assert b["student_count"] == 3
    assert set(b["summary"]["clos"].keys()) == {"CLO1", "CLO2", "CLO3", "CLO4", "CLO5"}

    # Verify SV1: QT_raw = 8.0*(0.15/0.4) + 9.0*(0.25/0.4) = 8.625 -> MROUND(8.625, 0.5) = 8.5
    # CK = 9.0*0.5 + 8.0*0.5 = 8.5 -> HP = 0.4*8.5 + 0.6*8.5 = 8.5
    sv1 = next(s for s in b["students"] if s["student_id"] == "24801001")
    assert sv1["calc_qt_raw"] == pytest.approx(8.625, abs=0.01)
    assert sv1["calc_qt"] == pytest.approx(8.5, abs=0.05)
    assert sv1["calc_ck"] == pytest.approx(8.5, abs=0.05)
    assert sv1["calc_total"] == pytest.approx(0.4 * sv1["calc_qt"] + 0.6 * sv1["calc_ck"], abs=0.05)

    # Verify SE2026 now appears in /api/v1/courses dynamically
    rc = client.get("/api/v1/courses", headers=headers)
    assert rc.status_code == 200
    assert "SE2026" in {c["code"] for c in rc.json()}

    # Verify all exports work cleanly for 5-CLO unseen course (5 XLSX + 2 DOCX + 1 PDF + 8-file ZIP)
    for kind in ("tinh_clo", "bm04", "bm05ab", "bm06", "rubric_docx", "rubric_pdf", "so_theo_doi_docx", "zip"):
        rx = client.get(f"/api/v1/batches/{b['id']}/export/{kind}", headers=headers)
        assert rx.status_code == 200, f"Export {kind} failed: {rx.text}"
        assert len(rx.content) > 500
        if kind in ("tinh_clo", "bm04", "bm05ab", "bm06"):
            wb = openpyxl.load_workbook(io.BytesIO(rx.content), data_only=False)
            assert wb._external_links == []
            if kind == "bm06":
                assert wb.sheetnames == ["CLO1", "CLO2", "CLO3", "CLO4", "CLO5"]
        elif kind == "zip":
            with zipfile.ZipFile(io.BytesIO(rx.content)) as zf:
                assert len(zf.namelist()) == 8
                assert any(name.endswith(".pdf") for name in zf.namelist())


def test_edit_unseen_course_rules_and_recalculate_batch(client: TestClient):
    token = _login(client, "admin", "admin1234")
    headers = {"Authorization": f"Bearer {token}"}
    raw_bytes = _build_se2026_bytes()

    r_up = client.post(
        "/api/v1/batches/upload",
        headers=headers,
        files={"file": ("SE2026_Grades.xlsx", raw_bytes)},
        data={"course_code": "AUTO"},
    )
    assert r_up.status_code == 200
    b = r_up.json()
    bid = b["id"]
    # Check SV2 (24801002): QT=7.5, CK=8.0 -> at 40/60 HP = 7.8
    orig_sv2_total = next(s for s in b["students"] if s["student_id"] == "24801002")["calc_total"]

    # Fetch saved SE2026 preset, modify QT/CK to 70/30 via PUT /api/v1/courses/SE2026
    courses = client.get("/api/v1/courses", headers=headers).json()
    se_preset = next(c for c in courses if c["code"] == "SE2026")
    se_preset["qt_weight"] = 0.7
    se_preset["ck_weight"] = 0.3
    for cr in se_preset["criteria"]:
        if cr["component"] == "QT":
            cr["weight_hp"] = round(cr["weight_in_component"] * 0.7, 6)
        else:
            cr["weight_hp"] = round(cr["weight_in_component"] * 0.3, 6)

    r_put = client.put("/api/v1/courses/SE2026", headers=headers, json=se_preset)
    assert r_put.status_code == 200, r_put.text

    # Recalculate batch with empty body (pulls updated DB preset)
    r_rec = client.post(f"/api/v1/batches/{bid}/recalculate", headers=headers, json={})
    assert r_rec.status_code == 200, r_rec.text
    recalc_b = r_rec.json()
    sv2_new = next(s for s in recalc_b["students"] if s["student_id"] == "24801002")
    # At 70/30: 0.7*7.5 + 0.3*8.0 = 7.65 -> ROUND_HALF_UP(..., 1) = 7.7 != orig 7.8
    assert sv2_new["calc_total"] == pytest.approx(7.7, abs=0.01)
    assert sv2_new["calc_total"] != orig_sv2_total

    # Recalculate again with inline preset override switching QT/CK to 20/80
    se_preset["qt_weight"] = 0.2
    se_preset["ck_weight"] = 0.8
    for cr in se_preset["criteria"]:
        cr["weight_hp"] = round(cr["weight_in_component"] * (0.2 if cr["component"] == "QT" else 0.8), 6)
    r_rec2 = client.post(f"/api/v1/batches/{bid}/recalculate", headers=headers, json=se_preset)
    assert r_rec2.status_code == 200, r_rec2.text
    sv2_recalc2 = next(s for s in r_rec2.json()["students"] if s["student_id"] == "24801002")
    # At 20/80: 0.2*7.5 + 0.8*8.0 = 7.9
    assert sv2_recalc2["calc_total"] == pytest.approx(7.9, abs=0.01)


def test_unseen_ai3010_zip_bundle_with_rubric_qt_ck_sheets_not_cmp6086(client: TestClient):
    token = _login(client, "admin", "admin1234")
    headers = {"Authorization": f"Bearer {token}"}
    zbytes = _build_ai3010_zip_bytes()

    r_up = client.post(
        "/api/v1/batches/upload",
        headers=headers,
        files={"file": ("AI3010_Bundle.zip", zbytes)},
        data={"course_code": "AUTO"},
    )
    assert r_up.status_code == 200, r_up.text
    b = r_up.json()
    # Must NOT be misclassified as CMP6086 despite sharing "Rubric QT" / "Rubric CK" sheet names
    assert b["course_code"] == "AI3010"
    assert b["student_count"] == 2
    assert set(b["summary"]["clos"].keys()) == {"CLO1", "CLO2", "CLO3"}
    assert any("AI3010_DCCT.docx" in d["filename"] for d in b["extracted_documents"])


def test_unseen_db2044_additive_ck_and_absent_v(client: TestClient):
    token = _login(client, "admin", "admin1234")
    headers = {"Authorization": f"Bearer {token}"}
    raw_bytes = _build_db2044_bytes()

    r_inf = client.post(
        "/api/v1/courses/infer",
        headers=headers,
        files={"file": ("DB2044_Database.xlsx", raw_bytes)},
    )
    assert r_inf.status_code == 200, r_inf.text
    preset = r_inf.json()["preset"]
    assert preset["code"] == "DB2044"
    ck_criteria = [c for c in preset["criteria"] if c["component"] == "CK"]
    assert len(ck_criteria) == 3
    assert all(c["scoring_mode"] == "additive" for c in ck_criteria)

    r_up = client.post(
        "/api/v1/batches/upload",
        headers=headers,
        files={"file": ("DB2044_Database.xlsx", raw_bytes)},
        data={"course_code": "AUTO"},
    )
    assert r_up.status_code == 200, r_up.text
    b = r_up.json()
    assert b["summary"]["absent_count"] == 1
    sv1 = next(s for s in b["students"] if s["student_id"] == "24703001")
    # SV1: CK = 2.5 + 3.5 + 2.0 = 8.0, QT = 8.0 -> total = 8.0
    assert sv1["calc_ck"] == pytest.approx(8.0, abs=0.05)
    assert sv1["calc_total"] == pytest.approx(8.0, abs=0.05)


def test_unseen_lab109_100pct_qt_formula_only_weights_and_2_clos(client: TestClient):
    token = _login(client, "admin", "admin1234")
    headers = {"Authorization": f"Bearer {token}"}
    raw_bytes = _build_lab109_bytes()

    r_inf = client.post(
        "/api/v1/courses/infer",
        headers=headers,
        files={"file": ("LAB109_Practice.xlsx", raw_bytes)},
    )
    assert r_inf.status_code == 200, r_inf.text
    preset = r_inf.json()["preset"]
    assert preset["code"] == "LAB109"
    assert preset["has_ck"] is False
    assert preset["qt_weight"] == pytest.approx(1.0, abs=0.01)
    assert preset["ck_weight"] == pytest.approx(0.0, abs=0.01)
    assert [c["weight_hp"] for c in preset["criteria"]] == pytest.approx([0.3, 0.7], abs=0.01)
    assert [c["code"] for c in preset["clos"]] == ["CLO1", "CLO2"]

    r_up = client.post(
        "/api/v1/batches/upload",
        headers=headers,
        files={"file": ("LAB109_Practice.xlsx", raw_bytes)},
        data={"course_code": "AUTO"},
    )
    assert r_up.status_code == 200, r_up.text
    b = r_up.json()
    # SV1: 8.0*0.3 + 9.0*0.7 = 2.4 + 6.3 = 8.7
    sv1 = next(s for s in b["students"] if s["student_id"] == "24604001")
    # Raw 8.0*0.3 + 9.0*0.7 = 8.7 -> MROUND(8.7, 0.5) = 8.5
    assert sv1["calc_qt_raw"] == pytest.approx(8.7, abs=0.05)
    assert sv1["calc_total"] == pytest.approx(8.5, abs=0.05)

    rx = client.get(f"/api/v1/batches/{b['id']}/export/bm06", headers=headers)
    assert rx.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(rx.content), data_only=False)
    assert wb.sheetnames == ["CLO1", "CLO2"]


def test_custom_unseen_course_rbac_isolation_vs_locked_courses(client: TestClient):
    t_cmp = _login(client, "gv_cmp6086", "demo1234")
    t_cos = _login(client, "gv_cos120", "demo1234")
    t_adm = _login(client, "admin", "admin1234")

    # Build brand-new unseen course NET401 uploaded by gv_cmp6086
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "QuaTrinh"
    ws["A1"] = "Học phần: NET401 - Network Security"
    ws.append(["STT", "MSSV", "Họ và tên", "Lab Security (100% - CLO1)", "Điểm QT"])
    ws.append([1, "24505001", "Phạm An", 8.5, "=D3"])
    buf = io.BytesIO()
    wb.save(buf)

    r_up = client.post(
        "/api/v1/batches/upload",
        headers={"Authorization": f"Bearer {t_cmp}"},
        files={"file": ("NET401.xlsx", buf.getvalue())},
        data={"course_code": "AUTO"},
    )
    assert r_up.status_code == 200, r_up.text
    bid = r_up.json()["id"]
    assert r_up.json()["course_code"] == "NET401"

    # Owner gv_cmp6086 sees NET401 in /api/v1/batches
    owner_batches = client.get("/api/v1/batches", headers={"Authorization": f"Bearer {t_cmp}"}).json()
    assert any(x["id"] == bid and x["course_code"] == "NET401" for x in owner_batches)

    # Another lecturer (gv_cos120) must get HTTP 403 on NET401
    assert client.get(f"/api/v1/batches/{bid}", headers={"Authorization": f"Bearer {t_cos}"}).status_code == 403
    assert client.post("/api/v1/batches/demo/COS120", headers={"Authorization": f"Bearer {t_cmp}"}).status_code == 403

    # Admin can access NET401
    assert client.get(f"/api/v1/batches/{bid}", headers={"Authorization": f"Bearer {t_adm}"}).status_code == 200
