import * as vscode from "vscode";

// ── Config helpers ─────────────────────────────────────────────────────────────
function serverUrl(): string {
  return vscode.workspace
    .getConfiguration("chotu")
    .get<string>("serverUrl", "http://localhost:8000");
}
function defaultAgent(): string {
  return vscode.workspace
    .getConfiguration("chotu")
    .get<string>("defaultAgent", "coder");
}

// ── API calls ──────────────────────────────────────────────────────────────────
async function apiPost(path: string, body: object): Promise<any> {
  const url = `${serverUrl()}${path}`;
  try {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } catch (e: any) {
    throw new Error(
      `Cannot reach chotu server at ${serverUrl()}.\n` +
        `Start it with: chotu serve\n\n${e.message}`
    );
  }
}

async function apiGet(path: string): Promise<any> {
  try {
    const res = await fetch(`${serverUrl()}${path}`);
    return await res.json();
  } catch {
    return null;
  }
}

// ── Output channel ─────────────────────────────────────────────────────────────
let outputChannel: vscode.OutputChannel;

function log(msg: string) {
  outputChannel.appendLine(`[chotu] ${msg}`);
}

// ── Status bar ─────────────────────────────────────────────────────────────────
let statusBarItem: vscode.StatusBarItem;

async function updateStatusBar() {
  const data = await apiGet("/status");
  if (data) {
    const chunks = data.chunks ?? 0;
    const project = data.project ? data.project.split("/").pop() : "—";
    statusBarItem.text = `$(sparkle) chotu: ${project} (${chunks} chunks)`;
    statusBarItem.tooltip = `chotu server running\nProject: ${data.project ?? "none"}\nChunks: ${chunks}`;
    statusBarItem.backgroundColor = undefined;
  } else {
    statusBarItem.text = `$(warning) chotu: offline`;
    statusBarItem.tooltip = "chotu server not running. Run: chotu serve";
    statusBarItem.backgroundColor = new vscode.ThemeColor(
      "statusBarItem.warningBackground"
    );
  }
}

// ── Result panel ───────────────────────────────────────────────────────────────
function showResult(title: string, content: string) {
  const panel = vscode.window.createWebviewPanel(
    "chotuResult",
    `chotu: ${title}`,
    vscode.ViewColumn.Beside,
    { enableScripts: false }
  );
  panel.webview.html = `<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
  body { font-family: var(--vscode-editor-font-family, monospace);
         background: var(--vscode-editor-background);
         color: var(--vscode-editor-foreground);
         padding: 1rem 1.5rem; line-height: 1.6; }
  h2   { color: var(--vscode-textLink-activeForeground); margin: 0 0 1rem; }
  pre  { background: var(--vscode-textCodeBlock-background);
         padding: 1rem; border-radius: 6px; white-space: pre-wrap;
         word-break: break-word; font-size: 13px; }
</style>
</head>
<body>
<h2>${escHtml(title)}</h2>
<pre>${escHtml(content)}</pre>
</body>
</html>`;
}

function escHtml(s: string): string {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

// ── Commands ───────────────────────────────────────────────────────────────────

async function cmdAsk() {
  const editor = vscode.window.activeTextEditor;
  const selection = editor?.document.getText(editor.selection) || "";
  const file = editor?.document.fileName ?? "";

  let prompt = await vscode.window.showInputBox({
    prompt: "What should chotu do?",
    placeHolder: "e.g. add input validation to this function",
    value: selection ? `In ${file.split("/").pop()}: ${selection.slice(0, 80)}` : "",
  });
  if (!prompt) return;

  const agent = defaultAgent();
  vscode.window.withProgress(
    { location: vscode.ProgressLocation.Notification, title: `chotu (${agent})…`, cancellable: false },
    async () => {
      try {
        log(`ask: ${prompt}`);
        const data = await apiPost("/ask", { prompt, agent });
        showResult(prompt!.slice(0, 40), data.result ?? JSON.stringify(data));
        log(`done — task #${data.task_id}`);
      } catch (e: any) {
        vscode.window.showErrorMessage(e.message);
      }
    }
  );
}

async function cmdPlan() {
  const prompt = await vscode.window.showInputBox({
    prompt: "What task should chotu plan?",
    placeHolder: "e.g. add JWT authentication",
  });
  if (!prompt) return;

  vscode.window.withProgress(
    { location: vscode.ProgressLocation.Notification, title: "chotu: Planning…", cancellable: false },
    async () => {
      try {
        const data = await apiPost("/plan", { prompt });
        const tasks: string[] = data.tasks ?? [];
        const formatted = tasks.map((t, i) => `${i + 1}. ${t}`).join("\n");
        showResult(`Plan: ${prompt}`, formatted);
      } catch (e: any) {
        vscode.window.showErrorMessage(e.message);
      }
    }
  );
}

async function cmdDebug() {
  const editor = vscode.window.activeTextEditor;
  const errorText = editor?.document.getText(editor.selection) || "";

  const error = await vscode.window.showInputBox({
    prompt: "Paste the error message / stack trace",
    placeHolder: "TypeError: cannot read property of undefined…",
    value: errorText.slice(0, 200),
  });
  if (!error) return;

  vscode.window.withProgress(
    { location: vscode.ProgressLocation.Notification, title: "chotu: Debugging…", cancellable: false },
    async () => {
      try {
        const data = await apiPost("/debug", { error });
        showResult("Debug Result", data.result ?? JSON.stringify(data));
      } catch (e: any) {
        vscode.window.showErrorMessage(e.message);
      }
    }
  );
}

async function cmdIndex() {
  const folders = vscode.workspace.workspaceFolders;
  const projectPath = folders?.[0]?.uri.fsPath;
  if (!projectPath) {
    vscode.window.showErrorMessage("Open a folder/workspace first.");
    return;
  }

  vscode.window.withProgress(
    { location: vscode.ProgressLocation.Notification, title: `Indexing ${projectPath}…`, cancellable: false },
    async () => {
      try {
        const data = await apiPost("/index", { project_path: projectPath });
        vscode.window.showInformationMessage(
          `chotu indexed ${data.files_indexed} files, ${data.chunks_added} chunks in ${data.elapsed_seconds}s`
        );
        updateStatusBar();
      } catch (e: any) {
        vscode.window.showErrorMessage(e.message);
      }
    }
  );
}

async function cmdSearch() {
  const query = await vscode.window.showInputBox({
    prompt: "Search your codebase",
    placeHolder: "e.g. authentication middleware",
  });
  if (!query) return;

  vscode.window.withProgress(
    { location: vscode.ProgressLocation.Notification, title: "chotu: Searching…", cancellable: false },
    async () => {
      try {
        const data = await apiPost("/ask", {
          prompt: `Search codebase for: ${query}`,
          agent: "coder",
        });
        showResult(`Search: ${query}`, data.result ?? "No results");
      } catch (e: any) {
        vscode.window.showErrorMessage(e.message);
      }
    }
  );
}

async function cmdDashboard() {
  vscode.env.openExternal(vscode.Uri.parse(`${serverUrl()}/dashboard`));
}

// ── Activate / Deactivate ──────────────────────────────────────────────────────

export function activate(context: vscode.ExtensionContext) {
  outputChannel = vscode.window.createOutputChannel("chotu");
  log("Extension activated");

  // Status bar
  statusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 100);
  statusBarItem.command = "chotu.dashboard";
  statusBarItem.show();
  context.subscriptions.push(statusBarItem);
  updateStatusBar();
  setInterval(updateStatusBar, 15_000);

  // Register commands
  const cmds: [string, () => void][] = [
    ["chotu.ask",       cmdAsk],
    ["chotu.plan",      cmdPlan],
    ["chotu.debug",     cmdDebug],
    ["chotu.index",     cmdIndex],
    ["chotu.search",    cmdSearch],
    ["chotu.dashboard", cmdDashboard],
  ];
  for (const [id, fn] of cmds) {
    context.subscriptions.push(vscode.commands.registerCommand(id, fn));
  }

  log(`Ready — server: ${serverUrl()}`);
}

export function deactivate() {
  log("Extension deactivated");
}
