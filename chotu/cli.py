"""CHOTU CLI - command line interface."""
import sys
import click
from pathlib import Path


def print_banner():
    click.echo(click.style("""
   ██████╗██╗  ██╗ ██████╗ ████████╗██╗   ██╗
  ██╔════╝██║  ██║██╔═══██╗╚══██╔══╝██║   ██║
  ██║     ███████║██║   ██║   ██║   ██║   ██║
  ██║     ██╔══██║██║   ██║   ██║   ██║   ██║
  ╚██████╗██║  ██║╚██████╔╝   ██║   ╚██████╔╝
   ╚═════╝╚═╝  ╚═╝ ╚═════╝    ╚═╝    ╚═════╝ 
  CHOTU — Local Autonomous AI Engineer v0.1.0
""", fg="cyan"))


@click.group()
@click.option("--verbose/--quiet", default=True, help="Verbose output")
@click.pass_context
def cli(ctx, verbose):
    """CHOTU — your local AI software engineer."""
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose


# ── ask ────────────────────────────────────────────────────────────────────────

@cli.command()
@click.argument("prompt", nargs=-1, required=True)
@click.option("--agent", "-a", default="coder",
              type=click.Choice(["coder", "planner", "debugger", "tester", "refactor"]),
              help="Which agent to use")
@click.option("--project", "-p", default=".", help="Project path for context")
@click.pass_context
def ask(ctx, prompt, agent, project):
    """Ask CHOTU to do something. Example: chotu ask add a login endpoint"""
    task = " ".join(prompt)
    verbose = ctx.obj.get("verbose", True)

    click.echo(click.style(f"\n  Agent: {agent}", fg="cyan"))
    click.echo(click.style(f"  Task:  {task}\n", fg="white"))

    # Get context
    context = ""
    try:
        from chotu.intelligence import CodeRetriever
        retriever = CodeRetriever()
        if retriever.store.count() > 0:
            context = retriever.build_context(task)
            if context:
                click.echo(click.style(f"  → Retrieved {len(context.split(chr(10)))} lines of context", fg="yellow"))
    except Exception:
        pass

    # Add memory context
    try:
        from chotu.memory import MemoryManager
        mem = MemoryManager()
        mem_ctx = mem.build_memory_context()
        if mem_ctx:
            context = (context + "\n\n" + mem_ctx).strip()
    except Exception:
        pass

    # Run agent
    from chotu.agents import CoderAgent, PlannerAgent, DebuggerAgent, TesterAgent, RefactorAgent
    agent_map = {
        "coder": CoderAgent,
        "planner": PlannerAgent,
        "debugger": DebuggerAgent,
        "tester": TesterAgent,
        "refactor": RefactorAgent,
    }

    AgentClass = agent_map[agent]
    a = AgentClass()

    click.echo(click.style("  Running...\n", fg="yellow"))
    result = a.run(task, context=context)

    click.echo(click.style("─" * 60, fg="bright_black"))
    click.echo(result)
    click.echo(click.style("─" * 60 + "\n", fg="bright_black"))

    # Store in memory
    try:
        from chotu.memory import MemoryManager
        mem = MemoryManager()
        task_id = mem.store_task(agent, task, result, project)
        click.echo(click.style(f"  Saved as task #{task_id}. Run 'chotu feedback {task_id} accept' to teach CHOTU.", fg="bright_black"))
    except Exception:
        pass


# ── plan ───────────────────────────────────────────────────────────────────────

@cli.command()
@click.argument("prompt", nargs=-1, required=True)
@click.option("--project", "-p", default=".", help="Project path")
def plan(prompt, project):
    """Break a task into a step-by-step plan. Example: chotu plan add user authentication"""
    task = " ".join(prompt)
    context = ""
    try:
        from chotu.intelligence import CodeRetriever
        r = CodeRetriever()
        context = r.build_context(task)
    except Exception:
        pass

    from chotu.agents import PlannerAgent
    click.echo(click.style(f"\n  Planning: {task}\n", fg="cyan"))
    planner = PlannerAgent()
    tasks = planner.plan(task, context=context)

    click.echo(click.style("  Subtasks:", fg="yellow", bold=True))
    for i, t in enumerate(tasks, 1):
        click.echo(f"    {click.style(str(i) + '.', fg='cyan')} {t}")
    click.echo()


# ── index ──────────────────────────────────────────────────────────────────────

@cli.command()
@click.argument("path", default=".")
@click.option("--force", "-f", is_flag=True, help="Force re-index all files")
def index(path, force):
    """Index a project directory for AI context. Example: chotu index ./myproject"""
    path = str(Path(path).resolve())
    if not Path(path).exists():
        click.echo(click.style(f"  Error: path does not exist: {path}", fg="red"))
        sys.exit(1)

    click.echo(click.style(f"\n  Indexing: {path}\n", fg="cyan"))

    from chotu.intelligence import ProjectIndexer
    indexer = ProjectIndexer()
    stats = indexer.index(path, force=force, verbose=True)

    click.echo(click.style(f"\n  ✓ Indexed {stats['files_indexed']} files, {stats['chunks_added']} new chunks", fg="green"))
    click.echo(click.style(f"  ✓ Total chunks in store: {stats['total_chunks']}", fg="green"))
    click.echo(click.style(f"  ✓ Time: {stats['elapsed_seconds']}s\n", fg="green"))


# ── debug ──────────────────────────────────────────────────────────────────────

@cli.command()
@click.argument("error", nargs=-1, required=False)
@click.option("--file", "-f", "error_file", default=None, help="File containing error output")
@click.option("--project", "-p", default=".", help="Project path")
def debug(error, error_file, project):
    """Analyze and fix an error. Example: chotu debug 'NameError: name x is not defined'"""
    if error_file:
        error_text = Path(error_file).read_text()
    elif error:
        error_text = " ".join(error)
    else:
        click.echo("Paste the error (Ctrl+D when done):")
        error_text = sys.stdin.read()

    context = ""
    try:
        from chotu.intelligence import CodeRetriever
        r = CodeRetriever()
        context = r.build_context(error_text)
    except Exception:
        pass

    click.echo(click.style("\n  Running Debugger Agent...\n", fg="yellow"))
    from chotu.agents import DebuggerAgent
    agent = DebuggerAgent()
    result = agent.debug(error_text, context=context, project_path=project)

    click.echo(click.style("─" * 60, fg="bright_black"))
    click.echo(result)
    click.echo(click.style("─" * 60 + "\n", fg="bright_black"))


# ── search ─────────────────────────────────────────────────────────────────────

@cli.command()
@click.argument("query", nargs=-1, required=True)
@click.option("--top", "-n", default=5, help="Number of results")
def search(query, top):
    """Search your indexed codebase. Example: chotu search authentication middleware"""
    q = " ".join(query)
    try:
        from chotu.intelligence import CodeRetriever
        r = CodeRetriever()
        if r.store.count() == 0:
            click.echo(click.style("  No indexed code. Run 'chotu index <path>' first.", fg="yellow"))
            return
        results = r.search(q, k=top)
        click.echo(click.style(f"\n  Top {len(results)} results for: {q}\n", fg="cyan"))
        for i, res in enumerate(results, 1):
            meta = res["metadata"]
            click.echo(click.style(f"  {i}. {meta.get('file', '?')} (line {meta.get('line_start', '?')})", fg="yellow"))
            preview = res["content"][:120].replace("\n", " ")
            click.echo(click.style(f"     {preview}...\n", fg="white"))
    except Exception as e:
        click.echo(click.style(f"  Error: {e}", fg="red"))


# ── status ─────────────────────────────────────────────────────────────────────

@cli.command()
def status():
    """Show CHOTU status and stats."""
    print_banner()
    from chotu.llm.client import OllamaClient
    client = OllamaClient()

    click.echo(click.style("  System Status", fg="cyan", bold=True))
    click.echo(click.style("  ─────────────", fg="bright_black"))

    ollama_ok = client.is_available()
    click.echo(f"  Ollama:  {click.style('● Running', fg='green') if ollama_ok else click.style('● Not running', fg='red')}")

    if ollama_ok:
        models = client.list_models()
        click.echo(f"  Models:  {', '.join(models[:4]) if models else 'none pulled'}")

    try:
        from chotu.intelligence import CodeRetriever
        r = CodeRetriever()
        chunks = r.store.count()
        click.echo(f"  Chunks:  {click.style(str(chunks), fg='cyan')} indexed")
    except ImportError:
        click.echo("  Chunks:  (chromadb not installed)")
    except Exception as e:
        click.echo(f"  Chunks:  (error connecting: {e})")

    try:
        from chotu.memory import MemoryManager
        mem = MemoryManager()
        stats = mem.stats()
        click.echo(f"  Memory:  {stats['tasks']} tasks, {stats['errors']} errors, {stats['preferences']} prefs")
    except Exception:
        pass

    click.echo()


# ── chat ───────────────────────────────────────────────────────────────────────

@cli.command()
def chat():
    """Start an interactive chat with CHOTU."""
    print_banner()
    click.echo(click.style("  Interactive Chat Mode", fg="cyan", bold=True))
    click.echo(click.style("  Type 'exit' or 'quit' to end.\n", fg="bright_black"))

    from chotu.llm.client import OllamaClient
    from chotu.config import get_config
    client = OllamaClient()
    cfg = get_config()
    history = []

    while True:
        try:
            prompt = click.prompt(click.style("  chotu", fg="green", bold=True))
            if prompt.lower() in ["exit", "quit"]:
                break
            
            click.echo(click.style("  Thinking...", fg="bright_black"), nl=False)
            # Build messages array for Ollama API
            messages = []
            for h in history[-5:]:
                messages.append({"role": "user", "content": h['user']})
                messages.append({"role": "assistant", "content": h['assistant']})
            messages.append({"role": "user", "content": prompt})

            response = ""
            # Using chat_model for conversation
            for chunk in client.chat_stream(messages, model=cfg.ollama.chat_model):
                if not response:
                    click.echo("\r" + " " * 20 + "\r", nl=False)
                click.echo(chunk, nl=False)
                response += chunk
            
            click.echo("\n")
            history.append({"user": prompt, "assistant": response})
            
        except (KeyboardInterrupt, EOFError):
            break

    click.echo(click.style("\n  Goodbye!", fg="cyan"))


# ── serve ──────────────────────────────────────────────────────────────────────

@cli.command()
@click.option("--host", default="127.0.0.1", help="Host")
@click.option("--port", "-p", default=8000, help="Port")
@click.option("--reload", is_flag=True, default=False, help="Auto-reload on code changes")
def serve(host, port, reload):
    """Start the CHOTU API server. Then open http://localhost:8000/dashboard"""
    click.echo(click.style(f"\n  Starting CHOTU server on http://{host}:{port}", fg="cyan"))
    click.echo(click.style(f"  Dashboard: http://localhost:{port}/dashboard\n", fg="yellow"))
    try:
        import uvicorn
        uvicorn.run("chotu.server:app", host=host, port=port, reload=reload)
    except ImportError:
        click.echo(click.style("  Error: uvicorn not installed. Run: pip install uvicorn", fg="red"))


# ── memory ─────────────────────────────────────────────────────────────────────

@cli.command()
@click.argument("action", type=click.Choice(["show", "clear", "set"]))
@click.argument("args", nargs=-1)
def memory(action, args):
    """Manage CHOTU memory. Actions: show, clear, set <key> <value>"""
    from chotu.memory import MemoryManager
    mem = MemoryManager()

    if action == "show":
        stats = mem.stats()
        click.echo(click.style(f"\n  Memory Stats:", fg="cyan", bold=True))
        click.echo(f"  Tasks:       {stats['tasks']}")
        click.echo(f"  Errors:      {stats['errors']}")
        click.echo(f"  Preferences: {stats['preferences']}")
        prefs = mem.all_preferences()
        if prefs:
            click.echo(click.style("\n  Preferences:", fg="yellow"))
            for k, v in prefs.items():
                click.echo(f"    {k}: {v}")
        tasks = mem.recent_tasks(5)
        if tasks:
            click.echo(click.style("\n  Recent tasks:", fg="yellow"))
            for t in tasks:
                click.echo(f"    [{t['task_type']}] {t['input'][:60]}...")
        click.echo()

    elif action == "clear":
        if click.confirm("  Clear all memory?"):
            mem.clear()
            click.echo(click.style("  Memory cleared.", fg="green"))

    elif action == "set":
        if len(args) < 2:
            click.echo(click.style("  Usage: CHOTU memory set <key> <value>", fg="red"))
            return
        mem.set_preference(args[0], " ".join(args[1:]))
        click.echo(click.style(f"  Preference set: {args[0]} = {' '.join(args[1:])}", fg="green"))


# ── feedback ───────────────────────────────────────────────────────────────────

@cli.command()
@click.argument("task_id", type=int)
@click.argument("verdict", type=click.Choice(["accept", "reject"]))
def feedback(task_id, verdict):
    """Give feedback on a task result. Example: chotu feedback 3 accept"""
    from chotu.memory import MemoryManager
    mem = MemoryManager()
    mem.mark_feedback(task_id, verdict == "accept")
    color = "green" if verdict == "accept" else "red"
    click.echo(click.style(f"  Task #{task_id} marked as {verdict}. CHOTU will learn from this.", fg=color))


# ── init ───────────────────────────────────────────────────────────────────────

@cli.command()
def init():
    """Initialize CHOTU config. Run this first."""
    from chotu.config import save_default_config
    save_default_config()
    click.echo(click.style("\n  CHOTU initialized!", fg="green"))
    click.echo("\n  Next steps:")
    click.echo(click.style("  1. Make sure Ollama is running: ", fg="white") + click.style("ollama serve", fg="cyan"))
    click.echo(click.style("  2. Pull a model: ", fg="white") + click.style("ollama pull dolphin3:8b", fg="cyan"))
    click.echo(click.style("  3. Index your project: ", fg="white") + click.style("chotu index /path/to/project", fg="cyan"))
    click.echo(click.style("  4. Ask CHOTU: ", fg="white") + click.style("chotu ask 'explain the main module'\n", fg="cyan"))


def main():
    cli(obj={})


if __name__ == "__main__":
    main()
