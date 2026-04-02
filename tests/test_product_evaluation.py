import unittest

from ai_talent import AITalentProductWorkflow, evaluate_product_workflow_output
from test_product_workflow import build_sample_profile_packet


class ProductWorkflowEvaluationTests(unittest.TestCase):
    def setUp(self) -> None:
        workflow = AITalentProductWorkflow()
        self.result = workflow.run(profile_packet=build_sample_profile_packet())

    def test_evaluate_product_workflow_output_returns_full_report(self) -> None:
        report = evaluate_product_workflow_output(self.result)

        self.assertGreater(report.max_score, 0)
        self.assertGreaterEqual(len(report.packet_results), 4)
        self.assertGreaterEqual(len(report.workflow_checks), 3)
        self.assertTrue(any(item.packet_name == "intake_packet" for item in report.packet_results))
        self.assertTrue(any(item.packet_name == "creator_strength_packet_v2" for item in report.packet_results))

    def test_product_workflow_passes_baseline_eval(self) -> None:
        report = evaluate_product_workflow_output(self.result)

        self.assertTrue(report.passed)
        self.assertGreaterEqual(report.overall_score, int(report.max_score * 0.75))


if __name__ == "__main__":
    unittest.main()
