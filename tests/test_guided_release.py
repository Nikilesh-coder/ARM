"""Offline release tests for authenticated drafting and exact document contents."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import hashlib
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
    assert download.headers["x-report-sha256"] == hashlib.sha256(download.content).hexdigest()
    assert "no-store" in download.headers["cache-control"]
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


def test_direct_attachment_is_owner_only_and_short_lived(production, monkeypatch):
    from apps.api.core.report_access import new_report_id
    from apps.api.services import storage as providers
    from unittest.mock import Mock
    provider = providers.SupabaseStorageProvider()
    monkeypatch.setattr(providers, "get_storage_provider", lambda: provider)
    sign = Mock(return_value="https://storage.example.invalid/report.docx")
    monkeypatch.setattr(provider, "get_signed_url", sign)
    report = new_report_id({"id": "alice"})
    path = f"/api/v1/reports/{report}/direct-download"
    assert client.post(path).status_code == 401
    sign_in("bob")
    assert client.post(path).status_code == 403
    sign_in("alice")
    assert client.post("/api/v1/reports/alias/direct-download").status_code == 404
    sign.assert_not_called()
    response = client.post(path)
    assert response.status_code == 200
    assert "no-store" in response.headers["cache-control"]
    sign.assert_called_once_with(settings.storage.bucket_reports, report + ".docx", 120)
    sign.side_effect = RuntimeError("temporary outage")
    assert client.post(path).status_code == 503


def test_signed_attachment_is_scoped_to_configured_storage(production, monkeypatch):
    from apps.api.services.storage import SupabaseStorageProvider
    from unittest.mock import Mock
    provider = SupabaseStorageProvider()
    provider.url = "https://test-storage.example"
    cloud = Mock()
    monkeypatch.setattr(db_manager, "_supabase_client", cloud)
    sign = cloud.storage.from_.return_value.create_signed_url
    sign.return_value = {"signedURL": "https://test-storage.example/storage/v1/object/sign/reports/file.docx"}
    assert provider.get_signed_url("reports", "file.docx", 120) == sign.return_value["signedURL"]
    sign.assert_called_once_with("file.docx", 120, {"download": "Project-draft.docx"})
    sign.return_value = {"signedURL": "https://other.example/file"}
    with pytest.raises(RuntimeError):
        provider.get_signed_url("reports", "file.docx", 120)


def test_gemini_answer_requires_complete_visible_parts():
    from apps.api.services.ai.gemini import _answer
    candidate = {"content": {"parts": [{"thought": True, "text": "omit"}, {"text": "first"}, {"text": " second"}]}}
    assert _answer({"candidates": [candidate]}) == "first second"
    with pytest.raises(ValueError):
        _answer({"candidates": [{**candidate, "finishReason": "MAX_TOKENS"}]})
    with pytest.raises(ValueError):
        _answer({"candidates": [{"content": {"parts": [{"thought": True, "text": "omit"}]}}]})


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
        generated.update(results="Fabricated result", references=["Made up citation"],
                         conclusion="The project successfully demonstrated accuracy. Repeat the trial outdoors.")
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [
            {"thought": True, "text": "ignore"}, {"text": json.dumps(generated)}]}}]})

    monkeypatch.setattr(httpx.Client, "post", respond)
    result = client.post("/api/v1/reports/guided", json={**brief, "student_name": "Private Student"}).json()
    assert result["model_used"] == agent.default_model
    assert "Proposed gauge." in str(result)
    assert "Fabricated" not in str(result) and "Made up" not in str(result)
    assert "successfully demonstrated" not in str(result)
    assert "Repeat the trial outdoors." in str(result)
    assert "Add your own results" in str(result)
    assert client.post("/api/v1/reports/guided", json={**brief, "title": "  "}).status_code == 422


@pytest.mark.parametrize("domain", ["irrigation", "attendance", "general"])
def test_unmapped_slides_never_invent_sources_or_measurements(domain):
    from apps.api.services.semantic_slide_mapper import semantic_slide_mapper
    for heading in ["REFERENCES", "ABSTRACT", "RESULTS"]:
        cue = semantic_slide_mapper.get_matter_replacement("Sample", heading, "Campus study", domain)
        assert cue.startswith("[") and cue.endswith("]")
        assert "%" not in cue


def test_offline_local_model_never_sends_cloud_requests(production, monkeypatch):
    sign_in("student")
    monkeypatch.setattr(agent, "provider", "ollama")
    calls = []

    def unavailable(self, url, **kwargs):
        calls.append(url)
        raise httpx.ConnectError("unavailable")

    monkeypatch.setattr(httpx.Client, "post", unavailable)
    response = client.request("POST", "/api/v1/reports/guided", json=brief)
    assert response.status_code == 200
    assert calls == ["http://127.0.0.1:11434/api/chat"]
    assert response.json()["model_used"] == "arm_deterministic_synthesizer"
    assert "starter outline" in response.json()["warnings"][0]


def test_missing_template_is_a_client_error():
    response = client.post("/api/v1/replacement/execute", json={"project_data": {"title": "A project"}})
    assert response.status_code == 400
    assert "template" in response.json()["detail"].lower()


def test_template_list_and_details_respect_cached_ownership(production, monkeypatch):
    from apps.api.routers.templates import _TEMPLATES_DB
    from apps.api.services.custom_template_service import _CUSTOM_TEMPLATES_STORE

    sign_in("student-a")
    for store, key in [(_TEMPLATES_DB, "memory-only"), (_CUSTOM_TEMPLATES_STORE, "cached-user")]:
        monkeypatch.setitem(store, key, {"id": key, "owner_id": "student-b", "name": "Private template"})
        response = client.get(f"/api/v1/templates/{key}/details")
        assert response.status_code == 403
    response = client.get("/api/v1/templates")
    assert response.status_code == 200
    ids = {row["id"] for row in response.json()}
    assert "00000000-0000-0000-0000-000000000001" in ids
    assert not ids.intersection({"memory-only", "cached-user", "tpl_preset_ieee_seminar"})
