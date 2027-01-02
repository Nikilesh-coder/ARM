"""Create an editable, template-free draft with a preview of the same paragraphs."""
import re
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
    prompts = {
        "introduction": "Explain the problem and its consequences using the supplied context.",
        "objectives": "List specific intended outcomes, each beginning with an action verb.",
        "methodology": "Propose a test protocol. Use future tense. Include edge cases and how to assess them.",
        "implementation": "Describe proposed steps using future tense. Avoid claims of completed work.",
        "limitations": "List potential constraints and identify what evidence is still needed.",
        "conclusion": "Explain what remains unknown and what should be tested next. Never claim success.",
    }
    fields = []
    for field in CANONICAL_FIELDS:
        key = field["field_name"]
        if key in prompts:
            limits = ({"min_items": 2, "max_items": 4} if field["field_type"] == "list"
                      else {"min_words": 35, "max_words": 150})
            fields.append(TemplateFieldSpecDTO(**{**field, "page_or_section": prompts[key],
                                                 "content_limits": limits}))
    result = ai_report_agent_service.generate_report_content(AIReportAgentInputDTO(
        project_title=title, project_description="\n".join(context),
        template_fields=fields,
        user_instructions="Write a proposal. Use future or conditional tense for methods and implementation. Treat synthetic inputs as examples. Leave observations exclusively to the separate results section.",
    ))
    values = result.content.copy()
    values.update(problem_statement=brief, technologies=req.tech_stack or "[List tools and versions.]",
                  results=req.observations or "[Add measured results, test conditions and a baseline.]",
                  references=req.sources or ["[Add sources you consulted and verify each citation.]"])
    if req.proposed_solution and result.model_used == "arm_deterministic_synthesizer":
        values["implementation"] = req.proposed_solution

    warnings = list(result.validation.warnings)
    # A brief describes planned work. Keep unsupported completion claims out of the Word file.
    completion = re.compile(
        r"\b(?:successfully|achieved|demonstrated|confirmed|proved|validated|"
        r"(?:was|were|has been|have been) (?:built|developed|created|implemented|tested|deployed|recorded|designed))\b",
        re.IGNORECASE,
    )
    for key in prompts:
        value = values.get(key)
        paragraphs = value if isinstance(value, list) else [value]
        reviewed = []
        for paragraph in paragraphs:
            sentences = re.split(r"(?<=[.!?])\s+", str(paragraph or ""))
            kept = [line for line in sentences if not completion.search(line)]
            if len(kept) != len(sentences):
                warnings.append(f"Review {SECTIONS[key].lower()}. A completion claim was removed pending evidence.")
            if any(kept):
                reviewed.append(" ".join(kept))
        if value:
            values[key] = (reviewed if isinstance(value, list) else " ".join(reviewed)) or f"[{prompts[key]}]"
    warnings = list(dict.fromkeys(warnings))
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
