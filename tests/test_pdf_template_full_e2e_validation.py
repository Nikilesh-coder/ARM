"""Verify all pages and layout survive PDF conversion and package replacement."""
import docx
import pymupdf

from packages.replacement_engine.package_engine import PackageLevelDocxEngine
from apps.api.services.pdf_visual_comparison_service import pdf_visual_comparison_service


def test_full_e2e_pdf_template_report_validation(pdf_document, tmp_path):
    original, working = pdf_document
    source = working.read_bytes()
    with pymupdf.open(original) as pdf:
        assert len(pdf) == 13
        assert all(page.rect.width > page.rect.height for page in pdf)
    before = pdf_visual_comparison_service.analyze_docx_structure(str(working))
    assert before["sections_count"] == 13
    target = tmp_path / "completed.docx"
    report = PackageLevelDocxEngine.replace(
        template_path=str(working), output_path=str(target),
        field_values={"project_title": "Campus Rainfall Monitoring"}, image_assets={})
    assert report.success and report.fields_replaced >= 1
    after = pdf_visual_comparison_service.analyze_docx_structure(str(target))
    assert before["sections"] == after["sections"]
    assert before["media_files"] == after["media_files"]
    text = " ".join(p.text for p in docx.Document(target).paragraphs)
    assert "Campus Rainfall Monitoring" in text and "{{PROJECT_TITLE}}" not in text
    for page in range(1, 14):
        assert f"station {page} on" in text
    assert working.read_bytes() == source
