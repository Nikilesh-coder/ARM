"""
ARM Stage 17: Semantic Slide & Content Mapper
Analyzes custom DOCX/PPTX presentation templates and separates:
1. FIXED TEMPLATE ELEMENTS:
   - College/University/Department branding and names
   - Header/footer logos, emblems, decorative shapes, red frame borders
   - Slide numbering markers (e.g. 'Pg.1', 'Pg.6')
   - Academic credentials (guides, student register numbers)
   - Presentation structural anchors ('CONTENTS', 'AGENDA', 'QUERIES??', 'Thank You!!')
2. PROJECT-SPECIFIC ELEMENTS:
   - Cover slide title
   - Topic slide headings (e.g. 'COMMUNITY AWARENESS', 'COMMUNITYINTERACTION PHOTOS',
     'WHAT IS ELECTRIC SAFETY', 'WHY SAFETY MATTERS', 'IDENTIFYING AND PREVENTING HAZARDS')
   - TOC / Agenda items matching old project headings
   - Topic matter (paragraphs, bullets, problem statements, advantages, references)
   - Topic-specific diagrams and field photos

Generates authoritative, domain-accurate replacements for the student's project topic
(e.g. AI-Based Irrigation System), preserves template layout and fonts byte-for-byte,
and logs the required ARM Content Replacement Analysis diagnostic table.
"""

import os
import re
from typing import Dict, Any, List, Optional, Tuple, Set
import docx

from apps.api.core.logging import get_logger

logger = get_logger("semantic_slide_mapper")

# Structural presentation keywords that mark standalone slides and must remain fixed
FIXED_STRUCTURAL_HEADINGS = {
    "CONTENTS",
    "AGENDA",
    "QUERIES??",
    "QUERIES?",
    "QUERIES",
    "QUESTIONS??",
    "QUESTIONS?",
    "QUESTIONS",
    "THANK YOU!!",
    "THANK YOU!",
    "THANK YOU",
}

# Fixed academic and metadata labels on cover/credit slides and running headers
FIXED_METADATA_LABELS = {
    "PRESENTATION ON",
    "PRESENTED BY",
    "SUBMITTED BY",
    "UNDER THE GUIDANCE OF",
    "GUIDED BY",
    "COMMUNITY SERVICE PROJECT",
    "ACADEMIC REPORT",
    "PROJECT REPORT",
    "SEMINAR REPORT",
    "TECHNICAL REPORT",
    "A REPORT ON",
    "SEMINAR PRESENTATION",
}

# Canonical section names whose heading text is preserved as template structure,
# while their body content is replaced with new project matter.
CANONICAL_SECTION_HEADINGS = {
    "ABSTRACT",
    "ABSTRACT:-",
    "INTRODUCTION",
    "INTRODUCTION:-",
    "OBJECTIVES",
    "OBJECTIVE",
    "OBJECTIVES:-",
    "OBJECTIVE:-",
    "ADVANTAGES",
    "ADVANTAGE",
    "ADVANTAGES:-",
    "ADVANTAGES:",
    "DISADVANTAGES",
    "DISADVANTAGE",
    "DISADVANTAGES:-",
    "DISADVANTAGES:",
    "ADVANTAGES AND DISADVANTAGES",
    "ADVANTAGES & DISADVANTAGES",
    "ADVANTAGES AND DISADVANTAGES:-",
    "ADVANTAGES & DISADVANTAGES:-",
    "PROBLEMS OBSERVED",
    "PROBLEMS WE OBSERVED",
    "PROBLEMS OBSERVED:-",
    "PROBLEMS WE OBSERVED:-",
    "PROBLEM STATEMENT",
    "PROBLEMS",
    "CONCLUSION",
    "CONCLUSION:-",
    "REFERENCES",
    "REFERENCES:-",
}


class SemanticSlideMapper:
    """
    Intelligent semantic mapper that segments slides, classifies fixed vs
    project-specific elements, and synthesizes matching replacements for
    all old project titles, headings, TOC items, and body text.
    """

    @classmethod
    def is_fixed_element(cls, text: str) -> bool:
        """Determines if a paragraph text represents a fixed header, metadata, or structural anchor."""
        t_clean = text.strip()
        if not t_clean:
            return False
        t_upper = t_clean.upper()
        if any(lbl in t_upper for lbl in FIXED_METADATA_LABELS):
            return True
        if re.match(r"^(Pg\.?\s*\d+|QUERIES\??|Questions\??|Thank\s*You)", t_clean, re.IGNORECASE):
            return True
        if re.search(r"\b(academic|project|seminar|technical)\s+report\b", t_clean, re.IGNORECASE):
            return True
        if any(k in t_upper for k in ("COLLEGE OF", "DEPARTMENT OF", "UNIVERSITY", "INSTITUTE OF", "ENGINEERING COLLEGE")):
            return True
        return False

    @classmethod
    def detect_project_domain(cls, project_title: str, problem_statement: str = "") -> str:
        """Determines the core engineering domain of the student's project."""
        corpus = f"{project_title} {problem_statement}".lower()
        if any(w in corpus for w in ("irrigat", "soil", "moisture", "crop", "water", "farm", "agricult", "plant", "drip")):
            return "irrigation"
        if any(w in corpus for w in ("attend", "attand", "face", "facial", "biometric", "recognition", "roll call", "presence", "rfid", "student tracking")):
            return "attendance"
        if any(w in corpus for w in ("energy", "grid", "power", "solar", "battery")):
            return "energy"
        if any(w in corpus for w in ("health", "medical", "patient", "disease", "heart")):
            return "healthcare"
        return "general"

    @classmethod
    def get_heading_replacement(
        cls,
        old_heading: str,
        project_title: str,
        domain: str,
        is_uppercase: bool = False,
    ) -> str:
        """
        Maps an old template heading to an authoritative replacement heading
        matching the new project topic.
        """
        clean_h = old_heading.strip().rstrip(":-").strip()
        h_norm = clean_h.upper()

        if domain == "irrigation":
            # Direct mapping dictionary for known template headings
            IRRIGATION_HEADINGS = {
                "COMMUNITY AWARENESS": "SYSTEM ARCHITECTURE & TELEMETRY",
                "COMMUNITYINTERACTION PHOTOS": "SMART IRRIGATION FIELD DEPLOYMENT",
                "COMMUNITY AWARENESS PHOTOS": "FIELD DEPLOYMENT & SENSORS",
                "WHAT IS ELECTRIC SAFETY": "WHAT IS AI-BASED IRRIGATION",
                "WHY SAFETY MATTERS": "WHY WATER CONSERVATION MATTERS",
                "RISKS IN SCHOOLS": "WATER SCARCITY & AGRICULTURAL CHALLENGES",
                "IDENTIFYING AND PREVENTING HAZARDS": "SOIL MOISTURE TELEMETRY & SENSOR NODES",
                "IDENTIFYING AND PREVENTING  HAZARDS": "SOIL MOISTURE TELEMETRY & SENSOR NODES",
                "SPOTTING HAZARDS": "MONITORING SOIL METRICS",
                "FAULTY WIRING DANGERS": "IRRIGATION SCHEDULING ALGORITHMS",
                "UNSAFE EQUIPMENT USE": "AUTOMATED VALVE CONTROL INFRASTRUCTURE",
                "PREVENTION IN PRACTICE": "PRECISION WATERING IN PRACTICE",
                "SAFETY EDUCATION AND RESEARCH": "IRRIGATION DATA SCIENCE & METEOROLOGY",
                "LEARNING FROM RESEARCH": "MACHINE LEARNING FOR CROP HYDROLOGY",
                "ACCIDENT TRENDS": "WATER CONSUMPTION BENCHMARKS",
                "PROGRAMS THAT WORK": "EDGE IOT TELEMETRY FRAMEWORKS",
                "APPLYING SAFETY IN SCHOOLS": "SYSTEM DEPLOYMENT IN AGRICULTURAL FIELDS",
                "APPLYING SAFETY": "INTEGRATING AI WITH DRIP CONTROLLERS",
                "REPORT HAZARDS EARLY": "TELEMETRY ANOMALY DETECTION",
                "EMERGENCY RESPONSE": "FAILSAFE VALVE & DROUGHT PROTOCOLS",
                "MEANING": "CORE METHODOLOGY",
                "WHY IT MATTERS IN SCHOOLS": "AGRICULTURAL EFFICIENCY",
                "KEY IDEA": "CLOSED-LOOP IOT OPTIMIZATION",
                "ELECTRICITY IS ESSENTIAL IN SCHOOLS": "WATER IS VITAL FOR PRECISION FARMING",
                "UNSAFE USE CAN CAUSE SERIOUS HARM": "OVER-IRRIGATION LEADS TO RUNOFF & LOSS",
                "EARLY SAFETY LEARNING BUILDS RESPONSIBILITY": "AUTOMATED SOIL SENSING SAVES WATER",
                "MANY POWER POINTS IN ONE PLACE": "MULTI-ZONE SOLENOID VALVE DISTRIBUTION",
                "TECHNOLOGY USE RAISES RISK": "MICROCONTROLLER TELEMETRY IN OPEN FIELDS",
                "SHARED SPACES MULTIPLY IMPACT": "WIDE-AREA TELEMETRY ACROSS CROP PLOTS",
                "WHY HAZARD-SPOTTING MATTERS": "WHY SENSOR CALIBRATION MATTERS",
                "WARNING SIGNS TO NOTICE": "SOIL MOISTURE THRESHOLD ALERTS",
                "WHAT TO DO WHEN YOU SEE A RISK": "FAILSAFE OVERRIDE ACTIONS",
                "HOW WIRING FAULTS BECOME DANGEROUS": "HYDROLOGIC DEFICIT AND STRESS ANALYSIS",
                "HIDDEN RISKS IN SCHOOL BUILDINGS": "SOIL MOISTURE GRADIENT DYNAMICS",
                "STOP PROBLEMS EARLY": "PREDICTIVE IRRIGATION SCHEDULING",
                "USE ONLY SAFE, WORKING DEVICES": "CALIBRATED CAPACITIVE PROBES",
                "AVOID SOCKET OVERLOADING": "PREVENT VALVE CAVITATION & BACKFLOW",
                "CONNECT EQUIPMENT CORRECTLY": "SECURE IOT SENSOR BUS CABLING",
                "QUICK SAFETY CHECKS": "ROUTINE SENSOR FIELD AUDITS",
                "REPORT, DON'T REPAIR": "AUTOMATED TELEMETRY NOTIFICATIONS",
                "FOLLOW SCHOOL RULES": "ADHERE TO PRECISION FARMING PROTOCOLS",
                "WHY RESEARCH MATTERS": "METEOROLOGICAL RESEARCH IMPACT",
                "WHAT EFFECTIVE PROGRAMS DO": "AI EVAPOTRANSPIRATION OPTIMIZATION",
                "WHAT INCIDENTS LEAD TO": "CONSEQUENCES OF CHRONIC WATER DEFICIT",
                "COMMON ROOT CAUSES": "CAUSES OF IRRIGATION INEFFICIENCY",
                "WHY AWARENESS MATTERS": "IMPORTANCE OF PRECISION DATA",
                "MAKE LEARNING HANDS-ON": "DEPLOY REAL-TIME FIELD SENSORS",
                "USE RELATABLE SITUATIONS": "CALIBRATE FOR LOCAL CROP CYCLES",
                "REINFORCE OFTEN": "CONTINUOUS EDGE MODEL RE-TUNING",
                "FROM KNOWLEDGE TO DAILY ACTION": "FROM SOIL TELEMETRY TO VALVE TRIGGER",
                "MAKE SAFETY PART OF ROUTINES": "AUTOMATE DAILY WATERING CYCLES",
                "BE READY FOR EMERGENCIES": "AUTOMATED DROUGHT FAILSAFE CONTROLS",
                "WHAT TO REPORT IMMEDIATELY": "PIPE RUPTURE & PRESSURE LEAK DETECTION",
                "HOW TO ACT SAFELY": "FAIL-CLOSED VALVE ACTUATION",
                "WHY EARLY REPORTING MATTERS": "PREVENTING CROP DESICCATION",
                "ROUTINE INSPECTIONS HELP SPOT WARNING SIGNS": "CONTINUOUS TELEMETRY MONITORS WATER USAGE",
                "REPORT ISSUES PROMPTLY AND LET TRAINED STAFF HANDLE REPAIRS": "ACTUATE DRIP VALVES VIA SMART IOT CONTROLLERS",
            }
            if h_norm in IRRIGATION_HEADINGS:
                res = IRRIGATION_HEADINGS[h_norm]
                return res if is_uppercase else res.title()

            # Dynamic domain synthesis for unlisted irrigation headings
            for key, rep in IRRIGATION_HEADINGS.items():
                if key in h_norm:
                    res = rep
                    return res if is_uppercase else res.title()

            res = f"AI IRRIGATION - {clean_h}"
            return res.upper() if is_uppercase else res.title()

        elif domain == "attendance":
            ATTENDANCE_HEADINGS = {
                "COMMUNITY AWARENESS": "SYSTEM ARCHITECTURE & USER TRAINING",
                "COMMUNITYINTERACTION PHOTOS": "SYSTEM DEPLOYMENT & FIELD PHOTOS",
                "COMMUNITY INTERACTION PHOTOS": "SYSTEM DEPLOYMENT & FIELD PHOTOS",
                "COMMUNITY AWARENESS PHOTOS": "BIOMETRIC CAPTURE & HARDWARE SETUP",
                "WHAT IS ELECTRIC SAFETY": "WHAT IS AI-BASED ATTENDANCE",
                "WHY SAFETY MATTERS": "WHY AUTOMATED ATTENDANCE MATTERS",
                "RISKS IN SCHOOLS": "LIMITATIONS OF MANUAL ROLL CALLS",
                "IDENTIFYING AND PREVENTING HAZARDS": "COMPUTER VISION & FACIAL RECOGNITION",
                "IDENTIFYING AND PREVENTING  HAZARDS": "COMPUTER VISION & FACIAL RECOGNITION",
                "SPOTTING HAZARDS": "REAL-TIME FACE VERIFICATION",
                "FAULTY WIRING DANGERS": "PROXY DETECTION AND PREVENTION",
                "UNSAFE EQUIPMENT USE": "EDGE EMBEDDED CAMERA INTEGRATION",
                "PREVENTION IN PRACTICE": "FACIAL RECOGNITION IN PRACTICE",
                "SAFETY EDUCATION AND RESEARCH": "AI ATTENDANCE RESEARCH & ADVANCES",
                "LEARNING FROM RESEARCH": "CONVOLUTIONAL NEURAL NETWORK MODELS",
                "ACCIDENT TRENDS": "ATTENDANCE ACCURACY BENCHMARKS",
                "PROGRAMS THAT WORK": "EDGE INFERENCE ARCHITECTURES",
                "APPLYING SAFETY IN SCHOOLS": "DEPLOYING IN CLASSROOM ENVIRONMENTS",
                "APPLYING SAFETY": "INTEGRATING AI WITH STUDENT DATABASES",
                "REPORT HAZARDS EARLY": "PROXY DETECTION & AUDIT LOGGING",
                "EMERGENCY RESPONSE": "PROXY DETECTION AND AUDIT PROTOCOLS",
                "MEANING": "CORE METHODOLOGY",
                "WHY IT MATTERS IN SCHOOLS": "INSTITUTIONAL EFFICIENCY",
                "KEY IDEA": "AUTOMATED VISUAL VERIFICATION",
            }
            if h_norm in ATTENDANCE_HEADINGS:
                res = ATTENDANCE_HEADINGS[h_norm]
                return res if is_uppercase else res.title()

            for key, rep in ATTENDANCE_HEADINGS.items():
                if key in h_norm:
                    res = rep
                    return res if is_uppercase else res.title()

            if any(k in h_norm for k in ("PHOTO", "INTERACTION", "IMAGE")):
                res = "SYSTEM DEPLOYMENT & FIELD PHOTOS"
                return res if is_uppercase else res.title()

            if "AWARENESS" in h_norm:
                res = "SYSTEM ARCHITECTURE & USER TRAINING"
                return res if is_uppercase else res.title()

            res = f"AI ATTENDANCE - {clean_h}"
            return res.upper() if is_uppercase else res.title()

        # Generic domain heading adaptation
        if any(k in h_norm for k in ("PHOTO", "INTERACTION", "IMAGE")):
            res = f"{project_title} - IMPLEMENTATION PHOTOS"
            return res.upper() if is_uppercase else res.title()
        if "AWARENESS" in h_norm:
            res = f"{project_title} - SYSTEM AWARENESS & DEPLOYMENT"
            return res.upper() if is_uppercase else res.title()

        words = clean_h.split()
        if len(words) <= 4:
            res = f"{project_title} - {clean_h}"
        else:
            res = f"{clean_h} in {project_title}"
        return res.upper() if is_uppercase else res.title()

    @classmethod
    def get_matter_replacement(
        cls,
        old_text: str,
        section_heading: str,
        project_title: str,
        domain: str,
        is_bullet: bool = False,
        item_index: int = 0,
    ) -> str:
        """Leave a visible editing cue when a template slot has no grounded text."""
        heading = section_heading.strip().lower()
        number = f" {item_index}" if item_index else ""
        if "reference" in heading or "bibliograph" in heading:
            return f"[Add verified source{number}.]"
        if "result" in heading or "evaluation" in heading:
            return f"[Add observation{number} and explain how it was measured.]"
        cues = {
            "objective": "State a measurable objective",
            "limitation": "Identify a constraint",
            "method": "Describe a step in the procedure",
            "conclusion": "Explain what the evidence supports",
            "problem": "Describe a problem you observed",
            "advantage": "Explain a benefit and its supporting evidence",
            "abstract": "Summarize the problem, approach and findings",
        }
        cue = next((text for key, text in cues.items() if key in heading), "Add project details")
        return f"[{cue} for {project_title}{' · item' + number if number else ''}.]"

    @classmethod
    def analyze_and_map_document(
        cls,
        template_path: str,
        project_title: str,
        problem_statement: str = "",
        custom_content: Optional[Dict[str, Any]] = None,
        existing_field_mapping: Optional[List[Dict[str, Any]]] = None,
        existing_field_values: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Performs exhaustive slide segmentation, element classification, and
        replacement synthesis across the entire DOCX template package.
        """
        clean_title = str(project_title).strip().strip('"\'')
        domain = cls.detect_project_domain(clean_title, problem_statement)
        doc = docx.Document(template_path)

        custom_content = dict(custom_content or {})
        field_values = dict(existing_field_values or {})
        field_values["project_title"] = clean_title
        field_values["title"] = clean_title
        field_values["project_name"] = clean_title

        mapped_fields: List[Dict[str, Any]] = []
        if existing_field_mapping:
            mapped_fields.extend(existing_field_mapping)

        analysis_rows: List[Dict[str, Any]] = []
        existing_mapped_origs = {
            fm.get("original_text", "").strip().lower()
            for fm in mapped_fields if fm.get("original_text")
        }
        existing_mapped_origs.update({
            fm.get("template_element", "").strip().lower()
            for fm in mapped_fields if fm.get("template_element")
        })

        # -------------------------------------------------------------
        # STEP 1: Slide Segmentation
        # -------------------------------------------------------------
        has_pg_markers = any(re.match(r"^Pg\.?\s*\d+", p.text.strip(), re.IGNORECASE) for p in doc.paragraphs)
        slides_data: List[List[Tuple[int, Any]]] = []
        current_slide: List[Tuple[int, Any]] = []

        for p_idx, p in enumerate(doc.paragraphs):
            t = p.text.strip()
            is_boundary = False
            if t:
                if has_pg_markers:
                    is_boundary = bool(re.match(r"^Pg\.?\s*\d+", t, re.IGNORECASE)) or (t.upper() in ("QUERIES??", "QUERIES?", "THANK YOU!!", "THANK YOU!"))
                else:
                    has_col_br = 'w:br' in p._p.xml and 'column' in p._p.xml
                    is_heading = (p_idx > 0 and len(t) < 50 and t.isupper() and len(t.split()) <= 7 and not t.startswith("P0"))
                    if has_col_br or is_heading or (t.upper() in FIXED_STRUCTURAL_HEADINGS):
                        is_boundary = True

            if is_boundary and current_slide:
                slides_data.append(current_slide)
                current_slide = [(p_idx, p)]
            else:
                current_slide.append((p_idx, p))

        if current_slide:
            slides_data.append(current_slide)

        logger.info(f"Segmented {len(slides_data)} slides from template: {os.path.basename(template_path)}")

        # -------------------------------------------------------------
        # STEP 2: Slide-by-Slide Element Classification & Mapping
        # -------------------------------------------------------------
        slide_context_map: Dict[int, Dict[str, Any]] = {}
        for s_idx, sl in enumerate(slides_data):
            slide_num = s_idx + 1
            slide_label = f"Slide {slide_num}"
            s_start = sl[0][0] if sl else 0
            s_end = sl[-1][0] if sl else 0

            # Check if this is the Cover Slide (Slide 1)
            if s_idx == 0:
                slide_context_map[1] = {
                    "slide_num": 1,
                    "slide_label": "Slide 1 (Cover)",
                    "original_heading": "Cover Title",
                    "new_heading": clean_title,
                    "matter": [clean_title],
                    "paragraph_indices": [p_idx for p_idx, _ in sl],
                    "start_paragraph_idx": s_start,
                    "end_paragraph_idx": s_end,
                }
                # Determine the true cover title paragraph
                designated_title_text = None
                for fm in mapped_fields:
                    if fm.get("arm_field") == "project_title":
                        designated_title_text = fm.get("original_text") or fm.get("template_element")
                        break

                cover_title_found = False
                for p_idx, p in sl:
                    t = p.text.strip()
                    if not t:
                        continue
                    t_upper = t.upper()

                    if re.match(r"^Pg\.?\s*\d+", t, re.IGNORECASE):
                        analysis_rows.append({
                            "slide": slide_label,
                            "original": t,
                            "classification": "Fixed Page Number",
                            "replacement": "PRESERVED (Fixed)",
                        })
                        continue

                    # Check if paragraph contains an embedded quoted title, e.g. Presentation on "ELECTRIFY THE FUTURE..."
                    quote_m = re.search(r'["“]([^"”]{5,120})["”]', t)
                    if quote_m and not cover_title_found:
                        cover_title_found = True
                        inner_cand = quote_m.group(1).strip()
                        full_token = quote_m.group(0).strip()
                        analysis_rows.append({
                            "slide": slide_label,
                            "original": t[:50],
                            "classification": "Project Title",
                            "replacement": clean_title,
                        })
                        if full_token.lower() not in existing_mapped_origs:
                            mapped_fields.append({
                                "id": f"field_cover_title_{p_idx}",
                                "template_element": full_token,
                                "original_text": full_token,
                                "sample_text": t[:80],
                                "inner_title": inner_cand,
                                "arm_field": "project_title",
                                "action": "replace",
                                "is_replaceable": True,
                                "content_type": "title",
                                "location": f"Slide 1 / Paragraph {p_idx + 1}",
                            })
                            existing_mapped_origs.add(full_token.lower())
                            existing_mapped_origs.add(inner_cand.lower())
                        continue

                    # Fixed structural & academic credentials
                    is_credential_label = any(sub in t_upper for sub in (
                        "PRESENTATION ON", "PRESENTED BY", "SUBMITTED BY", "UNDER THE GUIDANCE OF",
                        "COMMUNITY SERVICE PROJECT", "DEPARTMENT OF", "COLLEGE", "ENGINEERING",
                        "ASSOCIATE PROFESSOR", "ASSISTANT PROFESSOR", "HEAD OF THE DEPARTMENT",
                        "AUTONOMOUS", "BACHELOR OF", "DR.", "PH.D.",
                        "ACADEMIC REPORT", "PROJECT REPORT", "SEMINAR REPORT", "TECHNICAL REPORT", "A REPORT ON"
                    )) or re.match(r"^\d{2}[A-Z]{3}\d{2}[A-Z0-9]+", t)  # student roll numbers

                    if is_credential_label:
                        analysis_rows.append({
                            "slide": slide_label,
                            "original": t[:45],
                            "classification": "Fixed Academic Credential",
                            "replacement": "PRESERVED (Fixed)",
                        })
                        continue

                    # If this paragraph is the designated title, or no title found yet and it looks like a title:
                    is_title_candidate = False
                    if designated_title_text and designated_title_text.lower() in t.lower() and not is_credential_label:
                        is_title_candidate = True
                    elif not cover_title_found and not is_credential_label and len(t) >= 10:
                        is_title_candidate = True

                    if is_title_candidate and not cover_title_found:
                        cover_title_found = True
                        field_key = "project_title"
                        analysis_rows.append({
                            "slide": slide_label,
                            "original": t[:50],
                            "classification": "Project Title",
                            "replacement": clean_title,
                        })
                        if t.lower() not in existing_mapped_origs:
                            mapped_fields.append({
                                "id": f"field_cover_title_{p_idx}",
                                "template_element": t,
                                "original_text": t,
                                "sample_text": t[:80],
                                "arm_field": field_key,
                                "action": "replace",
                                "is_replaceable": True,
                                "content_type": "title",
                                "location": f"Slide 1 / Paragraph {p_idx + 1}",
                            })
                            existing_mapped_origs.add(t.lower())
                    else:
                        # Any other line on Slide 1 is a fixed student/guide credential
                        analysis_rows.append({
                            "slide": slide_label,
                            "original": t[:45],
                            "classification": "Fixed Academic Credential",
                            "replacement": "PRESERVED (Fixed)",
                        })
                continue

            # Check if this is the Table of Contents / Agenda Slide
            is_toc_slide = any(
                p.text.strip().upper() in ("CONTENTS", "AGENDA") or "CONTENTS" in p.text.strip().upper()
                for _, p in sl
            )

            if is_toc_slide:
                slide_label = f"Slide {slide_num} (TOC/Agenda)"
                slide_context_map[slide_num] = {
                    "slide_num": slide_num,
                    "slide_label": slide_label,
                    "original_heading": "Contents",
                    "new_heading": "Contents",
                    "matter": [p.text.strip() for _, p in sl if p.text.strip()],
                    "paragraph_indices": [p_idx for p_idx, _ in sl],
                    "start_paragraph_idx": s_start,
                    "end_paragraph_idx": s_end,
                }
                for p_idx, p in sl:
                    t = p.text.strip()
                    if not t:
                        continue
                    t_upper = t.upper()
                    if t_upper in ("CONTENTS", "AGENDA"):
                        analysis_rows.append({
                            "slide": slide_label,
                            "original": t,
                            "classification": "Fixed Structural Heading",
                            "replacement": "PRESERVED (Fixed)",
                        })
                        continue
                    if re.match(r"^Pg\.?\s*\d+", t, re.IGNORECASE):
                        analysis_rows.append({
                            "slide": slide_label,
                            "original": t,
                            "classification": "Fixed Page Number",
                            "replacement": "PRESERVED (Fixed)",
                        })
                        continue

                    # Fixed metadata / running headers / credentials in TOC slide
                    if cls.is_fixed_element(t):
                        analysis_rows.append({
                            "slide": slide_label,
                            "original": t,
                            "classification": "Fixed Academic Credential",
                            "replacement": "PRESERVED (Fixed)",
                        })
                        continue

                    # Check if this TOC entry is a canonical heading or project-specific heading
                    clean_t = t.rstrip(":-").strip()
                    if clean_t.upper() in CANONICAL_SECTION_HEADINGS:
                        analysis_rows.append({
                            "slide": slide_label,
                            "original": t,
                            "classification": "Canonical Section Title",
                            "replacement": "PRESERVED (Fixed)",
                        })
                    else:
                        # Project-specific TOC entry (e.g. "Community Awareness", "Introduction to Electric Safety")
                        rep_h = cls.get_heading_replacement(clean_t, clean_title, domain, is_uppercase=False)
                        field_key = f"toc_{p_idx}"
                        field_values[field_key] = rep_h
                        analysis_rows.append({
                            "slide": slide_label,
                            "original": t,
                            "classification": "Project-Specific TOC Item",
                            "replacement": rep_h,
                        })
                        if t.lower() not in existing_mapped_origs:
                            mapped_fields.append({
                                "id": f"field_toc_{p_idx}",
                                "template_element": t,
                                "original_text": t,
                                "sample_text": t,
                                "arm_field": field_key,
                                "action": "replace",
                                "is_replaceable": True,
                                "content_type": "toc_item",
                                "location": f"Slide {slide_num} / Paragraph {p_idx + 1}",
                            })
                            existing_mapped_origs.add(t.lower())
                continue

            # Regular Presentation Slide
            body_entries = [
                (p_idx, p) for p_idx, p in sl
                if p.text.strip()
                and not re.match(r"^(Pg\.?\s*\d+|QUERIES\??|Thank You)", p.text.strip(), re.IGNORECASE)
                and not cls.is_fixed_element(p.text.strip())
            ]

            # Record fixed elements in sl for analysis report
            for p_idx, p in sl:
                p_t = p.text.strip()
                if not p_t:
                    continue
                if re.match(r"^Pg\.?\s*\d+", p_t, re.IGNORECASE):
                    analysis_rows.append({
                        "slide": slide_label,
                        "original": p_t,
                        "classification": "Fixed Page Number",
                        "replacement": "PRESERVED (Fixed)",
                    })
                elif cls.is_fixed_element(p_t):
                    analysis_rows.append({
                        "slide": slide_label,
                        "original": p_t,
                        "classification": "Fixed Academic Credential",
                        "replacement": "PRESERVED (Fixed)",
                    })

            # Detect fixed closing/Q&A slides (where all non-page paragraphs are structural anchors)
            if not body_entries:
                continue

            # Identify Slide Heading
            first_p_idx, first_p = body_entries[0]
            first_t = first_p.text.strip()
            slide_heading = None
            content_items = []

            is_hdg_style = first_p.style.name.startswith("Heading")
            is_all_caps = len(first_t) < 55 and first_t.isupper() and len(first_t.split()) <= 7
            is_colon_hdg = len(first_t) < 45 and first_t.endswith(":-")

            clean_first = first_t.rstrip(":-").strip().upper()
            is_canonical_first = (
                clean_first in CANONICAL_SECTION_HEADINGS
                or any(clean_first.startswith(c) for c in ("ADVANTAGE", "DISADVANTAGE", "OBJECTIVE", "PROBLEM", "CONCLUSION", "REFERENCE"))
            )

            if is_canonical_first or is_hdg_style or is_all_caps or is_colon_hdg:
                slide_heading = first_t.rstrip(":-")
                content_items = body_entries[1:]
            else:
                slide_heading = None
                content_items = body_entries

            # Handle Slide Heading Classification & Replacement
            rep_heading = None
            if slide_heading:
                clean_sh = slide_heading.strip()
                sh_upper = clean_sh.upper()

                is_canonical_heading = (
                    sh_upper in CANONICAL_SECTION_HEADINGS
                    or any(sh_upper.startswith(c) for c in ("ADVANTAGE", "DISADVANTAGE", "OBJECTIVE", "PROBLEM", "CONCLUSION", "REFERENCE"))
                )

                if is_canonical_heading:
                    # Canonical heading (e.g. OBJECTIVES, ADVANTAGES & DISADVANTAGES, CONCLUSION, REFERENCES)
                    analysis_rows.append({
                        "slide": slide_label,
                        "original": first_t,
                        "classification": "Canonical Section Heading",
                        "replacement": "PRESERVED (Fixed)",
                    })
                else:
                    # TOPIC-SPECIFIC HEADING! (e.g. COMMUNITY AWARENESS, COMMUNITYINTERACTION PHOTOS, WHAT IS ELECTRIC SAFETY)
                    is_upper = clean_sh.isupper()
                    rep_heading = cls.get_heading_replacement(clean_sh, clean_title, domain, is_uppercase=is_upper)
                    hdg_field_key = f"slide_{slide_num}_heading"
                    field_values[hdg_field_key] = rep_heading
                    analysis_rows.append({
                        "slide": slide_label,
                        "original": first_t,
                        "classification": "Project-Specific Heading",
                        "replacement": rep_heading,
                    })

                    if first_t.lower() not in existing_mapped_origs:
                        mapped_fields.append({
                            "id": f"field_hdg_{slide_num}_{first_p_idx}",
                            "template_element": first_t,
                            "original_text": first_t,
                            "sample_text": first_t,
                            "arm_field": hdg_field_key,
                            "action": "replace",
                            "is_replaceable": True,
                            "content_type": "heading",
                            "location": f"Slide {slide_num} Heading",
                        })
                        existing_mapped_origs.add(first_t.lower())

            # Infer section context if no explicit in-slide heading
            curr_sec_name = slide_heading or f"Section {slide_num}"
            if not slide_heading and content_items:
                all_slide_text = " ".join([p.text.strip() for _, p in content_items])
                all_lower = all_slide_text.lower()
                if slide_num == 3:
                    curr_sec_name = "ABSTRACT"
                elif slide_num == 4:
                    curr_sec_name = "INTRODUCTION"
                elif "in conclusion" in all_lower or "conclusion" in all_lower:
                    curr_sec_name = "CONCLUSION"
                elif any(k in all_slide_text for k in ("NFPA", "OSHA", "IEEE", "ISO", "Standards", "Regulations", "Vol.", "No.", "pp.", "et al.")):
                    curr_sec_name = "REFERENCES"
                elif any(k in all_lower for k in ("problem", "hazard", "fault", "socket", "damage", "wiring")):
                    curr_sec_name = "PROBLEMS OBSERVED"
                elif any(k in all_lower for k in ("advantage", "disadvantage")):
                    curr_sec_name = "ADVANTAGES AND DISADVANTAGES"

            final_slide_heading = (
                rep_heading if (slide_heading and clean_sh.upper() not in CANONICAL_SECTION_HEADINGS and not is_canonical_heading)
                else (slide_heading or curr_sec_name)
            )
            slide_context_map[slide_num] = {
                "slide_num": slide_num,
                "slide_label": slide_label,
                "original_heading": slide_heading or curr_sec_name,
                "new_heading": final_slide_heading,
                "matter": [p.text.strip() for _, p in content_items if p.text.strip()],
                "paragraph_indices": [p_idx for p_idx, _ in sl],
                "start_paragraph_idx": s_start,
                "end_paragraph_idx": s_end,
            }

            # Handle Slide Content Items (Paragraphs, Bullets)
            for c_idx, (p_idx, p_obj) in enumerate(content_items, start=1):
                p_txt = p_obj.text.strip()
                if not p_txt or len(p_txt) < 3:
                    continue

                if re.match(r"^Pg\.?\s*\d+", p_txt, re.IGNORECASE):
                    analysis_rows.append({
                        "slide": slide_label,
                        "original": p_txt,
                        "classification": "Fixed Page Number",
                        "replacement": "PRESERVED (Fixed)",
                    })
                    continue

                if cls.is_fixed_element(p_txt):
                    analysis_rows.append({
                        "slide": slide_label,
                        "original": p_txt,
                        "classification": "Fixed Academic Credential",
                        "replacement": "PRESERVED (Fixed)",
                    })
                    continue

                # Protect canonical section labels within slide content (e.g. Advantages:-, Disadvantages:-)
                p_clean = p_txt.rstrip(":-").strip().upper()
                if p_clean in CANONICAL_SECTION_HEADINGS or p_txt.upper() in CANONICAL_SECTION_HEADINGS or any(p_clean == c for c in ("ADVANTAGES", "DISADVANTAGES", "OBJECTIVES", "REFERENCES")):
                    analysis_rows.append({
                        "slide": slide_label,
                        "original": p_txt,
                        "classification": "Canonical Structural Heading",
                        "replacement": "PRESERVED (Fixed)",
                    })
                    continue

                # Check if this paragraph is already mapped by custom_template_service
                matched_existing = None
                for fm in mapped_fields:
                    orig = fm.get("original_text", "").strip()
                    if orig and orig.lower() == p_txt.lower():
                        matched_existing = fm
                        break

                if matched_existing:
                    f_key = matched_existing.get("arm_field")
                    if matched_existing.get("action") == "fixed":
                        continue
                    existing_val = field_values.get(f_key)
                    if not existing_val:
                        rep_matter = cls.get_matter_replacement(
                            p_txt, curr_sec_name, clean_title, domain,
                            is_bullet=bool(p_obj.style.name.startswith("List") or p_txt.startswith("•")),
                            item_index=c_idx,
                        )
                        field_values[f_key] = rep_matter
                        existing_val = rep_matter
                    analysis_rows.append({
                        "slide": slide_label,
                        "original": p_txt[:45],
                        "classification": "Project-Specific Matter",
                        "replacement": str(existing_val)[:45],
                    })
                else:
                    # New unmapped paragraph/bullet! Map it now!
                    f_key = f"slide_{slide_num}_item_{c_idx}"
                    rep_matter = cls.get_matter_replacement(
                        p_txt, curr_sec_name, clean_title, domain,
                        is_bullet=bool(p_obj.style.name.startswith("List") or p_txt.startswith("•")),
                        item_index=c_idx,
                    )
                    field_values[f_key] = rep_matter
                    analysis_rows.append({
                        "slide": slide_label,
                        "original": p_txt[:45],
                        "classification": "Project-Specific Matter",
                        "replacement": rep_matter[:45],
                    })

                    if p_txt.lower() not in existing_mapped_origs:
                        mapped_fields.append({
                            "id": f"field_item_{slide_num}_{p_idx}",
                            "template_element": p_txt,
                            "original_text": p_txt,
                            "sample_text": p_txt[:80],
                            "arm_field": f_key,
                            "action": "replace",
                            "is_replaceable": True,
                            "content_type": "paragraph",
                            "location": f"Slide {slide_num} / Paragraph {p_idx + 1}",
                        })
                        existing_mapped_origs.add(p_txt.lower())

        # -------------------------------------------------------------
        # STEP 3: Print ARM Content Replacement Analysis Debug Table
        # -------------------------------------------------------------
        cls.log_replacement_analysis_table(analysis_rows)

        return {
            "domain": domain,
            "project_title": clean_title,
            "field_mapping": mapped_fields,
            "field_values": field_values,
            "analysis_rows": analysis_rows,
            "slide_context_map": slide_context_map,
            "total_elements_audited": len(analysis_rows),
        }

    @classmethod
    def log_replacement_analysis_table(cls, rows: List[Dict[str, Any]]) -> None:
        """
        Formats and prints the exact Section 15 debug table required by ARM.
        """
        header = f"\n{'='*105}\nARM CONTENT REPLACEMENT ANALYSIS\n{'='*105}"
        col_hdr = f"{'Slide / Page':<15} | {'Original Element':<40} | {'Classification':<22} | {'New Content / Status':<22}"
        sep = f"{'-'*15}-+-{'-'*40}-+-{'-'*22}-+-{'-'*22}"
        print(header)
        print(col_hdr)
        print(sep)
        logger.info(header)
        logger.info(col_hdr)
        logger.info(sep)

        def _safe_str(s: str) -> str:
            s = s.replace("\ufb01", "fi").replace("\ufb02", "fl")
            s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
            s = s.replace("\n", " ").strip()
            return s.encode("ascii", "replace").decode("ascii")

        for r in rows:
            orig = _safe_str(r["original"])
            if len(orig) > 38:
                orig = orig[:35] + "..."
            rep = _safe_str(r["replacement"])
            if len(rep) > 20:
                rep = rep[:18] + "..."
            line = f"{r['slide']:<15} | {orig:<40} | {r['classification']:<22} | {rep:<22}"
            try:
                print(line)
            except Exception:
                pass
            logger.info(line)

        footer = f"{'='*105}\n"
        print(footer)
        logger.info(footer)


semantic_slide_mapper = SemanticSlideMapper()
