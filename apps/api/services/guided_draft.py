"""Create an editable, template-free draft with a preview of the same paragraphs."""
from io import BytesIO
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from apps.api.schemas.agent import AIReportAgentInputDTO, TemplateFieldSpecDTO
from apps.api.services.ai_report_agent import ai_report_agent_service
from apps.api.services.master_template_service import CANONICAL_FIELDS
from apps.api.services.report_file_storage_service import report_file_storage_service

SECTIONS = {
    "introduction": "Introduction",
    "problem_statement": "Problem statement",
    "objectives": "Objectives",
    "methodology": "Methodology",
    "technologies": "Tools and materials",
    "implementation": "Implementation",
    "results": "Results",
    "limitations": "Limitations",
    "conclusion": "Conclusion",
    "references": "References",
}


def create_guided_draft(req, report_id, user, base_url):
    title = req.title.strip()
    brief = req.problem_statement.strip()
    context = [brief]
    for label, value in (("Proposed solution", req.proposed_solution), ("Tools", req.tech_stack),
                         ("Student observations", req.observations)):
        if value:
            context.append(f"{label}: {value}")
    # Send only the narrative to the provider. Cover details and bibliography
    # are assembled locally, outside the generative step.
    fields = [TemplateFieldSpecDTO(**field) for field in CANONICAL_FIELDS
              if field["field_name"] in SECTIONS and field["field_name"] not in
              {"results", "references", "problem_statement", "technologies"}]
    result = ai_report_agent_service.generate_report_content(AIReportAgentInputDTO(
        project_title=title, project_description="\n".join(context),
        template_fields=fields,
        user_instructions="Use the brief to propose concrete steps. Mark any untested ideas as proposals.",
    ))
    values = result.content.copy()
    values.update(problem_statement=brief, technologies=req.tech_stack or "[List tools and versions.]",
                  results=req.observations or "[Add measured results, test conditions and a baseline.]",
                  references=req.sources or ["[Add sources you consulted and verify each citation.]"])
    if req.proposed_solution and result.model_used == "arm_deterministic_synthesizer":
        values["implementation"] = req.proposed_solution

    warnings = list(result.validation.warnings)
    if not req.observations:
        warnings.append("Add your own results before submission.")
    if not req.sources:
        warnings.append("Add and verify your references before submission.")
    doc = Document()
    doc.core_properties.title = title
    doc.core_properties.author = req.student_name or ""
    section = doc.sections[0]
    section.left_margin = section.right_margin = Inches(1)
    normal = doc.styles["Normal"]
    normal.font.name = "Cambria"
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 1.35
    section.header.paragraphs[0].add_run("ARM    /    PROJECT DRAFT").bold = True
    section.footer.paragraphs[0].add_run("Draft for review    •    Verify the evidence and citations.").italic = True
    doc.add_heading(title, 0)
    for line in (req.institution, req.department, req.project_type, req.student_name,
                 req.roll_no, f"Supervisor: {req.guide_name}" if req.guide_name else None):
        if line:
            doc.add_paragraph(line)
    preview = []
    for key, label in SECTIONS.items():
        heading = doc.add_heading(label, 1)
        heading.runs[0].font.color.rgb = RGBColor.from_string("183D56")
        value = values.get(key) or f"[Add {label.lower()}.]"
        items = value if isinstance(value, list) else [value]
        for item in items:
            doc.add_paragraph(str(item), style="List Bullet" if isinstance(value, list) else "Normal")
        text = "\n".join(str(item) for item in items)
        preview.append(dict(id=key, title=label, wordCount=len(text.split()), content=text))
    stream = BytesIO()
    doc.save(stream)
    data = stream.getvalue()
    Document(BytesIO(data))  # Verify the package can be reopened before publishing.
    report_file_storage_service.save_report_file_atomically(
        report_id=report_id, source_data_or_path=data, extension="docx",
        metadata={"title": title, "user_id": user["id"] if user else None,
                  "model_used": result.model_used, "preview_sections": preview, "warnings": warnings},
    )
    return dict(report_id=report_id, title=title, file_name="Project-draft.docx",
                file_size_bytes=len(data), download_url=f"{base_url}/api/v1/reports/{report_id}/download",
                preview_sections=preview, warnings=warnings, model_used=result.model_used,
                status="completed_with_warnings" if warnings else "completed")
