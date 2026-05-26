import unittest
import os
from pathlib import Path

from workflows.investment_research.workflow import InvestmentResearchWorkflow


class WorkflowTest(unittest.TestCase):
    def test_research_report_shape(self):
        os.environ["ALPHAFORGE_DATA_MODE"] = "demo"
        workflow = InvestmentResearchWorkflow(Path(__file__).resolve().parents[1])
        result = workflow.run("分析 TSLA 未来半年走势", "TSLA")
        self.assertEqual(result["context"]["symbol"], "TSLA")
        self.assertEqual(len(result["opinions"]), 4)
        self.assertIn("decision", result)
        self.assertIn("markdown", result)
        self.assertIn("audit", result["context"])
        self.assertIn("checks", result["context"]["audit"])

    def test_audit_endpoint_shape(self):
        os.environ["ALPHAFORGE_DATA_MODE"] = "demo"
        workflow = InvestmentResearchWorkflow(Path(__file__).resolve().parents[1])
        result = workflow.audit("分析 TSLA 未来半年走势", "TSLA")
        self.assertEqual(result["context"]["symbol"], "TSLA")
        self.assertIn("audit", result)
        self.assertIn("lineage", result)


if __name__ == "__main__":
    unittest.main()
