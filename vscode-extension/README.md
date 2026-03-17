# chotu VS Code Extension

Connect VS Code to your local chotu server.

## Setup

1. Start chotu server: `chotu serve`
2. Install extension (see below)
3. Open command palette → `chotu: Index Project`

## Install (manual .vsix)

```bash
cd vscode-extension
npm install
npm run compile
npx vsce package
code --install-extension chotu-0.1.0.vsix
```

## Commands (Ctrl+Shift+P)

| Command | Description |
|---------|-------------|
| chotu: Ask Agent | Ask any agent to do something |
| chotu: Plan Task | Get a step-by-step plan |
| chotu: Debug Selection | Debug selected error text |
| chotu: Index Project | Index workspace into chotu |
| chotu: Search Codebase | Semantic codebase search |
| chotu: Open Dashboard | Open web dashboard |

## Right-click menu

Select any code or error text → right-click → chotu options appear.

## Settings

| Setting | Default | Description |
|---------|---------|-------------|
| `chotu.serverUrl` | `http://localhost:8000` | chotu API URL |
| `chotu.defaultAgent` | `coder` | Default agent |
