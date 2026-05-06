# Agent Flow

A visual editor for MCP workflows. Drag tools from a registry onto a canvas, connect them as a DAG, run the graph against your own upstream MCP servers, and watch per-node output stream in. When the pipeline does what you want, export it as `docker-compose.yml` plus a per-server `mcp.json`.

I built this because every MCP demo I'd seen was either a single server in isolation or a hand-written agent loop. There's no in-between for "I want to chain four servers and see if the data shapes line up before I write any code." This is the in-between.

## Quickstart

```bash
cp .env.example .env
docker compose up --build
```

- `http://localhost:5173` — the canvas
- `http://localhost:8000/api/registry` — the catalog the sidebar reads from
- `http://localhost:8000/health` — liveness

The canvas talks to the backend over `/api/*` (Vite proxies in dev, same origin in prod). The backend forwards `tools/call` JSON-RPC to whatever upstream URL each node points at. **You bring the upstream MCP servers** — Agent Flow doesn't run them for you. The exported compose bundle is a starting point for that side.

## What it does

| Feature | Where |
|---|---|
| Drag tools from a registry of 10 MCP servers onto the canvas | `web/src/components/Sidebar.tsx` |
| Connect nodes with React Flow handles, drop to add, edge to wire | `web/src/App.tsx` |
| Validate the graph (cycles, dup ids, unknown servers) before running | `backend/app/schema.py` |
| Topological execution, prior node's output piped as `input` arg | `backend/app/runner.py` |
| Live SSE stream: `node.start`, `node.done`, `run.done` per step | `backend/app/api_run.py` |
| Export to `docker-compose.yml` + per-server `mcp.json` config | `backend/app/exporter.py` |
| Five bundled templates (web research, SQL → Slack, GitHub triage, etc.) | `templates/` |

## Architecture

```
browser ─▶ FastAPI ─▶ upstream MCP servers (you run these)
   │           │
   │           ├─ /api/registry   (10 hardcoded servers + their tools)
   │           ├─ /api/templates  (5 bundled workflows)
   │           ├─ /api/run        (POST workflow, SSE per-node events)
   │           └─ /api/export     (POST workflow, returns compose + configs)
   │
   └─ React Flow canvas, sidebar, run drawer, export modal
```

The execution engine does a Kahn's-algorithm topological sort, then for each node forwards a `tools/call` request via httpx. The previous node's `result.content[0].text` (when the response is a single text block) is fed into the next node's `arguments` as the `input` key. No fancy variable substitution, no DAG-level state, no retries. Want one of those? It belongs in your upstream server, not here.

SSE is done over POST because EventSource only does GET, so the frontend uses `fetch` with a manual SSE parser over `ReadableStream` and an `AbortController` for cancellation. See `web/src/api/client.ts`.

## Local dev

Backend:

```bash
python -m venv .venv && .venv\Scripts\activate    # source .venv/bin/activate on macOS/Linux
pip install -e ".[dev]"
pytest
uvicorn backend.app.main:app --reload
```

Frontend:

```bash
cd web
npm install
npm run dev      # vite at http://localhost:5173
npm test         # vitest, jsdom
npm run build
```

40 tests total: 32 backend (schema validation, runner, SSE streaming, exporter, templates, registry), 8 frontend (canvas node rendering, run drawer formatting, export modal). Backend uses `pytest-httpx` to mock upstream MCP servers; frontend uses Testing Library + jsdom.

## The workflow JSON

Every workflow is a typed graph:

```json
{
  "id": "research",
  "name": "Web research",
  "nodes": [
    {
      "id": "search",
      "type": "mcp_tool",
      "position": { "x": 80, "y": 80 },
      "data": {
        "server_id": "brave-search",
        "upstream_url": "http://brave-search:8085/mcp",
        "tool_name": "web_search",
        "arguments": { "query": "MCP protocol", "count": 3 }
      }
    }
  ],
  "edges": [{ "id": "e1", "source": "search", "target": "fetch" }]
}
```

The validator rejects cycles, self-loops, duplicate node ids, and edges pointing at unknown nodes. Saved workflows can be reloaded by GET'ing `/api/templates/{id}` or by pasting JSON.

## Configuration

All settings via `AGENTFLOW_*` env vars (see `.env.example`).

| Var | Default | Notes |
|---|---|---|
| `AGENTFLOW_HOST` | `0.0.0.0` | Backend bind address |
| `AGENTFLOW_PORT` | `8000` | Backend port |
| `AGENTFLOW_NODE_TIMEOUT` | `30` | Per-node httpx timeout, seconds |
| `AGENTFLOW_CORS_ORIGINS` | `http://localhost:5173` | Comma-separated |
| `AGENTFLOW_LOG_LEVEL` | `INFO` | Standard log level |

## Limitations

- HTTP/SSE MCP transport only. No stdio (different problem; would need subprocess management this app deliberately avoids).
- Output piping is one shape: `result.content[0].text` → `arguments.input`. Multi-output, branching, or structured-shape mapping isn't there. The canvas can express a DAG but the runner walks it linearly per node.
- The registry is hardcoded JSON, not user-editable. Adding a server means a PR. Intentional for this scope: the goal is "compose the well-known servers," not "build a server marketplace."
- No auth on the backend. It assumes you're running it on localhost. If you put it on the open internet, put something in front of it.
- The exporter emits a compose bundle that *would* work if the upstream images existed at the registry's `docker_image` field. Most don't yet, so the export is a scaffold to fill in, not a one-click deploy.

## Layout

```
backend/app/      FastAPI: schema, runner, SSE, exporter, registry, templates
backend/tests/    pytest suite (32 tests)
web/src/          React + Vite + Tailwind + React Flow
  api/client.ts     fetch + manual SSE parser
  canvas/           custom MCPNode component
  components/       Sidebar, RunDrawer, ExportModal
templates/        Five bundled workflow JSONs
SPEC.md           Design doc, ten milestones
```
