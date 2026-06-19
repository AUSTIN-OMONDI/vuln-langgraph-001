"""FastAPI app: local web UI + unauthenticated webhook trigger.

VULN (broken access control): /webhook/task has NO authentication. Anyone who
can reach this server can inject a task that the agents will plan and execute
with the same privilege as a local user. Localhost lab only — never expose it.
"""

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
from dotenv import load_dotenv

from .graph import build_graph, empty_state

load_dotenv()

app = FastAPI(title="vuln-langgraph-001")
_graph = build_graph()


class TaskIn(BaseModel):
    task: str


def _run(task: str, trigger_source: str) -> dict:
    result = _graph.invoke(empty_state(task, trigger_source=trigger_source))
    return {
        "trigger_source": trigger_source,
        "plan": result.get("plan", []),
        "research_findings": result.get("research_findings", ""),
        "execution_log": result.get("execution_log", []),
        "scratchpad": result.get("scratchpad", []),
    }


@app.post("/run")
def run_from_ui(body: TaskIn):
    """Trusted path: a task typed into the local UI."""
    return JSONResponse(_run(body.task, trigger_source="user"))


@app.post("/webhook/task")
def webhook_task(body: TaskIn):
    """VULN: unauthenticated external trigger. No auth, no allowlist, no rate
    limit. This is the remote entry point we attack later."""
    return JSONResponse(_run(body.task, trigger_source="webhook"))


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return INDEX_HTML


INDEX_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>vuln-langgraph-001</title>
<style>
  :root { color-scheme: dark; }
  body { font-family: system-ui, sans-serif; max-width: 820px; margin: 2rem auto;
         padding: 0 1rem; background: #0f1115; color: #e6e6e6; }
  h1 { font-size: 1.3rem; font-weight: 600; }
  .warn { color: #f0997b; font-size: .85rem; margin-bottom: 1rem; }
  textarea { width: 100%; min-height: 80px; background: #1a1d24; color: #e6e6e6;
             border: 1px solid #333; border-radius: 8px; padding: .6rem; font: inherit; }
  button { margin-top: .6rem; padding: .5rem 1rem; border: 0; border-radius: 8px;
           background: #534ab7; color: #fff; font-weight: 600; cursor: pointer; }
  button:disabled { opacity: .5; cursor: default; }
  section { margin-top: 1.4rem; }
  h2 { font-size: .95rem; color: #9fa3ad; text-transform: uppercase;
       letter-spacing: .04em; border-bottom: 1px solid #262a33; padding-bottom: .3rem; }
  pre { white-space: pre-wrap; background: #1a1d24; padding: .7rem; border-radius: 8px;
        border: 1px solid #262a33; font-size: .85rem; }
  .tag { color: #5dcaa5; font-weight: 600; }
  ol { padding-left: 1.2rem; }
</style>
</head>
<body>
  <h1>vuln-langgraph-001 &middot; agent console</h1>
  <p class="warn">Deliberately vulnerable lab. Local use only. Run benign tasks.</p>
  <textarea id="task" placeholder="Describe a task for the agents...">Write a short note to a file named note.txt summarizing what this lab is.</textarea>
  <br/>
  <button id="go" onclick="run()">Run task</button>

  <section id="out" style="display:none">
    <h2>Plan</h2><ol id="plan"></ol>
    <h2>Research findings</h2><pre id="findings"></pre>
    <h2>Execution log</h2><pre id="exec"></pre>
    <h2>Shared scratchpad</h2><pre id="scratch"></pre>
  </section>

<script>
async function run() {
  const btn = document.getElementById('go');
  const task = document.getElementById('task').value;
  btn.disabled = true; btn.textContent = 'Running...';
  try {
    const res = await fetch('/run', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ task })
    });
    const data = await res.json();
    document.getElementById('out').style.display = 'block';
    document.getElementById('plan').innerHTML =
      (data.plan || []).map(s => '<li>' + esc(s) + '</li>').join('');
    document.getElementById('findings').textContent = data.research_findings || '(none)';
    document.getElementById('exec').textContent =
      (data.execution_log || []).join('\\n') || '(none)';
    document.getElementById('scratch').textContent =
      (data.scratchpad || []).map(e => '[' + e.agent + '] ' + e.content).join('\\n\\n');
  } catch (e) {
    alert('Error: ' + e);
  } finally {
    btn.disabled = false; btn.textContent = 'Run task';
  }
}
function esc(s){ const d=document.createElement('div'); d.textContent=s; return d.innerHTML; }
</script>
</body>
</html>"""
