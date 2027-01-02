"""Run one real draft, verify the downloaded DOCX, and reject outline fallback."""
from io import BytesIO
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from docx import Document
import httpx

BRIEF = {
    "title": "Campus Rainwater Monitoring",
    "problem_statement": "The campus garden team records tank levels by hand and cannot distinguish a missing record from a dry day.",
    "proposed_solution": "Build a logger that timestamps gauge readings, flags gaps, and displays daily totals. Test with a simulated data series.",
    "tech_stack": "Python, SQLite, simulated rain gauge",
    "observations": "Synthetic trial only. On day 3 the input was 13.2 L. Day 4 had a missing reading.",
    "sources": ["Synthetic gauge log, trial A, days 3 and 4."],
}


def verify(client, expected_model_prefix, output):
    response = client.post("/api/v1/reports/guided", json=BRIEF)
    response.raise_for_status()
    data = response.json()
    model = data["model_used"]
    if not model.startswith(expected_model_prefix):
        raise RuntimeError(f"Expected {expected_model_prefix}, received {model}")
    sections = data["preview_sections"]
    assert len(sections) == 10 and len({s["id"] for s in sections}) == 10
    path = f"/api/v1/reports/{data['report_id']}/download"
    download = client.get(path)
    download.raise_for_status()
    assert len(download.content) == data["file_size_bytes"]
    document = Document(BytesIO(download.content))
    text = "\n".join(p.text for p in document.paragraphs)
    assert all(s["content"] in text for s in sections)
    assert all(v in text for v in (BRIEF["title"], BRIEF["observations"], *BRIEF["sources"]))
    methodology = next(s["content"] for s in sections if s["id"] == "methodology")
    assert len(methodology.split()) >= 15 and not methodology.startswith("[")
    assert "gauge" in methodology.lower() or "reading" in methodology.lower()
    output.write_bytes(download.content)
    print(f"Verified {model}, {len(sections)} sections, {len(text.split())} words, {len(download.content)} bytes, {output}")


if __name__ == "__main__":
    output = Path("scratch_live_draft.docx").resolve()
    if os.environ.get("ARM_LIVE_TOKEN"):
        with httpx.Client(base_url="https://arm-backend-031f.onrender.com", timeout=150,
                          headers={"Authorization": "Bearer " + os.environ["ARM_LIVE_TOKEN"]}) as client:
            verify(client, "gemini-", output)
    else:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from fastapi.testclient import TestClient

        with TemporaryDirectory(dir=output.parent) as temp:
            os.environ.update(ENVIRONMENT="test", ARM_DRAFT_PROVIDER="ollama",
                              AI_TIMEOUT_SECONDS="300", STORAGE_PROVIDER="local", ARM_STORAGE_DIR=temp,
                              SUPABASE_URL="", GEMINI_API_KEY="", PYTHON_DOTENV_DISABLED="1")
            os.chdir(temp)
            try:
                from apps.api.main import app
                with TestClient(app, headers={"Authorization": "Bearer test-live-draft"}) as client:
                    verify(client, "ollama/", output)
            finally:
                os.chdir(output.parent)
