"""Exact symbolic regression checks for the advanced quadratic corpus."""
import json
import unittest
from pathlib import Path

import sympy as sp
from sympy.parsing.sympy_parser import parse_expr

X = sp.Symbol("x")


def parse_equation(text):
    left, separator, right = text.partition("=")
    if not separator:
        return parse_expr(left, evaluate=True), sp.Integer(0)
    return parse_expr(left, evaluate=True), parse_expr(right, evaluate=True)


def same_solution_set(actual, expected):
    if len(actual) != len(expected):
        return False
    unmatched = list(actual)
    for wanted in expected:
        for index, candidate in enumerate(unmatched):
            if sp.simplify(candidate - wanted) == 0:
                unmatched.pop(index)
                break
        else:
            return False
    return not unmatched


def solve_with_domain(left, right, exclusions):
    residual = sp.together(left - right)
    numerator, denominator = sp.fraction(residual)
    candidates = sp.solve(numerator, X)
    excluded_values = [parse_expr(value, evaluate=True) for value in exclusions]
    valid = []
    for candidate in candidates:
        if sp.simplify(denominator.subs(X, candidate)) == 0:
            continue
        if any(sp.simplify(candidate - excluded) == 0 for excluded in excluded_values):
            continue
        valid.append(candidate)
    return valid, denominator


class AdvancedQuadraticCorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path("data/advanced_quadratics.jsonl")
        cls.records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def test_ids_are_unique_and_splits_are_valid(self):
        ids = [record["id"] for record in self.records]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(record["split"] in {"train", "evaluation"} for record in self.records))
        self.assertEqual(sum(record["split"] == "train" for record in self.records), 20)
        self.assertEqual(sum(record["split"] == "evaluation" for record in self.records), 12)

    def test_every_record_has_explicit_original_provenance(self):
        for record in self.records:
            with self.subTest(record=record["id"]):
                self.assertEqual(record["source"]["type"], "original_generated")
                self.assertEqual(record["source"]["license"], "project-original")
                self.assertIsNone(record["worked_solution"])
                self.assertIn(record["difficulty"], range(1, 6))

    def test_exact_solution_sets_and_domain_exclusions(self):
        for record in self.records:
            with self.subTest(record=record["id"]):
                left, right = parse_equation(record["equation"])
                actual, denominator = solve_with_domain(left, right, record["domain_exclusions"])
                expected = [parse_expr(value, evaluate=True) for value in record["expected_solutions"]]
                self.assertTrue(same_solution_set(actual, expected),
                                msg=f"expected {expected}, got {actual} for {record['equation']}")
                for excluded_text in record["domain_exclusions"]:
                    excluded = parse_expr(excluded_text, evaluate=True)
                    self.assertEqual(sp.simplify(denominator.subs(X, excluded)), 0)
                    self.assertFalse(any(sp.simplify(candidate - excluded) == 0 for candidate in actual))


if __name__ == "__main__":
    unittest.main()
