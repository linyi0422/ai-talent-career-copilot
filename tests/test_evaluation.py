import unittest

from ai_talent import TalentBackendWorkflow, evaluate_workflow_output
from test_backend_workflow import build_sample_profile_packet


class WorkflowEvaluationTests(unittest.TestCase):
    def setUp(self) -> None:
        workflow = TalentBackendWorkflow(llm_mode="rule")
        self.result = workflow.run(profile_packet=build_sample_profile_packet())

    def test_evaluate_workflow_output_returns_full_report(self) -> None:
        report = evaluate_workflow_output(self.result)

        self.assertGreater(report.max_score, 0)
        self.assertGreaterEqual(len(report.packet_results), 5)
        self.assertGreaterEqual(len(report.workflow_checks), 3)
        self.assertTrue(any(item.packet_name == "psych_packet" for item in report.packet_results))
        self.assertTrue(any(item.packet_name == "summary_packet" for item in report.packet_results))

    def test_rule_workflow_passes_baseline_eval(self) -> None:
        report = evaluate_workflow_output(self.result)

        self.assertTrue(report.passed)
        self.assertGreaterEqual(report.overall_score, int(report.max_score * 0.75))


if __name__ == "__main__":
    unittest.main()
