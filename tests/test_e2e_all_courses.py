"""End-to-End Pytest Suite covering all 4 real datasets, RBAC, Reconciliation, Exports, ETag 304, Mobile DTO, Perf, and AI Agent."""

from __future__ import annotations

import io
import os
import sys
import time
import zipfile
from pathlib import Path

import docx
import openpyxl
import pymupdf
import pytest
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

DATA_GV = Path(os.environ.get("DATA_GV_DIR") or (REPO_ROOT.parent / "data_GV"))


@pytest.fixture()
def client(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "test_qt06.db"
    monkeypatch.setenv("QT06_DB_PATH", str(db_file))
    monkeypatch.setenv("SERVICE_MODE", "embedded")
    monkeypatch.setenv("DATA_GV_DIR", str(DATA_GV))

    from services.shared.service_loader import load_service_module

    gw = load_service_module("api-gateway", "main")
    with TestClient(gw.app) as c:
        yield c


def _login(client: TestClient, username: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def test_health_and_courses(client: TestClient):
    r = client.get("/health")
    assert r.status_code == 200
    assert "X-Process-Time-Ms" in r.headers
    assert r.json()["service_mode"] == "embedded"

    rc = client.get("/api/v1/courses")
    assert rc.status_code == 200
    codes = {c["code"] for c in rc.json()}
    assert {"CMP6086", "CMP1048", "COS120", "COS120_CHECKLIST", "COS321"}.issubset(codes)


def _assert_clean_bm04_and_bm05(client: TestClient, bid: int, headers: dict[str, str], n: int, expected_t2_sum: str):
    r4 = client.get(f"/api/v1/batches/{bid}/export/bm04", headers=headers)
    assert r4.status_code == 200
    wb4 = openpyxl.load_workbook(io.BytesIO(r4.content), data_only=False)
    assert wb4._external_links == []
    assert len(wb4["Sheet1"].merged_cells.ranges) >= 25
    ws4 = wb4["Sheet1"]
    t2_formulas = [
        str(ws4.cell(r, 4).value)
        for r in range(25, ws4.max_row + 1)
        if isinstance(ws4.cell(r, 4).value, str) and ws4.cell(r, 4).value.startswith("=SUM(")
    ]
    assert expected_t2_sum in t2_formulas, f"Expected {expected_t2_sum} in BM04 Table 2, got {t2_formulas}"

    r5 = client.get(f"/api/v1/batches/{bid}/export/bm05ab", headers=headers)
    assert r5.status_code == 200
    wb5 = openpyxl.load_workbook(io.BytesIO(r5.content), data_only=False)
    assert wb5._external_links == []
    ws_a, ws_b = wb5["BM05a"], wb5["BM05b"]
    assert len(ws_a.merged_cells.ranges) >= 20
    assert len(ws_b.merged_cells.ranges) >= 150
    assert len(ws_b._charts) == 3
    assert ws_a["N20"].value is None
    assert ws_a["B28"].value is None
    for row in ws_a.iter_rows(values_only=True):
        assert "2011068944" not in [str(v) for v in row if v is not None]

    delta_b = n - 31
    last_st = 18 + n - 1
    hist_first_r = 72 + delta_b
    hist_tot_r = 112 + delta_b
    assert ws_b.cell(hist_first_r, 5).value == f'=COUNTIFS($E$18:$E${last_st},">="&C{hist_first_r},$E$18:$E${last_st},"<="&C{hist_first_r+1})'
    assert ws_b.cell(hist_tot_r, 5).value == f"=SUM(E{hist_first_r}:E{111 + delta_b})"
    assert ws_b.cell(69 + delta_b, 5).value == f"=SUM(E{51 + delta_b}:E{68 + delta_b})"
    if n != 31:
        for row in ws_b.iter_rows(values_only=True):
            for v in row:
                if isinstance(v, str) and v.startswith("="):
                    assert "E18:E48" not in v, f"Stale E18:E48 in {v}"
                    assert "A48" not in v, f"Stale A48 in {v}"
                    assert "E72:E111" not in v, f"Stale E72:E111 in {v}"


def test_cmp6086_xlsx_and_zip_match_golden(client: TestClient):
    token = _login(client, "gv_cmp6086", "demo1234")
    headers = {"Authorization": f"Bearer {token}"}

    # 1. ZIP Demo trigger (Input_CMP6086.zip)
    r_zip = client.post("/api/v1/batches/demo/CMP6086", headers=headers)
    assert r_zip.status_code == 200, r_zip.text
    b_zip = r_zip.json()
    assert b_zip["student_count"] == 10
    assert b_zip["discrepancy_count"] == 0

    clos = b_zip["summary"]["clos"]
    assert clos["CLO1"]["passed"] == 9 and clos["CLO1"]["rate_pct"] == 90.0
    assert clos["CLO2"]["passed"] == 10 and clos["CLO2"]["rate_pct"] == 100.0
    assert clos["CLO3"]["passed"] == 9 and clos["CLO3"]["rate_pct"] == 90.0
    assert clos["CLO4"]["passed"] == 10 and clos["CLO4"]["rate_pct"] == 100.0

    # 2. Direct .xlsx upload (Rubric Bảng điểm QT-CK 26DKHA1.xlsx)
    xlsx_path = DATA_GV / "Input_CMP6086" / "Input_CMP6086" / "Rubric Bảng điểm QT-CK 26DKHA1.xlsx"
    with open(xlsx_path, "rb") as f:
        r_xlsx = client.post(
            "/api/v1/batches/upload",
            headers=headers,
            files={"file": (xlsx_path.name, f.read(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
            data={"course_code": "CMP6086", "class_code": "26DKHA1"},
        )
    assert r_xlsx.status_code == 200, r_xlsx.text
    b_xlsx = r_xlsx.json()
    assert b_xlsx["student_count"] == 10

    # Check dual rounding values on student 26806400002 (Đỗ Minh Chiến): QT=9.0, CK=8.5, ROUND=8.8, MROUND=9.0
    st0 = next(s for s in b_xlsx["students"] if s["student_id"] == "26806400002")
    assert st0["calc_qt"] == 9.0
    assert st0["calc_ck"] == 8.5
    assert st0["calc_total"] == 8.8
    assert st0["calc_total_mround"] == 9.0

    # 3. Golden TinhCLO workbook upload detects dual-rounding discrepancy (8.8 vs 9.0)
    golden_tinh = DATA_GV / "CMP6086_BM_QT06_TinhCLO" / "CMP6086_BM_QT06_TinhCLO" / "CMP6086_Tinh diem CLO (Bang 1, Bang 2, Tong hop).xlsx"
    with open(golden_tinh, "rb") as f:
        r_gold = client.post(
            "/api/v1/batches/upload",
            headers=headers,
            files={"file": (golden_tinh.name, f.read())},
            data={"course_code": "CMP6086"},
        )
    assert r_gold.status_code == 200
    assert r_gold.json()["discrepancy_count"] > 0

    # 4. Assert BM04 & BM05a,b formula integrity for n=10
    _assert_clean_bm04_and_bm05(client, b_zip["id"], headers, n=10, expected_t2_sum="=SUM(D33:D40)")

    # 5. Assert 100% Golden Fidelity across TinhDiemCLO, BM05a, BM06, Rubric DOCX/PDF, So theo doi + Chart & 8-file ZIP
    bid = b_zip["id"]
    rt = client.get(f"/api/v1/batches/{bid}/export/tinh_clo", headers=headers)
    assert rt.status_code == 200
    wb_t = openpyxl.load_workbook(io.BytesIO(rt.content), data_only=False)
    assert wb_t["Bang1_QT"]["J5"].value == "=F5*0.1"
    assert wb_t["Bang2_CK"]["J5"].value == "=E5*0.15+F5*0.15"
    assert wb_t["TongHop_CLO"]["E5"].value == "=Bang1_QT!J5"
    assert wb_t["TongHop_CLO"]["F5"].value == "=Bang1_QT!K5+Bang2_CK!J5"
    assert wb_t["TongHop_CLO"]["M4"].value == "Lệch"
    assert "COUNTIF" in str(wb_t["TongHop_CLO"]["E18"].value)
    assert len(wb_t["TongHop_CLO"]._charts) >= 1

    r5a = client.get(f"/api/v1/batches/{bid}/export/bm05ab", headers=headers)
    wb_5 = openpyxl.load_workbook(io.BytesIO(r5a.content), data_only=False)
    assert wb_5["BM05a"]["P29"].value is None
    assert wb_5["BM05a"]["Q29"].value is None
    assert str(wb_5["BM05a"]["O29"].value).startswith("=ROUND(")

    r6 = client.get(f"/api/v1/batches/{bid}/export/bm06", headers=headers)
    wb_6 = openpyxl.load_workbook(io.BytesIO(r6.content), data_only=False)
    assert len(wb_6["CLO1"].merged_cells.ranges) >= 12
    assert "CW1" in str(wb_6["CLO1"]["E14"].value)
    assert wb_6["CLO1"]["D18"].value == 0.75
    assert wb_6["CLO1"]["E18"].value == 7.5
    assert wb_6["CLO1"]["E26"].value == 0.0

    r_rd = client.get(f"/api/v1/batches/{bid}/export/rubric_docx", headers=headers)
    assert r_rd.status_code == 200
    d_rub = docx.Document(io.BytesIO(r_rd.content))
    assert len(d_rub.tables) >= 3
    assert len(d_rub.tables[0].columns) == 6
    qt_descs = {d_rub.tables[1].rows[r].cells[3].text.strip() for r in range(1, len(d_rub.tables[1].rows))}
    assert len(qt_descs) >= 3, f"Expected criterion-specific Rubric descriptors, got {qt_descs}"

    r_sd = client.get(f"/api/v1/batches/{bid}/export/so_theo_doi_docx", headers=headers)
    assert r_sd.status_code == 200
    d_std = docx.Document(io.BytesIO(r_sd.content))
    assert len(d_std.tables) >= 4
    assert len(d_std.inline_shapes) >= 1

    r_pdf = client.get(f"/api/v1/batches/{bid}/export/rubric_pdf", headers=headers)
    assert r_pdf.status_code == 200
    assert r_pdf.headers.get("content-type", "").startswith("application/pdf")
    pdoc = pymupdf.open(stream=r_pdf.content, filetype="pdf")
    assert pdoc.page_count >= 1
    pdf_txt = " ".join(" ".join(pg.get_text("text") for pg in pdoc).split())
    assert "RUBRIC" in pdf_txt and "CMP6086" in pdf_txt

    r_bundle = client.get(f"/api/v1/batches/{bid}/export/zip", headers=headers)
    assert r_bundle.status_code == 200
    assert "CMP6086_BM_QT06_TinhCLO.zip" in r_bundle.headers.get("content-disposition", "")
    with zipfile.ZipFile(io.BytesIO(r_bundle.content)) as zf:
        names = zf.namelist()
        assert len(names) == 8
        assert all(name.startswith("CMP6086_BM_QT06_TinhCLO/") for name in names)
        assert not any("__MACOSX" in name or ".DS_Store" in name for name in names)
        expected_files = {
            "CMP6086_BM_QT06_TinhCLO/CMP6086_Tinh diem CLO (Bang 1, Bang 2, Tong hop).xlsx",
            "CMP6086_BM_QT06_TinhCLO/2024_BM02b_QT06_DBCL_KH danh gia CDR CTDT_CMP6086.xlsx",
            "CMP6086_BM_QT06_TinhCLO/2024_BM04_QT06_DBCL_Tong hop KTDG dap ung CDR HP_CMP6086.xlsx",
            "CMP6086_BM_QT06_TinhCLO/2024_BM05a,b_QT06_DBCL_Tong hop du lieu diem cac bai KTDG HP_CMP6086.xlsx",
            "CMP6086_BM_QT06_TinhCLO/2024_BM06_QT06_DBCL_Danh gia CDR HP_CMP6086.xlsx",
            "CMP6086_BM_QT06_TinhCLO/[CMP6086] Rubric HP Nhap mon nganh Khoa hoc du lieu.docx",
            "CMP6086_BM_QT06_TinhCLO/[CMP6086] Rubric HP Nhap mon nganh Khoa hoc du lieu.pdf",
            "CMP6086_BM_QT06_TinhCLO/[CMP6086] So theo doi kiem tra danh gia Nhap mon nganh Khoa hoc du lieu.docx",
        }
        assert set(names) == expected_files


def test_cos120_51_students_and_anomalies(client: TestClient):
    token = _login(client, "gv_cos120", "demo1234")
    headers = {"Authorization": f"Bearer {token}"}

    r = client.post("/api/v1/batches/demo/COS120", headers=headers)
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["student_count"] == 51
    assert b["summary"]["absent_count"] == 5
    anomaly_codes = {a["code"] for a in b["anomalies"]}
    assert "FORMULA_ANOMALY" in anomaly_codes
    assert "MISSING_SUBQUESTION_COLUMNS" in anomaly_codes

    # Verify COS120 BM05a,b exports all 51/51 students cleanly with blank BM05a!B28 and zero external links
    rx_5ab = client.get(f"/api/v1/batches/{b['id']}/export/bm05ab", headers=headers)
    assert rx_5ab.status_code == 200
    wb_5ab = openpyxl.load_workbook(io.BytesIO(rx_5ab.content), data_only=False)
    assert wb_5ab._external_links == []
    ws_a = wb_5ab["BM05a"]
    ws_b = wb_5ab["BM05b"]
    assert ws_a["B28"].value is None
    mssvs_a = [ws_a.cell(r, 2).value for r in range(29, 29 + 51)]
    mssvs_b = [ws_b.cell(r, 2).value for r in range(18, 18 + 51)]
    assert len([m for m in mssvs_a if m]) == 51
    assert len([m for m in mssvs_b if m]) == 51
    assert all(str(ws_b.cell(r, 5).value).startswith("=BM05a!") for r in range(18, 18 + 51))
    _assert_clean_bm04_and_bm05(client, b["id"], headers, n=51, expected_t2_sum="=SUM(D32:D45)")

    # Verify COS120_CHECKLIST preset produces different CLO1/CLO2 max points (4.5 / 0.5 vs 4.0 / 1.0)
    r_chk = client.post("/api/v1/batches/demo/COS120_CHECKLIST", headers=headers)
    assert r_chk.status_code == 200
    clos_chk = r_chk.json()["summary"]["clos"]
    assert clos_chk["CLO1"]["max_point"] == 4.5
    assert clos_chk["CLO2"]["max_point"] == 0.5


def test_cos321_25_students_formula_swap_and_reconcile(client: TestClient):
    token = _login(client, "gv_cos120", "demo1234")
    headers = {"Authorization": f"Bearer {token}"}

    r = client.post("/api/v1/batches/demo/COS321", headers=headers)
    assert r.status_code == 200, r.text
    b = r.json()
    bid = b["id"]
    assert b["student_count"] == 25
    assert len(b["summary"]["clos"]) == 3  # 3 CLOs only!
    assert b["summary"]["absent_count"] == 4

    # Verify 'V' absent student (1911061715) has score=0 and letter_grade='F'
    absent_st = next(s for s in b["students"] if s["student_id"] == "1911061715")
    assert absent_st["is_absent"] is True
    assert absent_st["calc_qt"] == 0.0
    assert absent_st["letter_grade"] == "F"

    # Verify FORMULA_ANOMALY caught at Mẫu_bảng_điểm!L10
    crit_anomalies = [a for a in b["anomalies"] if a["code"] == "FORMULA_ANOMALY" and a["severity"] == "critical"]
    assert len(crit_anomalies) == 1
    assert crit_anomalies[0]["sheet"] == "Mẫu_bảng_điểm"
    assert "L10" in crit_anomalies[0]["cell"]

    # Verify 2 discrepant students (e.g. 2380602307 Nguyễn Hữu Trí: Excel 7.0 vs App 6.5)
    assert b["discrepancy_count"] == 2
    tri = next(s for s in b["students"] if s["student_id"] == "2380602307")
    assert tri["excel_qt"] == 7.0
    assert tri["calc_qt"] == 6.5
    assert tri["has_discrepancy"] is True

    # Mandatory reason check (empty reason must fail!)
    r_empty = client.post(
        f"/api/v1/batches/{bid}/students/2380602307/reconcile",
        headers=headers,
        json={"field_name": "QT", "chosen_source": "app", "reason": "   "},
    )
    assert r_empty.status_code in (400, 422)

    # Finalize must fail while discrepancies remain unreconciled
    r_fin_fail = client.post(f"/api/v1/batches/{bid}/finalize", headers=headers)
    assert r_fin_fail.status_code == 400

    # Reconcile all discrepant students with valid reasons
    for st in b["students"]:
        if st["has_discrepancy"]:
            for fld in st["discrepancy_fields"]:
                r_rec = client.post(
                    f"/api/v1/batches/{bid}/students/{st['student_id']}/reconcile",
                    headers=headers,
                    json={
                        "field_name": fld,
                        "chosen_source": "app",
                        "reason": "Chọn kết quả App theo đúng trọng số tiêu đề I8=10%, J8=15%.",
                    },
                )
                assert r_rec.status_code == 200, r_rec.text

    r_fin_ok = client.post(f"/api/v1/batches/{bid}/finalize", headers=headers)
    assert r_fin_ok.status_code == 200
    assert r_fin_ok.json()["status"] == "finalized"

    # Export all 5 Excel + 2 DOCX + 1 PDF + ZIP for 3-CLO COS321!
    for kind in ("tinh_clo", "bm02b", "bm04", "bm05ab", "bm06", "rubric_docx", "rubric_pdf", "so_theo_doi_docx", "zip"):
        rx = client.get(f"/api/v1/batches/{bid}/export/{kind}", headers=headers)
        assert rx.status_code == 200, f"Export {kind} failed: {rx.text}"
        assert len(rx.content) > 1000
        if kind == "bm06":
            wb = openpyxl.load_workbook(io.BytesIO(rx.content), data_only=False)
            assert wb.sheetnames == ["CLO1", "CLO2", "CLO3"]
            assert wb._external_links == []
            assert "COUNTIF" in str(wb["CLO1"]["E49"].value)
        elif kind == "tinh_clo":
            wb = openpyxl.load_workbook(io.BytesIO(rx.content), data_only=False)
            assert "TongHop_CLO" in wb.sheetnames
            assert "MROUND" in str(wb["Bang1_QT"]["L5"].value)
            assert "COUNTIF" in str(wb["TongHop_CLO"]["E33"].value)
        elif kind == "rubric_pdf":
            pdoc = pymupdf.open(stream=rx.content, filetype="pdf")
            assert pdoc.page_count >= 1
        elif kind == "so_theo_doi_docx":
            d = docx.Document(io.BytesIO(rx.content))
            assert len(d.tables) >= 4
            assert len(d.inline_shapes) >= 1
        elif kind == "zip":
            with zipfile.ZipFile(io.BytesIO(rx.content)) as zf:
                assert len(zf.namelist()) == 8
    _assert_clean_bm04_and_bm05(client, bid, headers, n=25, expected_t2_sum="=SUM(D32:D38)")


def test_cmp1048_29_students_and_exports(client: TestClient):
    token = _login(client, "gv_cmp1048", "demo1234")
    headers = {"Authorization": f"Bearer {token}"}

    r = client.post("/api/v1/batches/demo/CMP1048", headers=headers)
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["student_count"] == 29
    assert b["discrepancy_count"] == 0

    # Verify BM06 has 4 CLOs for CMP1048
    rx = client.get(f"/api/v1/batches/{b['id']}/export/bm06", headers=headers)
    assert rx.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(rx.content), data_only=False)
    assert wb.sheetnames == ["CLO1", "CLO2", "CLO3", "CLO4"]


def test_rbac_etag_mobile_dto_and_agent_tools(client: TestClient):
    t_cmp = _login(client, "gv_cmp6086", "demo1234")
    t_cos = _login(client, "gv_cos120", "demo1234")
    t_adm = _login(client, "admin", "admin1234")

    # Lecturer RBAC enforcement (NFR01)
    assert client.post("/api/v1/batches/demo/COS120", headers={"Authorization": f"Bearer {t_cmp}"}).status_code == 403
    assert client.post("/api/v1/batches/demo/CMP6086", headers={"Authorization": f"Bearer {t_cos}"}).status_code == 403

    r_cos = client.post("/api/v1/batches/demo/COS321", headers={"Authorization": f"Bearer {t_cos}"})
    assert r_cos.status_code == 200
    bid = r_cos.json()["id"]

    # gv_cmp6086 cannot read COS321 batch
    assert client.get(f"/api/v1/batches/{bid}", headers={"Authorization": f"Bearer {t_cmp}"}).status_code == 403
    # admin can read COS321 batch
    assert client.get(f"/api/v1/batches/{bid}", headers={"Authorization": f"Bearer {t_adm}"}).status_code == 200

    # ETag + 304 Not Modified
    r_full = client.get(f"/api/v1/batches/{bid}?view=full", headers={"Authorization": f"Bearer {t_cos}"})
    assert r_full.status_code == 200
    etag = r_full.headers["ETag"]
    r_304 = client.get(
        f"/api/v1/batches/{bid}?view=full",
        headers={"Authorization": f"Bearer {t_cos}", "If-None-Match": etag},
    )
    assert r_304.status_code == 304

    # Compact Mobile DTO smaller than Full DTO
    r_mob = client.get(f"/api/v1/batches/{bid}?view=mobile", headers={"Authorization": f"Bearer {t_cos}"})
    assert r_mob.status_code == 200
    assert len(r_mob.content) < len(r_full.content)

    # Filter discrepancy only
    r_disc = client.get(f"/api/v1/batches/{bid}?filter=discrepancy", headers={"Authorization": f"Bearer {t_cos}"})
    assert r_disc.status_code == 200
    assert len(r_disc.json()["students"]) == 2

    # Agent 5 typed tools via /api/v1/agent/ask
    for question, expected_tool in [
        ("Kiểm tra lỗi công thức anomaly trong batch này", "audit_formula_anomalies"),
        ("Truy vết điểm CLO sinh viên 2380602307", "trace_student_clo"),
        ("Giải thích chênh lệch điểm sinh viên 2380602307", "explain_discrepancy"),
        ("Kiểm tra sẵn sàng chốt sổ và xuất QT06", "verify_qt06_readiness"),
        ("Quy tắc trọng số môn COS321", "inspect_course_rules"),
    ]:
        ra = client.post(
            "/api/v1/agent/ask",
            headers={"Authorization": f"Bearer {t_cos}"},
            json={"batch_id": bid, "question": question},
        )
        assert ra.status_code == 200, ra.text
        body = ra.json()
        tools_used = [t["tool"] for t in body["tool_traces"]]
        assert expected_tool in tools_used, f"Expected {expected_tool}, got {tools_used}"


def test_100_student_clo_engine_performance():
    from services.shared.schemas import ParsedStudentRecord
    from services.shared.service_loader import load_service_module

    eng = load_service_module("clo-engine-service", "engine")
    records = [
        ParsedStudentRecord(
            row_no=i + 1,
            student_id=f"268064{i:05d}",
            last_name="Nguyễn Văn",
            first_name=f"SV{i}",
            raw_scores={
                "AT": 9.0,
                "CW1": 8.0,
                "CW2": 8.5,
                "EXAM": 9.0,
                "PRE_TC1": 8.5,
                "PRE_TC2": 9.0,
                "PRE_TC3": 8.0,
                "PRE_TC4": 8.5,
            },
        )
        for i in range(100)
    ]
    t0 = time.perf_counter()
    students, summary = eng.calculate_batch("CMP6086", records)
    elapsed_ms = (time.perf_counter() - t0) * 1000
    assert len(students) == 100
    assert summary.total_students == 100
    assert elapsed_ms < 100.0, f"100-student calculation took {elapsed_ms:.2f}ms (expected <100ms)"
