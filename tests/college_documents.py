"""Portable examples with fixed artwork, topic photos, and page markers."""
import io
import shutil
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.shared import Inches, Pt
from PIL import Image, ImageDraw


def picture(index, size, fmt, frame=False):
    color = (index * 7, 55, 124)
    image = Image.new("RGBA" if frame else "RGB", size, (0, 0, 0, 0) if frame else color)
    ImageDraw.Draw(image).rectangle((1, 1, size[0]-2, size[1]-2), outline=color if frame else "white", width=2)
    data = io.BytesIO()
    image.save(data, fmt)
    data.seek(0)
    return data


def prepare_templates(root):
    from apps.api.services.template_resolver import get_master_template_path
    get_master_template_path()
    (root / "extracted_logo_fixed.png").write_bytes(picture(2, (320, 210), "PNG").read())
    base = root / "users/1b2f3346-ca7f-4b38-916e-a3cb62a6e9cd/templates"
    compact = base / "0484aecb-dbc1-4671-a388-0f820124ca0e/JAGADEESH PPT.docx"
    wide = base / "b6acbdd4-c09d-4346-9981-b9c3db1d36a1/Electrify Future Safe Electricity Schools (1).docx"
    alias = base / "tpl_cust_140ada3976a8" / compact.name
    for path in (compact, wide, alias):
        path.parent.mkdir(exist_ok=True, parents=True)
    title = "ELECTRIFY THE FUTURE - SAFE ELECTRICITY IN SCHOOLS"
    doc = Document()
    lines = {3: title, 7: "Student Alex Example", 17: "Guide Dr Example", 23: "CONTENTS",
             30: "Community Awareness", 231: "National Fire Protection Association (NFPA)",
             242: "QUERIES??", 269: "Thank You!!"}
    headings = ["ABSTRACT", "INTRODUCTION", "OBJECTIVES", "COMMUNITY AWARENESS",
                "COMMUNITYINTERACTION PHOTOS", "PROBLEMS OBSERVED", "SAFETY METHODS", "ADVANTAGES",
                "LIMITATIONS", "CONCLUSION", "REFERENCES"]
    for page, start in enumerate([22, 36, 48, 60, 91, 136, 161, 185, 205, 218, 225, 229, 241, 268], 2):
        lines[start] = f"Pg. {page}"
        if 3 <= page <= 13:
            lines[start+1] = headings[page-3]
            lines.setdefault(start+2, f"Example {page}. Inspect wiring and explain electrical hazards in school buildings before using the classroom equipment during the practical demonstration.")
    paragraphs = [doc.add_paragraph(lines.get(i, "")) for i in range(270)]
    paragraphs[3].runs[0].font.size = Pt(30)
    for i in range(1, 18):
        photo = i in (12, 14)
        frame = i in (3, 4, 7, 9, 11)
        img = picture(i, (960, 540) if photo else (115, 105), "JPEG" if photo or i == 2 else "PNG", frame)
        paragraphs[i*9].add_run().add_picture(img, width=Inches(5 if photo else 1))
    doc.save(compact)
    shutil.copyfile(compact, alias)
    doc = Document()
    section = doc.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width, section.page_height = Inches(13), Inches(8)
    doc.add_heading(title, 0)
    for i in range(1, 73):
        line = {5: "AGENDA", 19: "WHAT IS ELECTRIC SAFETY"}.get(i)
        if not line and i >= 10:
            line = f"SAFETY EXAMPLE {i}" if i % 6 == 4 else f"Inspect wiring in classroom {i} before connecting devices."
        p = doc.add_paragraph(line or "")
        if i % 2 and i <= 61:
            n = i//2 + 1
            p.add_run().add_picture(picture(n, (1920, 1080) if n == 1 else (960, 480), "JPEG"), width=Inches(6))
    doc.save(wide)
