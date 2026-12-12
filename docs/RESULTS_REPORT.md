# RESULTS_REPORT — Equation Solver v3

## Delivered in this branch

- Added \`lib/worked_solution.py\` for SymPy-generated transformation traces and validation.
- Extended \`lib/solver.py\` to include the W object in its serialized result.
- Updated \`api/solve.py\` to expose the same JSON contract.
- Updated \`api/chat.js\`: typed equation messages are sent to \`/api/solve\` before Anthropic; the model receives W as authoritative context and is instructed not to invent steps.
- Updated \`public/app.js\`, \`public/index.html\`, and \`public/styles.css\` with expandable trace, rule chips, status badges, KaTeX rendering, and a Verify consistency control.
- Added linear, quadratic, rational, radical, and deliberately broken-step fixtures and Python regression tests.
- Documented the W schema and correctness contract in README.

## Trace behavior implemented

- E0 is the original input; the \`steps\` array contains transitions numbered from 1.
- Factored products of linear factors can emit explicit \`factor\`, \`zero_product\`, and \`isolate_variable\` transitions.
- Radical equations can emit a visibly non-preserving \`square_both_sides\` transition; candidates from the squared equation are substituted into E0 and invalid candidates are listed as extraneous.
- Rational equations record denominator exclusions and solve the numerator only on the restricted domain.
- The closed rule vocabulary and step index sequence are validated.
- A missing/incomplete candidate ledger, failed preserving check, invalid rule, or unaccounted extraneous candidate forces \`claim.verified=false\`.

## What is machine-checked vs narrated

**SymPy-generated / machine-checked:** algebraic expressions, factorization, supported zero-product and isolation checks, candidate substitution into the original equation, and symbolic checks attached to generated preserving steps.

**LLM-narrated / not machine-verified:** natural-language explanation around the returned W, all proof/physics/theory/philosophy responses, and OCR/image transcription. The LLM is instructed not to author or alter typed-equation steps.

**Frontend limitation:** the browser Verify control checks consistency of the server-provided ledger; it does not execute SymPy and is not an independent proof.

## Explicit limits

- The trace generator is not yet a general-purpose derivation engine. It only emits transitions it can construct and check; systems, inequalities, infinite/periodic solution sets, implicit domains, branch cuts, and many advanced forms are not fully represented.
- A scalar candidate ledger cannot certify arbitrary multi-variable or infinite solution sets; such cases must fail closed.
- TI-84 Plus CE TI-BASIC output remains **UNTESTED ON HARDWARE**.
- The existing honest-limits framing remains: non-equation outputs are **AI-generated / not machine-verified**, and philosophy is a map of positions and objections, not a solution.

## Test status

The regression fixtures and tests are committed under \`tests/test_worked_solutions.json\` and \`tests/test_worked_solutions.py\`. They are **NOT RUN** in this delivery. The GitHub Actions workflow has not yet reported a run for the latest branch commit. No CI pass, test pass, deployment, or hardware execution is claimed.
