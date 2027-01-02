"""Opt-in live checks, runnable without the database or pytest fixtures."""
import os
import unittest
from unittest.mock import patch

from apps.api.services.ai.gemini import GeminiProvider
from packages.report_generator.generator import AIReportGenerator
from packages.report_planner.schema import SectionPlanItem


class TestLiveGemini(unittest.TestCase):
    def setUp(self):
        key = os.getenv("ARM_TEST_GEMINI_API_KEY")
        if not key or key.startswith("placeholder"):
            self.skipTest("Set ARM_TEST_GEMINI_API_KEY to run the live Gemini checks.")
        self.provider = GeminiProvider(api_key=key)

    def test_stage7_report_generation(self):
        """Require real Gemini structured generation. A fallback is a test failure."""
        project_facts = {
            "title": "Automated Student Attendance Management System",
            "description": "An edge AI facial recognition student attendance management system.",
            "problem_statement": "Manual roll call is error-prone and consumes classroom instructional time.",
            "objectives": "Automate attendance capture using classroom cameras.",
            "methodology": "Edge cameras run MTCNN face detection and cosine similarity verification.",
            "technologies": ["Python", "FastAPI", "OpenCV", "PyTorch"]
        }

        sec_plan = SectionPlanItem(
            section_id="sec_abstract",
            title="Abstract",
            level=1,
            order=1,
            purpose="Executive summary of the attendance automation problem and edge vision solution.",
            required=True,
            content_requirements=["Manual attendance problem", "Edge camera solution"]
        )

        with patch.object(AIReportGenerator, "_synthesize_fallback_section",
                          side_effect=AssertionError("Gemini failed to return a valid section")):
            output = AIReportGenerator.generate_single_section(
                section_plan=sec_plan,
                project_data=project_facts,
                evidence_items=[],
                ai_provider=self.provider
            )

        assert output is not None
        assert output.section_id == "sec_abstract"
        assert output.section_title == "Abstract"
        assert len(output.content_blocks) > 0
        assert output.word_count > 15
        assert output.grounding_status in ("grounded", "partially_grounded", "requires_review")

    def test_stage8_citation_verification(self):
        """Extract a measurable claim from a synthetic sentence using Gemini."""
        prompt = "Extract verifiable claims from this academic sentence: 'The facial recognition system achieved 94.2% accuracy on the test set.'"
        res = self.provider.generate_text(prompt, temperature=0.1)
        assert len(res) > 0
        assert "94.2" in res or "accuracy" in res.lower()
