"""Offline release tests for authenticated drafting and exact document contents."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import docx
import httpx
import pytest
from fastapi.testclient import TestClient
from apps.api.main import app
from apps.api.core.auth import get_current_user_optional
from apps.api.core.config import settings
from apps.api.core.database import db_manager
from apps.api.services.ai_report_agent import ai_report_agent_service as agent
from apps.api.services.report_file_storage_service import ReportFileStorageService as storage

client = TestClient(app)
brief = {"title": "Campus rainwater collection", "problem_statement": "Measure daily collection volume."}


@pytest.fixture
def production(monkeypatch):
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setattr(agent, "provider", "mock")
    work = TemporaryDirectory(dir=".storage")
    tmp_path = Path(work.name).resolve()
    monkeypatch.setattr(storage, "_reports_dir", tmp_path)
    monkeypatch.setattr(storage, "_metadata_dir", tmp_path / ".metadata")
    monkeypatch.setattr(storage, "_staging_dir", tmp_path / ".staging")
    monkeypatch.setattr(storage, "_sync_to_cloud_storage", lambda *args: None)
    yield
    app.dependency_overrides.pop(get_current_user_optional, None)
    work.cleanup()


def sign_in(owner):
    app.dependency_overrides[get_current_user_optional] = lambda: {
        "id": owner, "metadata": {"role": "admin", "is_admin": True}
    }


def test_production_boundary(production, monkeypatch):
    monkeypatch.setattr(db_manager, "_supabase_client", None)
    monkeypatch.setattr(settings.database, "supabase_url", None)
    assert client.get("/health").status_code == 200
    assert client.post("/api/v1/auth/confirm-email", json={}).status_code == 404
    for token in ("", "test-student", "00000000-0000-0000-0000-000000000012"):
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        for route in ("guided", "generate", "assistant"):
            assert client.post("/api/v1/reports/" + route, json=brief, headers=headers).status_code == 401


def test_guided_docx_and_ownership(production):
    sign_in("student-a")
    facts = {"observations": "Measured 13.2 L on day 3.", "sources": ["Field log, entry 3."],
             "proposed_solution": "Fit a calibrated gauge.", "roll_no": "C-07", "student_name": "Sam"}
    res = client.post("/api/v1/reports/guided", json={**brief, **facts})
    assert res.status_code == 200, res.text
    data = res.json()
    assert "starter outline" in data["warnings"][0]
    assert len(data["preview_sections"]) == 10
    report = data["report_id"]
    url = f"/api/v1/reports/{report}/download"
    download = client.get(url)
    assert download.status_code == 200
    doc = docx.Document(BytesIO(download.content))
    text = "\n".join(p.text for p in doc.paragraphs)
    for value in ("Sam", "C-07", facts["observations"], facts["sources"][0], facts["proposed_solution"]):
        assert value in text
    for section in data["preview_sections"]:
        assert section["content"] in text
    assert "Smith, J." not in text
    # Ownership must survive loss of local metadata on an ephemeral host.
    (storage.get_metadata_dir() / (report + ".json")).unlink()
    assert client.get(url).status_code == 200
    sign_in("student-b")
    assert client.get(url).status_code == 403
    assert client.get("/api/v1/replacement/download/" + report).status_code == 403
    assert client.post(f"/api/v1/reports/{report}/edit", json={"instruction": "expand"}).status_code == 403


def test_guided_schema_and_evidence(production, monkeypatch):
    sign_in("student")
    monkeypatch.setattr(agent, "api_key", "unit-test-placeholder")
    monkeypatch.setattr(agent, "provider", "gemini")
    original = httpx.Client.post

    def respond(self, url, **kwargs):
        if self is client:
            return original(self, url, **kwargs)
        assert "key=" not in url
        payload = kwargs["json"]
        assert "Private Student" not in str(payload)
        fields = payload["generationConfig"]["responseSchema"]["properties"]
        assert fields["objectives"]["type"] == "ARRAY"
        generated = {name: ["Collect rainwater."] if spec["type"] == "ARRAY" else "Proposed gauge."
                     for name, spec in fields.items()}
        generated.update(results="Fabricated result", references=["Made up citation"])
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [
            {"thought": True, "text": "ignore"}, {"text": json.dumps(generated)}]}}]})

    monkeypatch.setattr(httpx.Client, "post", respond)
    result = client.post("/api/v1/reports/guided", json={**brief, "student_name": "Private Student"}).json()
    assert result["model_used"] == agent.default_model
    assert "Proposed gauge." in str(result)
    assert "Fabricated" not in str(result) and "Made up" not in str(result)
    assert "Add your own results" in str(result)
    assert client.post("/api/v1/reports/guided", json={**brief, "title": "  "}).status_code == 422


@pytest.mark.parametrize("domain", ["irrigation", "attendance", "general"])
def test_unmapped_slides_never_invent_sources_or_measurements(domain):
    from apps.api.services.semantic_slide_mapper import semantic_slide_mapper
    for heading in ["REFERENCES", "ABSTRACT", "RESULTS"]:
        cue = semantic_slide_mapper.get_matter_replacement("Sample", heading, "Campus study", domain)
        assert cue.startswith("[") and cue.endswith("]")
        assert "%" not in cue
