# © 2026 Lewis James Seals
"""SymPy-generated, fail-closed worked-solution traces."""
import sympy as sp
from sympy import latex

RULES = frozenset({
    "add_both_sides", "subtract_both_sides", "multiply_both_sides",
    "divide_both_sides", "factor", "expand", "substitute",
    "isolate_variable", "apply_inverse_function", "zero_product",
    "square_both_sides", "take_sqrt_both_sides",
})
NON_PRESERVING = frozenset({"square_both_sides", "take_sqrt_both_sides"})


def validate_worked_solution(worked):
    failures = []
    steps = worked.get("steps", [])
    for expected, step in enumerate(steps, 1):
        if step.get("index") != expected:
            failures.append("Step index sequence is not contiguous from 1.")
        if step.get("rule") not in RULES:
            failures.append("Step %s: rule outside closed vocabulary." % expected)
        eq_type = step.get("equivalence")
        rule = step.get("rule")
        if eq_type not in ("preserving", "non-preserving"):
            failures.append("Step %s: invalid equivalence classification." % expected)
        if eq_type == "non-preserving" and rule not in NON_PRESERVING:
            failures.append("Step %s: only squaring or square-root extraction may be non-preserving." % expected)
        if eq_type == "preserving" and step.get("check", {}).get("result") is not True:
            failures.append("Step %s: preserving transformation not verified." % expected)
        if step.get("check", {}).get("result") is False:
            failures.append("Step %s: explicit check failed." % expected)
    claim = worked.setdefault("claim", {})
    if not steps:
        failures.append("No transformation trace supplied.")
    if claim.get("extraneous_roots") and not any(
        s.get("rule") in NON_PRESERVING for s in steps
    ):
        failures.append("Extraneous roots reported without an explicit non-preserving step.")
    if not claim.get("candidate_checks_complete", False):
        failures.append("Original-equation candidate checks are incomplete.")
    claim["verified"] = bool(claim.get("verified")) and not failures
    if failures:
        claim["verification_failures"] = failures
    return worked


def _step(steps, equation, rule, justification, equivalence, description, result):
    steps.append({
        "index": len(steps) + 1,
        "equation_latex": equation,
        "rule": rule,
        "justification": justification,
        "equivalence": equivalence,
        "check": {"substitution": description, "result": bool(result)},
    })


def _candidate_substitution(equations, candidate, variable):
    substitutions = candidate if isinstance(candidate, dict) else {variable: candidate}
    if not substitutions:
        return False
    for equation in equations:
        try:
            value = sp.simplify((equation.lhs - equation.rhs).subs(substitutions))
            if value != 0:
                return False
        except Exception:
            return False
    return True


def build_worked_solution(text, parsed, sol, symbols_list, ti_program):
    equations = parsed if isinstance(parsed, list) else [parsed]
    steps = []
    original = equations[0]
    variable = sp.Symbol(symbols_list[0]) if len(symbols_list) == 1 else None
    residual = sp.together(original.lhs - original.rhs)
    numerator, denominator = sp.fraction(residual)
    restrictions = []
    if denominator != 1 and variable is not None:
        for root in sp.solve(denominator, variable):
            restrictions.append("%s != %s" % (variable, root))

    # E0 is represented by input. Each item in steps is a real transition.
    # First move every equation to a residual equal to zero.
    if sp.simplify(original.rhs) != 0:
        _step(steps, latex(sp.Eq(residual, 0)), "subtract_both_sides",
              "Subtracting the right-hand side from both sides preserves the equation.",
              "preserving", "simplify((original LHS - original RHS) - residual) == 0",
              sp.simplify((original.lhs-original.rhs)-residual) == 0)

    # Clearing a nontrivial denominator is equivalent only where that
    # denominator is nonzero; the excluded values are retained as restrictions.
    if denominator != 1:
        denominator_safe = (denominator.is_zero is False) or bool(restrictions)
        clearing_check = (sp.simplify((original.lhs-original.rhs)*denominator - numerator) == 0
                          and denominator_safe)
        _step(steps, latex(sp.Eq(numerator, 0)), "multiply_both_sides",
              "Multiplying by the common denominator preserves solutions only where that denominator is nonzero.",
              "preserving", "Verify denominator nonzero on the declared domain restrictions.",
              clearing_check)

    normalized = sp.expand(numerator)
    if sp.simplify(normalized - numerator) != 0:
        _step(steps, latex(sp.Eq(normalized, 0)), "expand",
              "Expanding the expression preserves its value and its zeros.",
              "preserving", "simplify(numerator - expanded numerator) == 0",
              sp.simplify(numerator-normalized) == 0)

    # A radical equality can be squared only with an explicit warning.
    radical = any(p.exp == sp.Rational(1, 2)
                  for side in (original.lhs, original.rhs) for p in side.atoms(sp.Pow))
    solve_expression = numerator
    if radical:
        squared_left = sp.expand(original.lhs ** 2)
        squared_right = sp.expand(original.rhs ** 2)
        squared_residual = sp.expand(squared_left - squared_right)
        _step(steps, latex(sp.Eq(squared_left, squared_right)), "square_both_sides",
              "Squaring both sides creates a candidate equation but may introduce extraneous roots.",
              "non-preserving", "Both sides squared using SymPy; candidates must be checked in the original equation.",
              sp.simplify(squared_residual - (squared_left-squared_right)) == 0)
        solve_expression = squared_residual

    factored = sp.factor(solve_expression)
    if factored != solve_expression:
        _step(steps, latex(sp.Eq(factored, 0)), "factor",
              "Factoring rewrites the expression without changing its zero set.",
              "preserving", "simplify(expanded expression - factored expression) == 0",
              sp.simplify(solve_expression-factored) == 0)

    # Show zero-product and isolation when SymPy confirms a product of linear factors.
    linear_roots = []
    if variable is not None and factored.is_Mul:
        factors = list(factored.as_ordered_factors())
        if factors and all(sp.Poly(f, variable).degree() == 1 for f in factors):
            linear_roots = [sp.solve(f, variable)[0] for f in factors]
            disjunction = r"\quad\text{or}\quad".join(
                latex(sp.Eq(f, 0)) for f in factors
            )
            _step(steps, disjunction, "zero_product",
                  "A product is zero exactly when at least one factor is zero.",
                  "preserving", "Compare exact roots of the product and its linear factors.",
                  set(linear_roots) == set(sp.solve(factored, variable)))
            isolated = r"\quad\text{or}\quad".join(
                latex(sp.Eq(variable, root)) for root in linear_roots
            )
            _step(steps, isolated, "isolate_variable",
                  "Solving each linear factor equation isolates the variable.",
                  "preserving", "Substitute each isolated root into the factored equation.",
                  all(sp.simplify(factored.subs(variable, root)) == 0 for root in linear_roots))
    elif variable is not None:
        try:
            polynomial = sp.Poly(factored, variable)
            if polynomial.degree() == 1:
                isolated_roots = sp.solve(factored, variable)
                if isolated_roots:
                    isolated = r"\quad\text{or}\quad".join(
                        latex(sp.Eq(variable, root)) for root in isolated_roots
                    )
                    _step(steps, isolated, "isolate_variable",
                          "Solving the linear equation isolates the variable.",
                          "preserving", "Substitute the isolated root into the normalized equation.",
                          all(sp.simplify(factored.subs(variable, root)) == 0
                              for root in isolated_roots))
        except (sp.PolynomialError, TypeError, ValueError):
            pass

    solver_candidates = sol if isinstance(sol, list) else ([] if sol is None else [sol])
    candidate_values = []
    for candidate in solver_candidates:
        if isinstance(candidate, dict):
            candidate_values.append(candidate.get(variable, candidate) if variable else candidate)
        else:
            candidate_values.append(candidate)

    # Include all roots of the squared equation so extraneous roots are visible.
    if radical and variable is not None:
        try:
            for value in sp.solve(solve_expression, variable):
                if value not in candidate_values:
                    candidate_values.append(value)
        except Exception:
            pass

    accepted, extraneous, candidate_checks = [], [], []
    seen = set()
    for candidate in candidate_values:
        key = sp.srepr(candidate)
        if key in seen:
            continue
        seen.add(key)
        valid = _candidate_substitution(equations, candidate, variable)
        rendered = str(candidate)
        candidate_checks.append({
            "candidate": rendered,
            "substitution": "Substitute into original input equation E0.",
            "result": valid,
        })
        (accepted if valid else extraneous).append(rendered)

    # Solver result must be completely represented; do not claim verified for
    # implicit/infinite/system solutions this scalar trace cannot enumerate.
    expected_count = len(solver_candidates)
    complete = (bool(solver_candidates) and variable is not None and len(equations) == 1
                and len(accepted) == expected_count)
    if radical:
        complete = complete and bool(candidate_checks)
    claim = {
        "solution_set": accepted,
        "domain_restrictions": sorted(set(restrictions)),
        "extraneous_roots": extraneous,
        "candidate_checks": candidate_checks,
        "candidate_checks_complete": complete,
        "verified": complete and all(c["result"] or c["candidate"] in extraneous for c in candidate_checks)
                    and all(s["check"]["result"] is True for s in steps
                            if s["equivalence"] == "preserving"),
    }
    return validate_worked_solution({
        "input": text, "steps": steps, "claim": claim,
        "ti84_program": ti_program,
        "limits": "SymPy-verified; LLM did not author the trace",
    })
