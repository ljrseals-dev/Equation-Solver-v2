"""SymPy-authored, fail-closed worked-solution contract."""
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
    for i, step in enumerate(worked.get("steps", [])):
        if step.get("rule") not in RULES:
            failures.append("Step %s: rule outside closed vocabulary." % i)
        if step.get("equivalence") not in ("preserving", "non-preserving"):
            failures.append("Step %s: invalid equivalence classification." % i)
        if step.get("equivalence") == "preserving" and step.get("check", {}).get("result") is not True:
            failures.append("Step %s: preserving transformation not verified." % i)
        if step.get("equivalence") == "non-preserving" and step.get("rule") not in NON_PRESERVING:
            failures.append("Step %s: invalid non-preserving rule." % i)
    claim = worked.setdefault("claim", {})
    if not worked.get("steps"):
        failures.append("No trace steps supplied.")
    if any(s.get("check", {}).get("result") is False for s in worked.get("steps", [])):
        failures.append("At least one step check failed.")
    claim["verified"] = bool(claim.get("verified")) and not failures
    if failures:
        claim["verification_failures"] = failures
    return worked


def build_worked_solution(text, parsed, sol, symbols_list, ti_program):
    eqs = parsed if isinstance(parsed, list) else [parsed]
    steps = []
    original = eqs[0]
    steps.append({
        "index": 0, "equation_latex": latex(original), "rule": "substitute",
        "justification": "SymPy parsed the supplied equation; this is the reference state.",
        "equivalence": "preserving",
        "check": {"substitution": "Initial reference state; no preceding transformation.", "result": True},
    })
    residual = sp.expand(original.lhs - original.rhs)
    normalized = sp.Eq(residual, 0)
    if normalized != original:
        steps.append({
            "index": len(steps), "equation_latex": latex(normalized), "rule": "subtract_both_sides",
            "justification": "Subtracting the right-hand side from both sides preserves the equation.",
            "equivalence": "preserving",
            "check": {"substitution": "simplify((LHS - RHS) - normalized residual) == 0",
                      "result": sp.simplify((original.lhs-original.rhs)-residual) == 0},
        })
    factored = sp.factor(residual)
    if factored != residual:
        steps.append({
            "index": len(steps), "equation_latex": latex(sp.Eq(factored, 0)), "rule": "factor",
            "justification": "Factoring preserves the polynomial expression and its zeros.",
            "equivalence": "preserving",
            "check": {"substitution": "simplify(expanded residual - factored residual) == 0",
                      "result": sp.simplify(residual-factored) == 0},
        })
    restrictions = set()
    denominator = sp.denom(sp.together(original.lhs-original.rhs))
    if denominator != 1:
        for root in sp.solve(denominator):
            for symbol in sorted(denominator.free_symbols, key=str):
                restrictions.add("%s != %s" % (symbol, root))
    candidates = sol if isinstance(sol, list) else ([] if sol is None else [sol])
    accepted, extraneous = [], []
    variable = sp.Symbol(symbols_list[0]) if len(symbols_list) == 1 else None
    for candidate in candidates:
        substitutions = candidate if isinstance(candidate, dict) else ({variable: candidate} if variable is not None else {})
        if not substitutions:
            continue
        valid = True
        for equation in eqs:
            try:
                valid = valid and sp.simplify((equation.lhs-equation.rhs).subs(substitutions)) == 0
            except Exception:
                valid = False
        rendered = {str(k): str(v) for k, v in candidate.items()} if isinstance(candidate, dict) else str(candidate)
        (accepted if valid else extraneous).append(rendered)
    # Radical equations: enumerate roots introduced by squaring, then retain
    # invalid candidates explicitly as extraneous rather than silently dropping them.
    if original.lhs.has(sp.Pow) or original.rhs.has(sp.Pow):
        if any(power.exp == sp.Rational(1, 2) for power in (original.lhs.atoms(sp.Pow) | original.rhs.atoms(sp.Pow))):
            try:
                squared_candidates = sp.solve(sp.expand(original.lhs**2-original.rhs**2), variable) if variable is not None else []
                for candidate in squared_candidates:
                    if str(candidate) in [str(v) for v in accepted+extraneous]:
                        continue
                    valid = sp.simplify((original.lhs-original.rhs).subs({variable:candidate})) == 0
                    rendered = str(candidate)
                    (accepted if valid else extraneous).append(rendered)
            except Exception:
                pass
    claim = {
        "solution_set": accepted, "domain_restrictions": sorted(restrictions),
        "extraneous_roots": extraneous,
        "verified": bool(sol is not None and len(accepted) == len(candidates)
                         and all(s["check"]["result"] is True for s in steps)),
    }
    return validate_worked_solution({
        "input": text, "steps": steps, "claim": claim, "ti84_program": ti_program,
        "limits": "SymPy-verified; LLM did not author the trace",
    })
