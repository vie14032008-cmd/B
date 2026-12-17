"""Automated QA Verification Suite for Items 01–06 (Input Validation, Blank vs 0, Per-Student CLO, Reconciliation, Rounding, & CMP6086 Retest)."""

from __future__ import annotations

import io
import os
import sys
from pathlib import Path
from typing import Callable

import openpyxl
import pytest
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

DATA_GV = Path(os.environ.get("DATA_GV_DIR") or (REPO_ROOT.parent / "data_GV"))
CMP6086_XLSX = DATA_GV / "Input_CMP6086" / "Input_CMP6086" / "Rubric Bảng điểm QT-CK 26DKHA1.xlsx"


@pytest.fixture()
def client(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "test_qt06_6items.db"
    monkeypatch.setenv("QT06_DB_PATH", str(db_file))
    monkeypatch.setenv("SERVICE_MODE", "embedded")
    monkeypatch.setenv("DATA_GV_DIR", str(DATA_GV))

    from services.shared.service_loader import load_service_module

    gw = load_service_module("api-gateway", "main")
    with TestClient(gw.app) as c:
        yield c


def _login(client: TestClient, username: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _mutate_cmp6086_copy(mutator: Callable[[openpyxl.Workbook], None]) -> bytes:
    """Load a fresh in-memory copy of real CMP6086 workbook (preserving evaluated numeric values), apply mutator, and return xlsx bytes."""
    wb = openpyxl.load_workbook(CMP6086_XLSX, data_only=True)
    try:
        mutator(wb)
        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()
    finally:
        wb.close()


def _upload_xlsx(
    client: TestClient,
    headers: dict[str, str],
    xlsx_bytes: bytes,
    *,
    filename: str = "CMP6086_test_copy.xlsx",
    course_code: str = "CMP6086",
    class_code: str = "26DKHA1",
):
    return client.post(
        "/api/v1/batches/upload",
        headers=headers,
        files={
            "file": (
                filename,
                xlsx_bytes,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
        data={"course_code": course_code, "class_code": class_code},
    )


def test_item01_pre_calculation_input_validation_blocks_errors(client: TestClient):
    """Item 01: Missing columns, missing/duplicate MSSV, out-of-range score, and weights != 100% block calculation."""
    headers = _login(client, "gv_cmp6086", "demo1234")
    admin_headers = _login(client, "admin", "admin1234")

    # (a) Missing required header column (clear Rubric QT!F7)
    bad_col = _mutate_cmp6086_copy(lambda wb: wb["Rubric QT"].__setitem__("F7", None))
    r_col = _upload_xlsx(client, headers, bad_col, filename="bad_missing_col.xlsx")
    assert r_col.status_code == 422, r_col.text
    d_col = r_col.json()["detail"]
    assert d_col["code"] == "INPUT_VALIDATION_FAILED"
    assert any("Rubric QT" in e and "cột F" in e and "Cách sửa" in e for e in d_col["errors"])

    # (b) Missing MSSV on student row (clear Rubric QT!B10 while keeping name & scores)
    bad_mssv = _mutate_cmp6086_copy(lambda wb: wb["Rubric QT"].__setitem__("B10", None))
    r_mssv = _upload_xlsx(client, headers, bad_mssv, filename="bad_missing_mssv.xlsx")
    assert r_mssv.status_code == 422, r_mssv.text
    errs_mssv = r_mssv.json()["detail"]["errors"]
    assert any("Rubric QT" in e and "dòng 10" in e and "cột B" in e and "Thiếu MSSV" in e for e in errs_mssv)

    # (c) Duplicate MSSV (row 9 duplicates row 8 MSSV 26806400002)
    def _dup_mssv(wb: openpyxl.Workbook):
        wb["Rubric QT"]["B9"] = wb["Rubric QT"]["B8"].value
        wb["Rubric CK"]["B9"] = wb["Rubric CK"]["B8"].value

    bad_dup = _mutate_cmp6086_copy(_dup_mssv)
    r_dup = _upload_xlsx(client, headers, bad_dup, filename="bad_dup_mssv.xlsx")
    assert r_dup.status_code == 422, r_dup.text
    errs_dup = r_dup.json()["detail"]["errors"]
    assert any("Trùng MSSV" in e and "26806400002" in e and "dòng 9" in e and "Cách sửa" in e for e in errs_dup)

    # (d) Out-of-range score (11 on 10-point scale at Rubric QT!F8)
    bad_score = _mutate_cmp6086_copy(lambda wb: wb["Rubric QT"].__setitem__("F8", 11))
    r_score = _upload_xlsx(client, headers, bad_score, filename="bad_score_11.xlsx")
    assert r_score.status_code == 422, r_score.text
    errs_score = r_score.json()["detail"]["errors"]
    assert any("Rubric QT" in e and "dòng 8" in e and "cột F" in e and "11" in e and "[0, 10]" in e for e in errs_score)

    # (e) Header weights != 100% (change Rubric QT!E7 from 40% to 55% -> 115%)
    bad_w = _mutate_cmp6086_copy(
        lambda wb: wb["Rubric QT"].__setitem__("E7", "Chuyên cần, tích cực (55%) CLO4")
    )
    r_w = _upload_xlsx(client, headers, bad_w, filename="bad_weight_115.xlsx")
    assert r_w.status_code == 422, r_w.text
    errs_w = r_w.json()["detail"]["errors"]
    assert any("115%" in e and "100%" in e and "Rubric QT" in e for e in errs_w)

    # (f) Course preset API also rejects weights != 100%
    courses = client.get("/api/v1/courses", headers=admin_headers).json()
    preset = next(c for c in courses if c["code"] == "CMP6086")
    preset["qt_weight"] = 0.6
    preset["ck_weight"] = 0.6
    r_put = client.put("/api/v1/courses/CMP6086", headers=admin_headers, json=preset)
    assert r_put.status_code == 422, r_put.text
    assert r_put.json()["detail"]["code"] == "WEIGHT_VALIDATION_FAILED"

    # Confirm no broken batches were persisted while blocked
    assert client.get("/api/v1/batches", headers=headers).json() == []


def test_item02_blank_vs_valid_zero_exempt_and_finalize_gate(client: TestClient):
    """Item 02: Genuine 0 stays valid; blank cells tagged 'Thiếu điểm' and 'M' tagged 'Miễn (M)' require confirmation before finalize."""
    headers = _login(client, "gv_cmp6086", "demo1234")

    # Leave Rubric QT!F8 blank (CW1 for student 26806400002), while student 26806420002 retains genuine 0 scores
    blank_copy = _mutate_cmp6086_copy(lambda wb: wb["Rubric QT"].__setitem__("F8", None))
    r = _upload_xlsx(client, headers, blank_copy, filename="cmp6086_one_blank.xlsx")
    assert r.status_code == 200, r.text
    b = r.json()
    bid = b["id"]

    # Genuine 0 student (26806420002 Phạm Trần Ngọc Tú) must NOT be tagged as missing or absent
    st_zero = next(s for s in b["students"] if s["student_id"] == "26806420002")
    assert st_zero["raw_scores"]["CW1"] == 0.0
    assert st_zero["raw_scores"]["CW2"] == 0.0
    assert st_zero["raw_scores"]["EXAM"] == 0.0
    assert st_zero["missing_fields"] == []
    assert st_zero["absent_fields"] == []
    assert st_zero["exempt_fields"] == []

    # Blank cell student (26806400002) MUST be tagged in missing_fields, distinct from valid 0
    st_blank = next(s for s in b["students"] if s["student_id"] == "26806400002")
    assert st_blank["raw_scores"]["CW1"] is None
    assert st_blank["missing_fields"] == ["CW1"]
    assert st_blank["is_absent"] is False
    assert b["summary"]["missing_score_student_count"] == 1
    assert any("Thiếu điểm" in w and "Rubric QT" in w and "dòng 8" in w for w in b["warnings"])

    # Reconcile any discrepancy caused by Excel cached QT=9 vs recalculated QT=7.5 first
    for st in b["students"]:
        if st["has_discrepancy"]:
            for fld in st["discrepancy_fields"]:
                r_rec = client.post(
                    f"/api/v1/batches/{bid}/students/{st['student_id']}/reconcile",
                    headers=headers,
                    json={"field_name": fld, "chosen_source": "app", "reason": "Xác nhận theo ô trống CW1."},
                )
                assert r_rec.status_code == 200, r_rec.text

    # Finalize without explicit confirmation MUST still be blocked (HTTP 400) because of 'Thiếu điểm'
    r_fin_still_blocked = client.post(f"/api/v1/batches/{bid}/finalize", headers=headers)
    assert r_fin_still_blocked.status_code == 400
    assert "Thiếu điểm" in r_fin_still_blocked.text

    # Explicit confirmation unlocks finalize and records audit note
    r_fin_ok = client.post(
        f"/api/v1/batches/{bid}/finalize",
        headers=headers,
        json={
            "confirm_missing_scores": True,
            "missing_score_rule": "SV chưa nộp CW1 — xác nhận chốt theo quy định học phần.",
        },
    )
    assert r_fin_ok.status_code == 200, r_fin_ok.text
    fin_body = r_fin_ok.json()
    assert fin_body["status"] == "finalized"
    assert any("Xác nhận chốt sổ" in w for w in fin_body["warnings"])

    # Also verify Exempt ('M') cell requires confirmation before finalize
    exempt_copy = _mutate_cmp6086_copy(lambda wb: wb["Rubric QT"].__setitem__("F8", "M"))
    r_ex = _upload_xlsx(client, headers, exempt_copy, filename="cmp6086_exempt_m.xlsx")
    assert r_ex.status_code == 200, r_ex.text
    b_ex = r_ex.json()
    st_ex = next(s for s in b_ex["students"] if s["student_id"] == "26806400002")
    assert st_ex["exempt_fields"] == ["CW1"]
    assert st_ex["missing_fields"] == []
    assert b_ex["summary"]["exempt_student_count"] == 1
    assert client.post(f"/api/v1/batches/{b_ex['id']}/finalize", headers=headers).status_code == 400


def test_item03_04_05_per_clo_details_partial_reconciliation_and_dual_rounding(client: TestClient):
    """Items 03, 04, 05: Per-student CLO details, two-tier thresholds, partial HP reconciliation, and BM05a vs TongHop_CLO rounding."""
    headers_cmp = _login(client, "gv_cmp6086", "demo1234")
    headers_1048 = _login(client, "gv_cmp1048", "demo1234")

    # 1. CMP6086 Rubric upload (no HP column in Excel)
    r = _upload_xlsx(client, headers_cmp, CMP6086_XLSX.read_bytes(), filename=CMP6086_XLSX.name)
    assert r.status_code == 200, r.text
    b = r.json()
    bid = b["id"]

    # Item 03: Two separate thresholds (60% individual vs 70% class) & exact per-student CLO details
    assert b["summary"]["individual_threshold_pct"] == 60.0
    assert b["summary"]["class_threshold_pct"] == 70.0

    st0 = next(s for s in b["students"] if s["student_id"] == "26806400002")
    assert set(st0["clo_details"].keys()) == {"CLO1", "CLO2", "CLO3", "CLO4"}
    assert st0["clo_details"]["CLO1"] == {
        "clo_code": "CLO1",
        "earned": 0.75,
        "max_point": 1.0,
        "pct": 75.0,
        "threshold_point": 0.6,
        "passed": True,
        "status_label": "Đạt",
    }
    assert st0["clo_details"]["CLO2"]["earned"] == 3.3
    assert st0["clo_details"]["CLO2"]["max_point"] == 4.0
    assert st0["clo_details"]["CLO2"]["pct"] == 82.5
    assert st0["clo_details"]["CLO2"]["status_label"] == "Đạt"

    st_tu = next(s for s in b["students"] if s["student_id"] == "26806420002")
    assert st_tu["clo_details"]["CLO1"]["earned"] == 0.0
    assert st_tu["clo_details"]["CLO1"]["pct"] == 0.0
    assert st_tu["clo_details"]["CLO1"]["passed"] is False
    assert st_tu["clo_details"]["CLO1"]["status_label"] == "Chưa đạt"
    assert st_tu["clo_details"]["CLO3"]["passed"] is False
    assert st_tu["clo_details"]["CLO3"]["status_label"] == "Chưa đạt"
    assert st_tu["clo_details"]["CLO2"]["status_label"] == "Đạt"

    # Item 04: Reconciliation status MUST NOT say "Khớp hoàn toàn" when Excel lacks HP total
    assert b["summary"]["partial_reconciliation_count"] == 10
    assert b["summary"]["full_match_count"] == 0
    for st in b["students"]:
        assert st["excel_total"] is None
        assert st["missing_excel_fields"] == ["HP"]
        assert st["reconciliation_status"] == "partial_missing_total"
        assert st["reconciliation_label"] == "Khớp một phần – thiếu điểm học phần từ Excel"

    # Compare with CMP1048 TinhCLO where QT, CK, and HP are all present and match -> "Khớp hoàn toàn"
    r_1048 = client.post("/api/v1/batches/demo/CMP1048", headers=headers_1048)
    assert r_1048.status_code == 200, r_1048.text
    b_1048 = r_1048.json()
    assert b_1048["summary"]["full_match_count"] == 29
    assert b_1048["summary"]["partial_reconciliation_count"] == 0
    assert all(
        s["reconciliation_status"] == "full_match" and s["reconciliation_label"] == "Khớp hoàn toàn"
        for s in b_1048["students"]
    )

    # Item 05: Dual rounding verification on QT=9.0, CK=8.5 -> raw 8.75, BM05a=8.8, TongHop_CLO=9.0
    assert st0["calc_qt"] == 9.0
    assert st0["calc_ck"] == 8.5
    assert st0["calc_total_raw"] == 8.75
    assert st0["calc_total"] == 8.8
    assert st0["calc_total_mround"] == 9.0

    # Verify exported BM05a & TongHop_CLO formulas match template rounding specs
    r_bm05 = client.get(f"/api/v1/batches/{bid}/export/bm05ab", headers=headers_cmp)
    assert r_bm05.status_code == 200
    wb5 = openpyxl.load_workbook(io.BytesIO(r_bm05.content), data_only=False)
    assert str(wb5["BM05a"]["O29"].value) == "=ROUND(M29*0.5+N29*0.5,1)"

    r_tinh = client.get(f"/api/v1/batches/{bid}/export/tinh_clo", headers=headers_cmp)
    assert r_tinh.status_code == 200
    wb_t = openpyxl.load_workbook(io.BytesIO(r_tinh.content), data_only=False)
    assert str(wb_t["TongHop_CLO"]["K5"].value) == "=ROUND(Bang1_QT!I5*0.5+Bang2_CK!I5*0.5,1)"
    assert str(wb_t["TongHop_CLO"]["L5"].value) == "=MROUND(Bang1_QT!I5*0.5+Bang2_CK!I5*0.5,0.5)"


def test_item06_sequential_error_injection_fix_and_reimport_cmp6086_baseline(client: TestClient):
    """Item 06: On a copy of CMP6086, inject (1) duplicate MSSV, (2) score 11, (3) blank cell, then fix & re-import matching Golden baseline."""
    headers = _login(client, "gv_cmp6086", "demo1234")

    # Step 1: Duplicate MSSV -> blocked (HTTP 422)
    def _inject_dup(wb: openpyxl.Workbook):
        wb["Rubric QT"]["B9"] = "26806400002"
        wb["Rubric CK"]["B9"] = "26806400002"

    r1 = _upload_xlsx(client, headers, _mutate_cmp6086_copy(_inject_dup), filename="step1_dup_mssv.xlsx")
    assert r1.status_code == 422, r1.text
    assert any("Trùng MSSV" in e for e in r1.json()["detail"]["errors"])

    # Step 2: Score 11 on 10-point scale -> blocked (HTTP 422)
    r2 = _upload_xlsx(
        client,
        headers,
        _mutate_cmp6086_copy(lambda wb: wb["Rubric QT"].__setitem__("F8", 11)),
        filename="step2_score_11.xlsx",
    )
    assert r2.status_code == 422, r2.text
    assert any("11" in e and "[0, 10]" in e for e in r2.json()["detail"]["errors"])

    # Step 3: One blank score cell -> parsed with 'Thiếu điểm' warning & finalize blocked until confirmed
    r3 = _upload_xlsx(
        client,
        headers,
        _mutate_cmp6086_copy(lambda wb: wb["Rubric QT"].__setitem__("F8", None)),
        filename="step3_blank_cell.xlsx",
    )
    assert r3.status_code == 200, r3.text
    b3 = r3.json()
    assert b3["summary"]["missing_score_student_count"] == 1
    assert client.post(f"/api/v1/batches/{b3['id']}/finalize", headers=headers).status_code == 400

    # Step 4: Fix all errors back to clean CMP6086 copy and re-import -> exact 10 students & Golden baseline metrics
    fixed_bytes = _mutate_cmp6086_copy(lambda wb: None)
    r4 = _upload_xlsx(client, headers, fixed_bytes, filename="step4_fixed_cmp6086.xlsx")
    assert r4.status_code == 200, r4.text
    b4 = r4.json()
    assert b4["student_count"] == 10
    assert b4["discrepancy_count"] == 0
    assert b4["summary"]["missing_score_student_count"] == 0
    assert b4["summary"]["exempt_student_count"] == 0
    assert b4["summary"]["average_score"] == 9.15

    clos = b4["summary"]["clos"]
    assert clos["CLO1"]["passed"] == 9 and clos["CLO1"]["rate_pct"] == 90.0
    assert clos["CLO2"]["passed"] == 10 and clos["CLO2"]["rate_pct"] == 100.0
    assert clos["CLO3"]["passed"] == 9 and clos["CLO3"]["rate_pct"] == 90.0
    assert clos["CLO4"]["passed"] == 10 and clos["CLO4"]["rate_pct"] == 100.0

    # Finalize clean re-imported batch succeeds cleanly without errors
    r_fin = client.post(f"/api/v1/batches/{b4['id']}/finalize", headers=headers)
    assert r_fin.status_code == 200, r_fin.text
    assert r_fin.json()["status"] == "finalized"
