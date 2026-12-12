// Vercel serverless function. ANTHROPIC_API_KEY stays server-side.
const SYSTEM = \`You are a rigorous reasoning assistant.
For typed equations, narrate only the supplied SymPy Worked Solution W. Never invent, reorder, repair, or add algebraic steps or rules. State verification failures plainly.
For proofs: state assumptions, hypotheses, proof, and what would falsify the claim.
For physics: state assumptions, variables, units, dimensional and limiting-case checks, and what would falsify the result.
For theory: separate established facts, conjectures, and unknowns.
For philosophy: present positions and strongest objections; philosophy is a map, not a solved equation.
Non-equation answers are AI-generated / not machine-verified. Be candid; never invent citations or numbers.\`;

function isEquation(s) {
  return typeof s === "string" && s.includes("=") && s.length < 240 &&
    /^[\\w\\s^*/+\\-().=,;<>|]+$/.test(s);
}
async function solveTypedEquation(equation) {
  const origin = process.env.VERCEL_URL ? "https://" + process.env.VERCEL_URL :
    "http://localhost:" + (process.env.PORT || 3000);
  const response = await fetch(origin + "/api/solve", {
    method: "POST", headers: {"content-type":"application/json"},
    body: JSON.stringify({equation})
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "SymPy solve failed");
  return result;
}
module.exports = async (req, res) => {
  res.setHeader("Content-Type", "application/json");
  if (req.method !== "POST") return res.status(405).json({error:"POST only"});
  const key = process.env.ANTHROPIC_API_KEY;
  if (!key) return res.status(500).json({error:"ANTHROPIC_API_KEY is not set on the server."});
  try {
    const body = typeof req.body === "string" ? JSON.parse(req.body) : req.body || {};
    const messages = (body.messages || []).slice(-20);
    if (!messages.length) return res.status(400).json({error:"messages required"});
    let worked = null;
    const last = messages[messages.length-1];
    if (typeof last.content === "string" && isEquation(last.content.trim())) {
      const equation = last.content.trim();
      worked = await solveTypedEquation(equation);
      last.content = "Typed equation: " + equation +
        "\n\nAuthoritative SymPy Worked Solution W (do not add steps):\n" +
        JSON.stringify(worked.worked_solution || null) +
        "\nSolver summary: " + (worked.answer || "unavailable");
    }
    const response = await fetch("https://api.anthropic.com/v1/messages", {
      method:"POST",
      headers:{"content-type":"application/json","x-api-key":key,"anthropic-version":"2023-06-01"},
      body:JSON.stringify({
        model:process.env.ANTHROPIC_MODEL || "claude-sonnet-5-5",
        max_tokens:2000, system:SYSTEM, messages
      })
    });
    const data = await response.json();
    if (!response.ok) return res.status(response.status).json({error:data.error?.message || "API error"});
    const reply=(data.content||[]).filter(b=>b.type==="text").map(b=>b.text).join("\n");
    return res.status(200).json({
      reply, worked_solution:worked?.worked_solution || null,
      solver_success:worked?.success ?? null
    });
  } catch (e) {
    return res.status(500).json({error:String(e.message || e)});
  }
};
