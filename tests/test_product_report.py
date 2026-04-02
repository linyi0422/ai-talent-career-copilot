import unittest

from ai_talent import AITalentProductWorkflow
from ai_talent.product_report import AITalentReportAssembler
from test_product_workflow import build_sample_profile_packet


class ProductReportTests(unittest.TestCase):
    def setUp(self) -> None:
        workflow = AITalentProductWorkflow()
        result = workflow.run(profile_packet=build_sample_profile_packet())
        self.intake_packet = result["intake_packet"]
        self.narrative_packet_v2 = result["narrative_packet_v2"]
        self.workplace_strength_packet = result["workplace_strength_packet"]
        self.creator_strength_packet_v2 = result["creator_strength_packet_v2"]
        self.assembler = AITalentReportAssembler()

    def test_report_assembly_generates_export_ready_report(self) -> None:
        report = self.assembler.assemble(
            intake_packet=self.intake_packet,
            narrative_packet_v2=self.narrative_packet_v2,
            workplace_strength_packet=self.workplace_strength_packet,
            creator_strength_packet_v2=self.creator_strength_packet_v2,
        )

        self.assertEqual(report.report_type, "ai_talent_report")
        self.assertTrue(report.executive_summary)
        self.assertTrue(report.personal_narrative)
        self.assertGreaterEqual(len(report.workplace_strengths), 2)
        self.assertGreaterEqual(len(report.creator_strengths), 2)
        self.assertGreaterEqual(len(report.direction_signals), 2)
        self.assertGreaterEqual(len(report.next_steps), 3)
        self.assertEqual(len(report.source_packets), 4)

    def test_report_assembly_keeps_shareable_summary_grounded(self) -> None:
        report = self.assembler.assemble(
            intake_packet=self.intake_packet,
            narrative_packet_v2=self.narrative_packet_v2,
            workplace_strength_packet=self.workplace_strength_packet,
            creator_strength_packet_v2=self.creator_strength_packet_v2,
        )

        self.assertIn("主线", report.shareable_summary)
        self.assertIn("不确定性", report.shareable_summary)
        self.assertNotIn("保证", report.shareable_summary)
        self.assertNotIn("一定成功", report.shareable_summary)


if __name__ == "__main__":
    unittest.main()
