# Equation Solver + TI-84 Companion v2

Mobile-first web app that:

1. Accepts a typed equation, image upload, or camera capture.
2. Solves with **SymPy** (numbered steps, substitution check).
3. Emits a **TI-84 Plus CE TI-BASIC** program (always marked untested on hardware).

Also includes a research/weights scaffold for scoring biology test items (data-dependent; see report).

## Quick start (local)

```bash
# Already has SymPy in many environments; otherwise:
# pip install sympy pillow pytesseract

cd equation-solver
python app/server.py
# open http://localhost:8000
```

API:

```bash
curl -X POST http://localhost:8000/api/solve \
  -H 'Content-Type: application/json' \
  -d '{"equation": "x**2 - 5*x + 6 = 0"}'
```

## Project layout

```
equation-solver/
├── app/server.py          # stdlib HTTP server + /api/solve
├── lib/solver.py          # SymPy core, steps, TI-BASIC generator
├── public/                # static frontend (Vercel-ready)
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── data/weights.json      # placeholder weights + honest status
├── tests/
│   ├── test_equations.json
│   └── solved_examples.json
├── docs/RESULTS_REPORT.md
└── README.md
```

## Vercel / static deploy

The `public/` folder is a static site. Deploy it to Vercel, Netlify, or any static host.

For the solver API you need a Python runtime:

- Option A: Vercel Python serverless function that imports `lib/solver.py` and exposes the same JSON contract.
- Option B: Keep the stdlib server on Railway / Render / Fly and set `API` in `app.js` to that origin (CORS already open).
- No secrets or API keys are required.

## TI-84 notes

- Generated programs use single-letter variables, `Input`, `Disp`, `Pause`.
- No symbolic CAS; numeric values of exact solutions are shown when possible.
- Always labelled **UNTESTED ON HARDWARE**. Do not assume they run until you transfer and execute them yourself.
- Practical token / memory limits on the CE are modest; long programs may need trimming.

## Research pipeline (Part 1)

Requires the answer-key PDFs and the four Google Drive question folders. Once available:

1. OCR keys → table `(topic, test_name, qnum, letter)`.
2. Match questions by the same keys.
3. Extract features (keyword overlap, option elimination, …).
4. Feed discrete weight grids into Brute Genius (`ljrseals-dev/redesigned-fiesta`) or a local Cartesian product.
5. Report train / held-out accuracy vs 20 % baseline.

See `data/weights.json` and `docs/RESULTS_REPORT.md` for the current honest state.

## License

Code in this deliverable is provided as-is for the requested evaluation. Brute Genius retains its own license.

## v2: Reasoning Chat (math, theorems, physics, theory, philosophy)

- `public/` is now a chat UI with photo/camera attach (resized in the browser, read by the model's vision).
- `api/solve.py` (Python, SymPy) verifies typed equations first; `api/chat.js` (Node) sends the conversation to the Anthropic API.
- Equations get a SymPy-verified answer plus a TI-84 Plus CE program. Everything else gets a mode-specific answer (proof, physics with unit and limit checks, open-vs-established theory, philosophy as positions and objections).
- Deploy on Vercel: import the repo, set `ANTHROPIC_API_KEY` (optional `ANTHROPIC_MODEL`, default `claude-sonnet-5-5`). The key stays server-side.
- Honest limits: non-equation answers are AI-generated and not machine-verified; proofs and physics derivations should be checked. Philosophy questions get a map of positions, not a "solution". The old `app/server.py` is local-only and does not serve the chat API.

## Show-Your-Work Contract (v3)

Typed equation responses expose a SymPy-generated Worked Solution object. The original equation E0 is retained in \`input\`; each item in \`steps\` is an actual transformation E(i-1) → Ei, numbered from 1.

\`\`\`json
{
  "input": "x**2 - 5*x + 6 = 0",
  "steps": [{
    "index": 1,
    "equation_latex": "(x - 2)(x - 3) = 0",
    "rule": "factor",
    "justification": "Factoring rewrites the expression without changing its zero set.",
    "equivalence": "preserving",
    "check": {"substitution": "SymPy symbolic equivalence check", "result": true}
  }],
  "claim": {
    "solution_set": ["2", "3"],
    "domain_restrictions": [],
    "extraneous_roots": [],
    "candidate_checks": [],
    "candidate_checks_complete": true,
    "verified": true
  },
  "ti84_program": "TI-BASIC text",
  "limits": "SymPy-verified; LLM did not author the trace"
}
\`\`\`

The closed rule vocabulary is \`add_both_sides\`, \`subtract_both_sides\`,
\`multiply_both_sides\`, \`divide_both_sides\`, \`factor\`, \`expand\`,
\`substitute\`, \`isolate_variable\`, \`apply_inverse_function\`, \`zero_product\`,
\`square_both_sides\`, and \`take_sqrt_both_sides\`. No free-text rule names are accepted.
Squaring and taking square roots are explicitly marked non-preserving. Any candidates
introduced by these operations must be checked against the original equation and
invalid candidates listed in \`extraneous_roots\`.

For every preserving step, the implementation must supply a successful SymPy check.
Every reported solution candidate is substituted into the original equation E0.
The claim is verified only when candidate checking is complete, every accepted
candidate passes, every extraneous candidate is explicitly identified, and every
preserving step check succeeds. Unsupported or incompletely represented cases
must remain unverified.

The browser Verify control checks the supplied trace/check ledger for consistency;
it does not run SymPy in JavaScript and is not an independent symbolic proof.
Proof, physics, theory, philosophy, and image/OCR-derived answers remain
**AI-generated / not machine-verified** and do not receive a fabricated W object.
Philosophy remains a map of positions and objections, not a solved equation.
Generated TI-84 programs remain **UNTESTED ON HARDWARE**.


## Advanced Quadratic Corpus (v1)

The advanced-quadratics seed corpus is stored in `data/advanced_quadratics.jsonl`. It covers non-monic and fractional-coefficient equations, exact radicals, complex roots, repeated roots, biquadratic and nested substitutions, shifted expressions, symbolic parameters, and rational equations with domain exclusions.

The records are split into `train` and held-out `evaluation` sets. All current records are original generated fixtures, not textbook excerpts; their provenance and license fields say so explicitly. No publisher-authored worked solution is claimed. The exact symbolic fixture tests use SymPy; no model weights are created or implied by this corpus.

See [docs/ADVANCED_QUADRATIC_CORPUS.md](docs/ADVANCED_QUADRATIC_CORPUS.md). Run the corpus checks with:

```sh
python -m unittest discover -s tests -p 'test_advanced_quadratics.py' -v
```
