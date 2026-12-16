"""Tests for AI/ML Risk + Outlier + Pearson Analytics and Real Tool-Calling LLM Engine."""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
GW_DIR = ROOT_DIR / "services" / "api-gateway"
if str(GW_DIR) not in sys.path:
    sys.path.insert(0, str(GW_DIR))


@pytest.fixture(scope="module")
def gw_client(tmp_path_factory):
    db_file = tmp_path_factory.mktemp("ai_test") / "qt06_ai_test.db"
    os.environ["QT06_DB_PATH"] = str(db_file)
    os.environ["SERVICE_MODE"] = "embedded"
    os.environ.setdefault("DATA_GV_DIR", str(ROOT_DIR.parent / "data_GV"))

    spec = importlib.util.spec_from_file_location("gw_ai_test", str(GW_DIR / "main.py"))
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return TestClient(mod.app)


def _login(client: TestClient, username: str, password: str) -> dict[str, str]:
    r = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_ai_insights_risk_outliers_and_pearson_cos120(gw_client: TestClient):
    hdr = _login(gw_client, "admin", os.environ.get("QT06_ADMIN_PASS", "admin1234"))
    r = gw_client.post("/api/v1/batches/demo/COS120", headers=hdr)
    assert r.status_code == 200, r.text
    bid = r.json()["id"]

    ins_resp = gw_client.get(f"/api/v1/batches/{bid}/ai-insights", headers=hdr)
    assert ins_resp.status_code == 200, ins_resp.text
    ins = ins_resp.json()
    assert ins["course_code"] == "COS120"
    assert ins["total_students"] == 51
    assert ins["high_risk_count"] + ins["medium_risk_count"] + ins["safe_count"] == 51
    assert ins["high_risk_count"] > 0
    assert len(ins["at_risk_students"]) > 0
    assert len(ins["criterion_impacts"]) > 0
    assert len(ins["recommendations"]) > 0

    # Agent query for risk & outliers uses analyze_class_ai_insights tool
    ask = gw_client.post(
        "/api/v1/agent/ask",
        headers=hdr,
        json={
            "batch_id": bid,
            "question": "Phân tích rủi ro sinh viên yếu và điểm bất thường Z-score",
            "history": [{"role": "user", "content": "Chào trợ lý"}],
        },
    )
    assert ask.status_code == 200, ask.text
    body = ask.json()
    assert any(t["tool"] == "analyze_class_ai_insights" for t in body["tool_traces"])
    assert "COS120" in body["answer"]

    # Exported Word So theo doi automatically embeds quantitative AI diagnosis
    import io
    import docx as _docx

    doc_resp = gw_client.get(f"/api/v1/batches/{bid}/export/so_theo_doi_docx", headers=hdr)
    assert doc_resp.status_code == 200, doc_resp.text
    doc_obj = _docx.Document(io.BytesIO(doc_resp.content))
    full_text = "\n".join(p.text for p in doc_obj.paragraphs)
    assert "Chẩn đoán AI định lượng" in full_text
    assert "Nguy cơ cao:" in full_text
    assert "Pearson r" in full_text


def test_gemini_tool_calling_loop_mocked(gw_client: TestClient):
    hdr = _login(gw_client, "admin", os.environ.get("QT06_ADMIN_PASS", "admin1234"))
    bid = gw_client.post("/api/v1/batches/demo/CMP6086", headers=hdr).json()["id"]

    class _FakeResp:
        def __init__(self, payload):
            self.status_code = 200
            self._payload = payload

        def json(self):
            return self._payload

    calls = [
        _FakeResp(
            {
                "candidates": [
                    {
                        "content": {
                            "role": "model",
                            "parts": [
                                {
                                    "functionCall": {
                                        "name": "analyze_class_ai_insights",
                                        "args": {"batch_id": bid},
                                    }
                                }
                            ],
                        }
                    }
                ]
            }
        ),
        _FakeResp(
            {
                "candidates": [
                    {
                        "content": {
                            "role": "model",
                            "parts": [
                                {
                                    "text": "Lớp CMP6086 đạt 4/4 CLO với 10 sinh viên ở mức rất tốt."
                                }
                            ],
                        }
                    }
                ]
            }
        ),
    ]

    import httpx as _httpx

    orig_post = _httpx.Client.post
    call_iter = iter(calls)

    def _selective_post(self, url, *args, **kwargs):
        if "generativelanguage.googleapis.com" in str(url):
            return next(call_iter)
        return orig_post(self, url, *args, **kwargs)

    with patch.dict(os.environ, {"GEMINI_API_KEY": "fake-test-key", "QT06_LLM_MODEL": "gemini-2.5-flash"}):
        with patch.object(_httpx.Client, "post", _selective_post):
            ask = gw_client.post(
                "/api/v1/agent/ask",
                headers=hdr,
                json={"batch_id": bid, "question": "Đánh giá tổng quan lớp này giúp tôi"},
            )
    assert ask.status_code == 200, ask.text
    body = ask.json()
    assert body["engine_mode"] == "llm:gemini"
    assert body["model_name"] == "gemini-2.5-flash"
    assert any(t["tool"] == "analyze_class_ai_insights" for t in body["tool_traces"])
    assert "CMP6086" in body["answer"]
