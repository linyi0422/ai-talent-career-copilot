from pathlib import Path
import unittest

from ai_talent.product_eval_runner import load_product_eval_cases, run_product_eval_cases


class ProductEvalRunnerTests(unittest.TestCase):
    def test_load_product_eval_cases(self) -> None:
        case_path = Path(__file__).resolve().parent.parent / "eval_cases" / "product_workflow_cases.json"
        cases = load_product_eval_cases(case_path)

        self.assertGreaterEqual(len(cases), 2)
        self.assertTrue(all(case.answers for case in cases))

    def test_run_product_eval_cases(self) -> None:
        case_path = Path(__file__).resolve().parent.parent / "eval_cases" / "product_workflow_cases.json"
        results = run_product_eval_cases(case_path)

        self.assertEqual(len(results), 2)
        self.assertTrue(all(result.passed for result in results))
        self.assertTrue(all(result.evaluation.passed for result in results))


if __name__ == "__main__":
    unittest.main()
