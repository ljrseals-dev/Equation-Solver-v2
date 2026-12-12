"""Regression tests for the v3 Worked Solution contract."""
import json
import unittest
from pathlib import Path
from lib.solver import solve_equation
from lib.worked_solution import validate_worked_solution

RULES = {
    "add_both_sides", "subtract_both_sides", "multiply_both_sides",
    "divide_both_sides", "factor", "expand", "substitute",
    "isolate_variable", "apply_inverse_function", "zero_product",
    "square_both_sides", "take_sqrt_both_sides",
}

class WorkedSolutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixtures = json.loads(Path("tests/test_worked_solutions.json").read_text())

    def test_equation_fixtures(self):
        for fixture in self.fixtures:
            if fixture["id"] == "broken_step":
                continue
            with self.subTest(fixture=fixture["id"]):
                result = solve_equation(fixture["equation"]).to_dict()
                worked = result.get("worked_solution") or {}
                claim = worked.get("claim", {})
                self.assertTrue(claim.get("verified"), result)
                for step in worked.get("steps", []):
                    self.assertIn(step.get("rule"), RULES)
                    self.assertTrue(step["check"]["result"] is True or
                                    step["equivalence"] == "non-preserving")
                if fixture["id"] == "quadratic":
                    rules = [step["rule"] for step in worked.get("steps", [])]
                    self.assertIn("factor", rules)
                    self.assertIn("zero_product", rules)
                    self.assertIn("isolate_variable", rules)
                if fixture.get("must_report_extraneous"):
                    self.assertTrue(claim.get("extraneous_roots"), claim)
                    self.assertIn("square_both_sides", [step["rule"] for step in worked.get("steps", [])])
                for restriction in fixture.get("domain_restrictions", []):
                    self.assertIn(restriction, claim.get("domain_restrictions", []))

    def test_broken_step_forces_unverified(self):
        bad = {
            "steps": [{"index": 1, "rule": "factor", "equivalence": "preserving",
                       "check": {"substitution": "deliberately false", "result": False}}],
            "claim": {"verified": True}
        }
        self.assertFalse(validate_worked_solution(bad)["claim"]["verified"])

if __name__ == "__main__":
    unittest.main()
