"""Cross-engine parity & 1,000-student benchmark: Python Decimal engine vs C# 13 / .NET 9 CLO Engine."""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import httpx
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

DATA_GV = Path(os.environ.get("DATA_GV_DIR") or str(REPO_ROOT.parent / "data_GV"))
DOTNET_PROJ_DIR = REPO_ROOT / "services" / "clo-engine-service-dotnet"
DOTNET_DLL = DOTNET_PROJ_DIR / "bin" / "Release" / "net9.0" / "Qt06CloEngine.dll"
PRESETS_JSON = REPO_ROOT / "services" / "shared" / "builtin_course_presets.json"


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture(scope="module")
def dotnet_engine_url():
    assert DOTNET_DLL.exists(), f"Missing Release build at {DOTNET_DLL}. Run dotnet build -c Release first."
    port = _find_free_port()
    base_url = f"http://127.0.0.1:{port}"
    env = os.environ.copy()
    env["ASPNETCORE_URLS"] = base_url
    env["QT06_PRESETS_PATH"] = str(PRESETS_JSON)
    env["DOTNET_CLI_HOME"] = r"D:\antigravity\.local\dotnet"

    proc = subprocess.Popen(
        ["dotnet", str(DOTNET_DLL)],
        cwd=str(DOTNET_PROJ_DIR),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        deadline = time.time() + 15.0
        healthy = False
        with httpx.Client(trust_env=False, timeout=2.0) as probe:
            while time.time() < deadline:
                try:
                    r = probe.get(f"{base_url}/health")
                    if r.status_code == 200:
                        healthy = True
                        break
                except Exception:
                    time.sleep(0.15)
        assert healthy, f".NET 9 engine failed to start on {base_url}"
        yield base_url
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def _assert_parity(py_students: list[dict[str, Any]], py_summary: dict[str, Any], dn_body: dict[str, Any], label: str):
    dn_students = dn_body["students"]
    dn_summary = dn_body["summary"]

    assert len(dn_students) == len(py_students), f"{label}: student count mismatch"
    for ps, ds in zip(py_students, dn_students):
        assert ds["student_id"] == ps["student_id"], f"{label}: sid mismatch"
        assert ds["letter_grade"] == ps["letter_grade"], f"{label} {ps['student_id']}: letter_grade {ds['letter_grade']} != {ps['letter_grade']}"
        assert ds["has_discrepancy"] == ps["has_discrepancy"], f"{label} {ps['student_id']}: has_discrepancy"
        assert ds["discrepancy_fields"] == ps["discrepancy_fields"], f"{label} {ps['student_id']}: discrepancy_fields"
        assert ds["clo_passed"] == ps["clo_passed"], f"{label} {ps['student_id']}: clo_passed"
        for field in ("calc_qt_raw", "calc_qt", "calc_ck_raw", "calc_ck", "calc_total", "calc_total_mround"):
            pv, dv = ps.get(field), ds.get(field)
            if pv is None or dv is None:
                assert pv is dv, f"{label} {ps['student_id']} {field}: {dv} != {pv}"
            else:
                assert abs(dv - pv) < 1e-9, f"{label} {ps['student_id']} {field}: {dv} != {pv}"
        assert set(ds["clo_scores"].keys()) == set(ps["clo_scores"].keys()), f"{label} {ps['student_id']}: clo_scores keys"
        for ck, pv in ps["clo_scores"].items():
            assert abs(ds["clo_scores"][ck] - pv) < 1e-9, f"{label} {ps['student_id']} clo[{ck}]: {ds['clo_scores'][ck]} != {pv}"

    assert dn_summary["total_students"] == py_summary["total_students"]
    assert dn_summary["absent_count"] == py_summary["absent_count"]
    assert dn_summary["discrepancy_count"] == py_summary["discrepancy_count"]
    assert dn_summary["grade_distribution"] == py_summary["grade_distribution"]
    assert abs(dn_summary["average_score"] - py_summary["average_score"]) < 1e-9
    for clo_k, p_item in py_summary["clos"].items():
        d_item = dn_summary["clos"][clo_k]
        assert d_item["passed"] == p_item["passed"]
        assert d_item["conclusion"] == p_item["conclusion"]
        assert abs(d_item["rate"] - p_item["rate"]) < 1e-9
        assert abs(d_item["rate_pct"] - p_item["rate_pct"]) < 1e-9
        assert abs(d_item["threshold_point"] - p_item["threshold_point"]) < 1e-9


def test_dotnet_health_courses_and_404(dotnet_engine_url: str):
    with httpx.Client(base_url=dotnet_engine_url, trust_env=False, timeout=5.0) as client:
        r_h = client.get("/health")
        assert r_h.status_code == 200
        assert r_h.headers.get("X-Engine-Runtime") == "dotnet-9"
        assert "X-Process-Time-Ms" in r_h.headers
        body = r_h.json()
        assert body["runtime"] == "dotnet-9"
        assert {"CMP6086", "CMP1048", "COS120", "COS120_CHECKLIST", "COS321"}.issubset(set(body["courses"]))

        r_all = client.get("/courses")
        assert r_all.status_code == 200
        assert len(r_all.json()) >= 5

        r_one = client.get("/courses/CMP6086")
        assert r_one.status_code == 200
        assert r_one.json()["code"] == "CMP6086"

        r_404 = client.get("/courses/DOES_NOT_EXIST")
        assert r_404.status_code == 404
        assert "detail" in r_404.json()

        r_calc_404 = client.post(
            "/calculate",
            json={"course_code": "DOES_NOT_EXIST", "students": []},
        )
        assert r_calc_404.status_code == 404


def test_polyglot_parity_across_all_4_real_datasets_and_se2026(dotnet_engine_url: str, monkeypatch):
    monkeypatch.setenv("DATA_GV_DIR", str(DATA_GV))
    from services.shared.schemas import AssessmentCriterion, CloDefinition, CoursePreset, ParsedStudentRecord
    from services.shared.service_loader import load_service_module

    ing = load_service_module("ingestion-service", "main")
    eng = load_service_module("clo-engine-service", "engine")

    with httpx.Client(base_url=dotnet_engine_url, trust_env=False, timeout=10.0) as client:
        for code in ("CMP6086", "CMP1048", "COS120", "COS321"):
            res = ing.ingest_demo_dataset(code)
            py_stus, py_summ = eng.calculate_batch(code, res.students)
            resp = client.post(
                "/calculate",
                json={"course_code": code, "students": [s.model_dump() for s in res.students]},
            )
            assert resp.status_code == 200, resp.text
            assert resp.headers.get("X-Engine-Runtime") == "dotnet-9"
            _assert_parity(
                [s.model_dump() for s in py_stus],
                py_summ.model_dump(),
                resp.json(),
                code,
            )

        # 5-CLO unseen SE2026 inline course_preset override
        se_preset = CoursePreset(
            code="SE2026",
            name="Software Engineering Capstone",
            qt_weight=0.4,
            ck_weight=0.6,
            has_ck=True,
            criteria=[
                AssessmentCriterion(key="LAB1", label="Lab 1", component="QT", weight_hp=0.15, weight_in_component=0.375, clo_splits={"CLO1": 0.15}),
                AssessmentCriterion(key="SPRINT", label="Midterm Sprint", component="QT", weight_hp=0.25, weight_in_component=0.625, clo_splits={"CLO2": 0.125, "CLO3": 0.125}),
                AssessmentCriterion(key="ARCH", label="Architecture", component="CK", weight_hp=0.30, weight_in_component=0.50, clo_splits={"CLO4": 0.30}),
                AssessmentCriterion(key="DEFENSE", label="Defense", component="CK", weight_hp=0.30, weight_in_component=0.50, clo_splits={"CLO5": 0.30}),
            ],
            clos=[
                CloDefinition(code="CLO1", weight=0.15, max_point=1.5, description="CLO1"),
                CloDefinition(code="CLO2", weight=0.125, max_point=1.25, description="CLO2"),
                CloDefinition(code="CLO3", weight=0.125, max_point=1.25, description="CLO3"),
                CloDefinition(code="CLO4", weight=0.30, max_point=3.0, description="CLO4"),
                CloDefinition(code="CLO5", weight=0.30, max_point=3.0, description="CLO5"),
            ],
        )
        se_records = [
            ParsedStudentRecord(row_no=1, student_id="24801001", last_name="Nguyễn Minh", first_name="Anh", raw_scores={"LAB1": 8.0, "SPRINT": 9.0, "ARCH": 9.0, "DEFENSE": 8.0}),
            ParsedStudentRecord(row_no=2, student_id="24801002", last_name="Trần Quốc", first_name="Bảo", raw_scores={"LAB1": 7.0, "SPRINT": 8.0, "ARCH": 7.5, "DEFENSE": 8.5}),
            ParsedStudentRecord(row_no=3, student_id="24801003", last_name="Lê Thảo", first_name="Chi", raw_scores={"LAB1": 5.0, "SPRINT": 6.0, "ARCH": 6.0, "DEFENSE": 5.0}),
        ]
        py_se_stus, py_se_summ = eng.calculate_batch("SE2026", se_records, preset=se_preset)
        r_se = client.post(
            "/calculate",
            json={
                "course_code": "SE2026",
                "course_preset": se_preset.model_dump(),
                "students": [s.model_dump() for s in se_records],
            },
        )
        assert r_se.status_code == 200, r_se.text
        _assert_parity([s.model_dump() for s in py_se_stus], py_se_summ.model_dump(), r_se.json(), "SE2026")


def test_1000_student_polyglot_benchmark(dotnet_engine_url: str):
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
                "AT": float((i % 5) + 6),
                "CW1": float((i % 4) + 7),
                "CW2": 8.5,
                "EXAM": 9.0,
                "PRE_TC1": 8.5,
                "PRE_TC2": 9.0,
                "PRE_TC3": 8.0,
                "PRE_TC4": 8.5,
            },
        )
        for i in range(1000)
    ]

    t0 = time.perf_counter()
    py_stus, py_summ = eng.calculate_batch("CMP6086", records)
    py_ms = (time.perf_counter() - t0) * 1000.0

    payload = {"course_code": "CMP6086", "students": [r.model_dump() for r in records]}
    with httpx.Client(base_url=dotnet_engine_url, trust_env=False, timeout=15.0) as client:
        # Warm up JIT once
        warm = client.post("/calculate", json=payload)
        assert warm.status_code == 200

        t1 = time.perf_counter()
        r_dn = client.post("/calculate", json=payload)
        dn_rtt_ms = (time.perf_counter() - t1) * 1000.0
        assert r_dn.status_code == 200
        dn_server_ms = float(r_dn.headers.get("X-Process-Time-Ms", "0"))

    _assert_parity([s.model_dump() for s in py_stus], py_summ.model_dump(), r_dn.json(), "BENCH_1000")
    print(f"\n[BENCHMARK 1,000 SV CMP6086] Python={py_ms:.2f}ms | .NET9 server={dn_server_ms:.2f}ms | .NET9 HTTP RTT={dn_rtt_ms:.2f}ms")
    assert py_ms < 1000.0
    assert dn_server_ms < 500.0
