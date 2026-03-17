"""CHOTU FastAPI server with WebSocket agent log streaming."""
import asyncio
import json
import time
from typing import Optional
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from chotu.config import get_config, load_config
from chotu.llm.client import OllamaClient
from chotu.agents import PlannerAgent, CoderAgent, DebuggerAgent, TesterAgent, RefactorAgent
from chotu.intelligence import ProjectIndexer, CodeRetriever, DependencyGraph
from chotu.memory import MemoryManager

app = FastAPI(title="CHOTU API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Globals ───────────────────────────────────────────────────────────────────
_memory = MemoryManager()
_retriever = CodeRetriever()
_graph = DependencyGraph()
_active_project: Optional[str] = None
_ws_clients: list[WebSocket] = []
_agent_logs: list[dict] = []


async def broadcast(event: str, data: dict):
    msg = json.dumps({"event": event, "data": data, "ts": time.time()})
    _agent_logs.append(json.loads(msg))
    if len(_agent_logs) > 200:
        _agent_logs.pop(0)
    dead = []
    for ws in _ws_clients:
        try:
            await ws.send_text(msg)
        except Exception:
            dead.append(ws)
    for ws in dead:
        _ws_clients.remove(ws)


# ── Models ────────────────────────────────────────────────────────────────────

class AskRequest(BaseModel):
    prompt: str
    project_path: Optional[str] = None
    agent: str = "coder"

class IndexRequest(BaseModel):
    project_path: str
    force: bool = False

class DebugRequest(BaseModel):
    error: str
    project_path: Optional[str] = None

class FeedbackRequest(BaseModel):
    task_id: int
    accepted: bool

class PreferenceRequest(BaseModel):
    key: str
    value: str


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    return {"status": "ok", "version": "0.1.0", "project": _active_project}


@app.get("/health")
async def health():
    client = OllamaClient()
    return {
        "ollama": client.is_available(),
        "models": client.list_models(),
        "indexed_chunks": _retriever.store.count(),
        "project": _active_project,
    }


@app.post("/index")
async def index_project(req: IndexRequest):
    global _active_project, _graph
    project = req.project_path

    if not Path(project).exists():
        raise HTTPException(400, f"Path does not exist: {project}")

    await broadcast("index_start", {"path": project})

    indexer = ProjectIndexer()
    stats = await asyncio.get_event_loop().run_in_executor(
        None, lambda: indexer.index(project, force=req.force, verbose=False)
    )

    _active_project = project
    _graph = DependencyGraph()
    await asyncio.get_event_loop().run_in_executor(None, lambda: _graph.build(project))

    await broadcast("index_complete", stats)
    return {"success": True, **stats}


@app.post("/ask")
async def ask(req: AskRequest):
    project = req.project_path or _active_project
    context = _retriever.build_context(req.prompt) if _retriever.store.count() > 0 else ""
    mem_ctx = _memory.build_memory_context()
    full_context = "\n\n".join(filter(None, [context, mem_ctx]))

    await broadcast("agent_start", {"agent": req.agent, "task": req.prompt[:100]})

    agent_map = {
        "coder": CoderAgent,
        "debugger": DebuggerAgent,
        "tester": TesterAgent,
        "refactor": RefactorAgent,
        "planner": PlannerAgent,
    }
    AgentClass = agent_map.get(req.agent, CoderAgent)

    def _run():
        agent = AgentClass()
        return agent.run(req.prompt, context=full_context)

    result = await asyncio.get_event_loop().run_in_executor(None, _run)

    task_id = _memory.store_task(req.agent, req.prompt, result, project or "")
    await broadcast("agent_complete", {"agent": req.agent, "task_id": task_id})

    return {"result": result, "task_id": task_id, "context_chunks": len(context.split("---"))}


@app.post("/plan")
async def plan(req: AskRequest):
    context = _retriever.build_context(req.prompt) if _retriever.store.count() > 0 else ""
    planner = PlannerAgent()
    tasks = planner.plan(req.prompt, context=context)
    await broadcast("plan_created", {"tasks": tasks})
    return {"tasks": tasks}


@app.post("/debug")
async def debug(req: DebugRequest):
    project = req.project_path or _active_project
    context = _retriever.build_context(req.error) if _retriever.store.count() > 0 else ""
    similar = _memory.similar_errors(req.error)

    await broadcast("agent_start", {"agent": "debugger", "task": req.error[:100]})

    def _run():
        agent = DebuggerAgent()
        return agent.debug(req.error, context=context, project_path=project or ".")

    result = await asyncio.get_event_loop().run_in_executor(None, _run)
    _memory.store_error(req.error, result, True, project or "")
    task_id = _memory.store_task("debug", req.error, result, project or "")

    await broadcast("agent_complete", {"agent": "debugger", "task_id": task_id})
    return {"result": result, "task_id": task_id, "similar_past_errors": len(similar)}


@app.post("/feedback")
async def feedback(req: FeedbackRequest):
    _memory.mark_feedback(req.task_id, req.accepted)
    return {"ok": True}


@app.get("/memory")
async def get_memory():
    return {
        "stats": _memory.stats(),
        "recent_tasks": _memory.recent_tasks(limit=20),
        "preferences": _memory.all_preferences(),
    }


@app.post("/preference")
async def set_preference(req: PreferenceRequest):
    _memory.set_preference(req.key, req.value)
    return {"ok": True}


@app.get("/graph")
async def get_graph():
    return _graph.to_dict()


@app.get("/logs")
async def get_logs():
    return {"logs": _agent_logs[-50:]}


@app.get("/status")
async def status():
    return {
        "project": _active_project,
        "chunks": _retriever.store.count(),
        "memory": _memory.stats(),
    }


# ── WebSocket ─────────────────────────────────────────────────────────────────

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    _ws_clients.append(ws)
    try:
        # Send recent logs on connect
        for log in _agent_logs[-20:]:
            await ws.send_text(json.dumps(log))
        while True:
            await ws.receive_text()  # keep alive
    except WebSocketDisconnect:
        if ws in _ws_clients:
            _ws_clients.remove(ws)


# ── Dashboard ─────────────────────────────────────────────────────────────────

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>CHOTU Dashboard</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: system-ui, sans-serif; background: #0f172a; color: #e2e8f0; min-height: 100vh; }
  header { background: #1e293b; border-bottom: 1px solid #334155; padding: 1rem 2rem;
           display: flex; align-items: center; gap: 1rem; }
  header h1 { font-size: 1.25rem; font-weight: 700; color: #38bdf8; }
  .badge { background: #334155; color: #94a3b8; font-size: 0.75rem; padding: 2px 8px; border-radius: 999px; }
  .badge.green { background: #14532d; color: #4ade80; }
  .layout { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; padding: 1.5rem; }
  .card { background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 1rem; }
  .card h2 { font-size: 0.875rem; font-weight: 600; color: #94a3b8; text-transform: uppercase;
             letter-spacing: 0.05em; margin-bottom: 0.75rem; }
  .stat-row { display: flex; gap: 1rem; margin-bottom: 1rem; }
  .stat { background: #0f172a; border-radius: 8px; padding: 0.75rem 1rem; flex: 1; text-align: center; }
  .stat .val { font-size: 1.5rem; font-weight: 700; color: #38bdf8; }
  .stat .lbl { font-size: 0.75rem; color: #64748b; margin-top: 2px; }
  #log { height: 320px; overflow-y: auto; font-size: 0.8rem; font-family: monospace;
         background: #0f172a; border-radius: 8px; padding: 0.75rem; }
  .log-entry { padding: 3px 0; border-bottom: 1px solid #1e293b; color: #94a3b8; }
  .log-entry .ev { color: #38bdf8; font-weight: 600; }
  #ask-input { width: 100%; background: #0f172a; border: 1px solid #334155; border-radius: 8px;
               color: #e2e8f0; padding: 0.5rem 0.75rem; font-size: 0.875rem; margin-bottom: 0.5rem; }
  #ask-input:focus { outline: none; border-color: #38bdf8; }
  .btn { background: #0ea5e9; color: white; border: none; border-radius: 6px; padding: 0.4rem 1rem;
         cursor: pointer; font-size: 0.875rem; font-weight: 600; }
  .btn:hover { background: #0284c7; }
  .btn.sm { padding: 0.25rem 0.6rem; font-size: 0.75rem; margin-left: 0.5rem; }
  #result { margin-top: 0.75rem; background: #0f172a; border-radius: 8px; padding: 0.75rem;
            font-size: 0.85rem; white-space: pre-wrap; max-height: 200px; overflow-y: auto;
            color: #94a3b8; display: none; }
  .task-item { padding: 4px 0; border-bottom: 1px solid #1e293b; font-size: 0.8rem; }
  .task-type { color: #38bdf8; font-weight: 600; font-size: 0.7rem; }
  select { background: #0f172a; border: 1px solid #334155; color: #e2e8f0;
           border-radius: 6px; padding: 0.4rem; font-size: 0.875rem; margin-bottom: 0.5rem; }
  #dot { width: 8px; height: 8px; border-radius: 50%; background: #ef4444; display: inline-block; margin-right: 4px; }
  #dot.on { background: #4ade80; }
  #index-path { width: 100%; background: #0f172a; border: 1px solid #334155; border-radius: 8px;
                color: #e2e8f0; padding: 0.5rem 0.75rem; font-size: 0.875rem; margin-bottom: 0.5rem; }
</style>
</head>
<body>
<header>
  <h1>⚡ CHOTU</h1>
  <span class="badge" id="project-badge">No project</span>
  <span class="badge" id="chunks-badge">0 chunks</span>
  <span style="margin-left:auto;font-size:0.8rem;color:#64748b">
    <span id="dot"></span><span id="ws-status">Connecting...</span>
  </span>
</header>

<div class="layout">
  <!-- Stats -->
  <div class="card" style="grid-column: span 2;">
    <div class="stat-row">
      <div class="stat"><div class="val" id="s-chunks">0</div><div class="lbl">Chunks indexed</div></div>
      <div class="stat"><div class="val" id="s-tasks">0</div><div class="lbl">Tasks run</div></div>
      <div class="stat"><div class="val" id="s-errors">0</div><div class="lbl">Errors fixed</div></div>
      <div class="stat"><div class="val" id="s-prefs">0</div><div class="lbl">Preferences</div></div>
    </div>
  </div>

  <!-- Ask Agent -->
  <div class="card">
    <h2>Ask CHOTU</h2>
    <select id="agent-select">
      <option value="coder">Coder Agent</option>
      <option value="planner">Planner Agent</option>
      <option value="debugger">Debugger Agent</option>
      <option value="tester">Tester Agent</option>
      <option value="refactor">Refactor Agent</option>
    </select>
    <input id="ask-input" placeholder="e.g. Add a /health endpoint to app.py" />
    <button class="btn" onclick="askAgent()">Run Agent</button>
    <div id="result"></div>
  </div>

  <!-- Index -->
  <div class="card">
    <h2>Index Project</h2>
    <input id="index-path" placeholder="/path/to/your/project" />
    <button class="btn" onclick="indexProject()">Index</button>
    <button class="btn" style="background:#475569;" onclick="indexProject(true)">Force Re-index</button>
    <div id="index-result" style="margin-top:0.75rem;font-size:0.8rem;color:#94a3b8;"></div>
  </div>

  <!-- Agent Logs -->
  <div class="card" style="grid-column: span 2;">
    <h2>Live Agent Logs <button class="btn sm" onclick="clearLogs()">Clear</button></h2>
    <div id="log"><div style="color:#475569">Waiting for events...</div></div>
  </div>

  <!-- Recent Tasks -->
  <div class="card">
    <h2>Recent Tasks</h2>
    <div id="tasks" style="max-height:250px;overflow-y:auto;"></div>
  </div>

  <!-- Preferences -->
  <div class="card">
    <h2>Memory & Preferences</h2>
    <div id="prefs" style="max-height:200px;overflow-y:auto;font-size:0.8rem;color:#94a3b8;"></div>
    <button class="btn" style="background:#dc2626;margin-top:0.5rem;font-size:0.75rem;"
            onclick="if(confirm('Clear all memory?'))clearMemory()">Clear Memory</button>
  </div>
</div>

<script>
const API = '';
let ws;

function connect() {
  ws = new WebSocket(`ws://${location.host}/ws`);
  ws.onopen = () => { setWS(true); };
  ws.onclose = () => { setWS(false); setTimeout(connect, 3000); };
  ws.onmessage = e => {
    const msg = JSON.parse(e.data);
    addLog(msg);
  };
}

function setWS(on) {
  document.getElementById('dot').className = on ? 'on' : '';
  document.getElementById('ws-status').textContent = on ? 'Connected' : 'Reconnecting...';
}

function addLog(msg) {
  const log = document.getElementById('log');
  const d = document.createElement('div');
  d.className = 'log-entry';
  const t = new Date(msg.ts * 1000).toLocaleTimeString();
  const data = JSON.stringify(msg.data).slice(0, 80);
  d.innerHTML = `<span style="color:#475569">${t}</span> <span class="ev">${msg.event}</span> ${data}`;
  log.appendChild(d);
  log.scrollTop = log.scrollHeight;
  // Keep only last 100
  while (log.children.length > 100) log.removeChild(log.firstChild);
}

function clearLogs() {
  document.getElementById('log').innerHTML = '';
}

async function askAgent() {
  const prompt = document.getElementById('ask-input').value.trim();
  if (!prompt) return;
  const agent = document.getElementById('agent-select').value;
  const res = document.getElementById('result');
  res.style.display = 'block';
  res.textContent = 'Running...';
  try {
    const r = await fetch('/ask', {method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({prompt, agent})});
    const data = await r.json();
    res.textContent = data.result || JSON.stringify(data);
  } catch(e) {
    res.textContent = 'Error: ' + e.message;
  }
  loadStatus();
}

async function indexProject(force=false) {
  const path = document.getElementById('index-path').value.trim();
  if (!path) return;
  document.getElementById('index-result').textContent = 'Indexing...';
  try {
    const r = await fetch('/index', {method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({project_path: path, force})});
    const data = await r.json();
    document.getElementById('index-result').textContent =
      `Done! ${data.files_indexed} files, ${data.chunks_added} chunks in ${data.elapsed_seconds}s`;
  } catch(e) {
    document.getElementById('index-result').textContent = 'Error: ' + e.message;
  }
  loadStatus();
}

async function loadStatus() {
  try {
    const r = await fetch('/memory');
    const data = await r.json();
    document.getElementById('s-tasks').textContent = data.stats.tasks;
    document.getElementById('s-errors').textContent = data.stats.errors;
    document.getElementById('s-prefs').textContent = data.stats.preferences;
    const tasks = document.getElementById('tasks');
    tasks.innerHTML = data.recent_tasks.map(t =>
      `<div class="task-item"><span class="task-type">${t.task_type}</span> ${(t.input||'').slice(0,60)}</div>`
    ).join('');
    const prefs = document.getElementById('prefs');
    const p = data.preferences;
    prefs.innerHTML = Object.keys(p).length
      ? Object.entries(p).map(([k,v]) => `<div style="padding:3px 0;border-bottom:1px solid #1e293b"><b style="color:#38bdf8">${k}</b>: ${v}</div>`).join('')
      : '<div style="color:#475569">No preferences learned yet.</div>';
  } catch(e) {}

  try {
    const r = await fetch('/status');
    const data = await r.json();
    document.getElementById('s-chunks').textContent = data.chunks || 0;
    document.getElementById('chunks-badge').textContent = (data.chunks || 0) + ' chunks';
    document.getElementById('project-badge').textContent = data.project
      ? data.project.split('/').pop() : 'No project';
  } catch(e) {}
}

async function clearMemory() {
  await fetch('/memory', {method:'DELETE'}).catch(() => {});
  loadStatus();
}

connect();
loadStatus();
setInterval(loadStatus, 10000);
</script>
</body>
</html>"""

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    return DASHBOARD_HTML


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=False)
