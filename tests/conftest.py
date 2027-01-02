"""
Pytest configuration for ReportForge AI.
Ensures workspace root is in sys.path for test discovery.
"""

import sys
from pathlib import Path

WORKSPACE_ROOT = str(Path(__file__).resolve().parent.parent)
if WORKSPACE_ROOT not in sys.path:
    sys.path.insert(0, WORKSPACE_ROOT)

import os
import pytest
from isolated_postgres import migrated_database

# Never load a developer's credentials or send tests to a configured production service.
os.environ.pop("ARM_DRAFT_PROVIDER", None)
os.environ.pop("ARM_RENDER_VISUAL_PDF", None)
os.environ.update(ENVIRONMENT="test", DEFAULT_AI_PROVIDER="mock", STORAGE_PROVIDER="local",
                  PYTHON_DOTENV_DISABLED="1")
for key in list(os.environ):
    if key == "ARM_TEST_GEMINI_API_KEY":
        continue
    if key.startswith(("SUPABASE_", "CLOUDFLARE_", "CANVA_")) or key.endswith("_API_KEY") or key in {"HF_TOKEN", "DATABASE_URL"}:
        os.environ.pop(key)

import tempfile

# Some legacy services resolve .storage during import. Isolate those too.
_test_workspace = tempfile.TemporaryDirectory(prefix=".arm-suite-", dir=WORKSPACE_ROOT)
_original_dir = os.getcwd()
os.chdir(_test_workspace.name)
os.environ["ARM_STORAGE_DIR"] = str(Path.cwd() / ".storage")


def pytest_unconfigure(config):
    os.chdir(_original_dir)
    _test_workspace.cleanup()


@pytest.fixture(scope="session", autouse=True)
def college_documents():
    from college_documents import prepare_templates
    prepare_templates(Path(".storage/templates"))


@pytest.fixture(autouse=True)
def reset_image_health():
    from apps.api.services.image_provider_cooldown import image_provider_health_manager
    image_provider_health_manager.reset_cooldown()


@pytest.fixture
def image_server(monkeypatch):
    """Emulate just the remote image provider. Exercise real cache, crop and DOCX paths."""
    import io
    import hashlib
    import random
    from PIL import Image
    from apps.api.services.xkiro_image_provider import XKiroImageProvider, XKiroImageGenerationResult

    def render(prompt, **kwargs):
        rng = random.Random(prompt)
        small = Image.frombytes("RGB", (64, 36), rng.randbytes(64 * 36 * 3))
        image = small.resize((1600, 900), resample=Image.Resampling.BICUBIC)
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG")
        data = buffer.getvalue()
        return XKiroImageGenerationResult("fixture", "offline", "200 OK", "image/jpeg",
                                         data, image.size, hashlib.sha256(data).hexdigest())

    monkeypatch.setattr(XKiroImageProvider, "is_configured", lambda: True)
    monkeypatch.setattr(XKiroImageProvider, "generate_image", render)


@pytest.fixture(scope="session")
def pdf_document(tmp_path_factory):
    """Convert a generated 13-page academic PDF using the real internal converter."""
    from reportlab.pdfgen.canvas import Canvas
    from apps.api.services.pdf_converter.internal_provider import InternalPdfConverterProvider
    from apps.api.services.pdf_to_docx_service import PdfToDocxService
    dest = tmp_path_factory.mktemp("pdf")
    original, working = dest / "sample.pdf", dest / "converted.docx"
    canvas = Canvas(str(original), pagesize=(720, 540))
    for page in range(1, 14):
        canvas.setFont("Helvetica-Bold", 22)
        canvas.drawString(40, 440, "{{PROJECT_TITLE}}" if page == 1 else f"Experiment {page}")
        canvas.setFont("Helvetica", 14)
        canvas.drawString(40, 360, f"Observations from station {page} on the campus monitoring network.")
        canvas.drawString(40, 320, "Compare the recorded interval with the proposed sampling period.")
        canvas.showPage()
    canvas.save()
    result = InternalPdfConverterProvider().convert(str(original), str(working))
    assert result.success, result.error
    assert PdfToDocxService.validate_converted_docx(str(working))["total_chars"] > 500
    return original, working
