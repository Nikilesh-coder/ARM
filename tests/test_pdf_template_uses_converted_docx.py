"""The public API accepts the converted DOCX only. Keep legacy PDF resolution covered."""
from pathlib import Path

from fastapi.testclient import TestClient
from apps.api.main import app
from apps.api.services.custom_template_service import custom_template_service
from apps.api.services.template_resolver import resolve_selected_template_path, DEFAULT_MASTER_TEMPLATE_PATH

client = TestClient(app)


def test_pdf_template_uses_converted_docx(pdf_document, monkeypatch):
    original, working = pdf_document
    record = {"id": "legacy", "original_file_path": str(original), "converted_docx_path": str(working)}
    monkeypatch.setattr(custom_template_service, "get_template", lambda tid: record)
    path, tid = resolve_selected_template_path("legacy")
    assert tid == "legacy"
    assert Path(path) == working
    assert path != DEFAULT_MASTER_TEMPLATE_PATH
    assert Path(path).suffix == ".docx"


def test_e2e_real_pdf_template_report_generation(pdf_document):
    original, working = pdf_document
    fields = {"name": "Campus experiment", "institution": "Example Institute",
              "department": "Engineering", "report_type": "Seminar"}
    route = "/api/v1/templates/upload-custom"
    rejected = client.post(route, files={"file": (original.name, original.read_bytes(), "application/pdf")}, data=fields)
    assert rejected.status_code == 400
    assert "Only DOCX" in rejected.json()["detail"]
    accepted = client.post(route, files={"file": (working.name, working.read_bytes())}, data=fields)
    assert accepted.status_code == 200, accepted.text
    template = accepted.json()["template"]
    path, tid = resolve_selected_template_path(template["id"])
    assert Path(path).read_bytes() == working.read_bytes()
    assert Path(path).suffix == ".docx"
    response = client.post("/api/v1/reports/generate", json={
        "title": "Campus Rainfall Monitoring", "template_id": tid,
        "problem_statement": "Historic rainfall observations are difficult to compare.",
    })
    assert response.status_code == 200, response.text[:400]
    report = response.json()
    download = client.get(f"/api/v1/reports/{report['report_id']}/download")
    assert download.status_code == 200 and download.content.startswith(b"PK")
    assert working.read_bytes() == Path(path).read_bytes()
