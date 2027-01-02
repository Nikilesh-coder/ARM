"""Render a portable before/after comparison, including an actual title change."""
import os
import docx
from apps.api.services.pdf_visual_comparison_service import pdf_visual_comparison_service
from apps.api.services.visual_report_validator import VisualReportValidator
from packages.document_engine.converter import pdf_converter_service


def test_pdf_visual_and_structural_fidelity_comparison(tmp_path, monkeypatch):
    # Use a small sample for high-resolution contact sheets on memory-limited runners.
    original = docx.Document()
    original.add_heading("Campus experiment", 0)
    original.add_paragraph("A monitoring report for the department.")
    conv_docx = str(tmp_path / "initial.docx")
    original.save(conv_docx)
    orig_pdf = str(tmp_path / "reference.pdf")
    pdf_converter_service.convert(conv_docx, orig_pdf)
    original.paragraphs[0].text = "Revised experiment"
    final_report = str(tmp_path / "final.docx")
    original.save(final_report)

    def render(path, dest):
        pdf_converter_service.convert(path, dest)
        return os.path.isfile(dest)

    monkeypatch.setattr(VisualReportValidator, "_convert_docx_to_pdf_word", staticmethod(render))
    monkeypatch.setattr(pdf_visual_comparison_service, "base_output_dir", str(tmp_path))
    template_id = "campus"
    result = pdf_visual_comparison_service.run_full_comparison(
        orig_pdf_path=orig_pdf,
        conv_docx_path=conv_docx,
        final_docx_path=final_report,
        template_id=template_id,
        run_id="audit",
    )

    # Assertions
    assert "overall_result" in result
    assert "first_failure_stage" in result
    assert os.path.exists(result["json_report_path"])
    assert os.path.exists(result["markdown_report_path"])

    pc = result["page_count"]
    print(f"\nPage Counts: Original PDF={pc['original_pdf']} | Converted DOCX={pc['converted_docx']} | Final ARM={pc['final_arm']}")
    print(f"Overall Result:      {result['overall_result']}")
    print(f"FIRST FAILURE STAGE: {result['first_failure_stage']}")
    print(f"JSON Report:         {result['json_report_path']}")
    print(f"Markdown Report:     {result['markdown_report_path']}")
    print(f"Contact Sheets:      {list(result['contact_sheets'].values())}")
    print("=" * 80)

    # Visual contact sheets check
    for sheet_name, sheet_path in result["contact_sheets"].items():
        assert os.path.exists(sheet_path), f"Contact sheet '{sheet_name}' was not generated"

    assert len(result["pages_ab_diffs"]) > 0
    assert len(result["pages_bc_diffs"]) > 0
