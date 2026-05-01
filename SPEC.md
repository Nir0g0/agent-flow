# Agent Flow Spec

## Problem

The MCP ecosystem has servers for filesystem access, web fetching, GitHub, Postgres, search, and dozens more. Chaining them together into a useful workflow today means writing JSON config by hand, running each server in a separate process, wiring them up via an agent framework, and hoping the data shapes line up. There is no visual way to compose MCP servers into a pipeline, run it, and see what happens at each step.

## Solution

Agent Flow is a visual editor for MCP workflows. Drag MCP servers as nodes onto a canvas, connect them as edges to define data flow, run the pipeline against your own running upstream servers, and see per-node output streamed live. Export the final workflow as a `docker-compose.yml` so you can ship it.

The execution model is deliberately simple: each node points at an upstream MCP server URL the user already runs (HTTP/SSE transport). Agent Flow forwards `tools/call` requests to that URL, takes the response, and feeds it as input to the next node. No subprocess management, no opinions about how the user runs their MCP servers.

## User stories

- As a developer building an LLM agent, I want to compose MCP servers visually so I can iterate on the pipeline shape without writing config by hand
- As a platform engineer, I want to test the full workflow end-to-end in the browser before deploying it
- As an MCP server author, I want to demo my server inside a real pipeline by sharing a workflow JSON
- As an ops engineer, I want to export the final design as docker-compose so I can hand it to deployment without translation

## Architecture

```
┌──────────────────────┐         ┌──────────────────────┐
│   React + Vite UI    │         │       FastAPI        │
│   React Flow canvas  │ ──HTTP─▶│   /api/registry      │
│   Sidebar registry   │         │   /api/templates     │
│   Node output panel  │ ◀─SSE──│   /api/run           │
│                      │ ──HTTP─▶│   /api/export        │
└──────────────────────┘         └──────────┬──────────┘
                                            │
                                  forwards tools/call
                                            │
                                            ▼
                                   ┌─────────────────┐
                                   │ Upstream MCP    │
                                   │ servers (any    │
                                   │ HTTP/SSE-based) │
                                   └─────────────────┘
```

**Components:**
- **Canvas** (`web/src/canvas/`): React Flow with custom node components. Drag from sidebar, connect handles, save/load workflow JSON.
- **Registry** (`backend/app/registry.py`): Curated catalog of ~10 well-known MCP servers (filesystem, fetch, github, postgres, brave-search, time, sqlite, slack, memory, sequential-thinking). Hardcoded JSON.
- **Execution engine** (`backend/app/runner.py`): Topological sort over the workflow graph. For each node, forwards a `tools/call` JSON-RPC request to the configured upstream URL via httpx. Pipes the previous node's `result.content` into the next node's `arguments`.
- **SSE streamer** (`backend/app/sse.py`): Per-node lifecycle events (`node.start`, `node.output`, `node.error`, `node.done`, `run.done`) streamed back to the canvas so output appears as the run progresses.
- **Exporter** (`backend/app/exporter.py`): Translates a workflow JSON into a `docker-compose.yml` plus a per-server `mcp.json` config bundle.

## Tech stack

- **React 18 + Vite + TypeScript**: standard frontend, hot reload, type-safe over the workflow shape
- **React Flow** (`reactflow`): mature library, handles drag/connect/zoom out of the box
- **Tailwind CSS**: layout and node styling, no custom CSS files
- **FastAPI**: async-native, plays well with httpx and SSE
- **httpx**: async HTTP client for forwarding to upstream MCP servers
- **Pydantic v2**: workflow JSON schema, request/response models
- **PyYAML**: docker-compose export
- **pytest + pytest-asyncio + pytest-httpx**: backend tests
- **Vitest + React Testing Library**: frontend smoke tests

## Data model

```typescript
// Workflow JSON shape
{
  "id": "string",
  "name": "string",
  "nodes": [
    {
      "id": "node-1",
      "type": "mcp_tool",
      "position": { "x": 100, "y": 100 },
      "data": {
        "server_id": "filesystem",
        "upstream_url": "http://localhost:8081/mcp",
        "tool_name": "read_file",
        "arguments": { "path": "/tmp/foo.txt" }
      }
    }
  ],
  "edges": [
    { "id": "e1", "source": "node-1", "target": "node-2" }
  ]
}
```

```python
# Registry entry
class RegisteredServer(BaseModel):
    id: str           # 'filesystem'
    name: str         # 'Filesystem'
    description: str  # short blurb
    docker_image: str # ghcr.io/...
    default_port: int
    tools: list[ToolDef]  # tool name + JSON-schema for arguments
```

## API / interface

**Backend endpoints:**
- `GET /api/registry`: returns the list of curated MCP servers with their tool definitions
- `GET /api/templates`: returns the bundled workflow templates
- `POST /api/workflows/validate`: validates a workflow JSON against the schema
- `POST /api/run` (SSE): executes the workflow and streams per-node events
- `POST /api/export`: takes a workflow, returns `{ "docker_compose": "...", "mcp_configs": {...} }`

**UI screens:**
1. **Canvas**: full-bleed React Flow editor with sidebar (registry + templates) on the left, output panel on the right
2. **Run drawer**: bottom panel that shows the SSE event log for the active run
3. **Export modal**: shows the generated `docker-compose.yml` + config files with a copy button

## Out of scope

- stdio transport (HTTP/SSE only). MCP servers that only speak stdio are not addressable via a URL.
- Authentication on the workflow runs themselves. The user is expected to run this locally or behind their own auth layer.
- Persistent storage of workflows. The canvas saves to localStorage; explicit save/load is via JSON download/upload.
- Real-time collaboration.
- Generic Python code nodes. Every node must be a real MCP `tools/call`. Anything else is out of scope.
- Authoring new MCP servers from inside the UI.

## Success criteria

- Drag two MCP servers from the sidebar onto the canvas, connect them, hit Run, see output appear on each node within a few hundred milliseconds of the upstream returning
- Loading a bundled template gives a working pipeline against locally-runnable upstream servers
- The exported `docker-compose.yml` brings up all referenced servers and reproduces the workflow's expected behavior
- Backend test suite covers schema validation, the runner against a mocked upstream, and the exporter
- Frontend builds clean with `npm run build` and Vitest passes

## Milestones

1. **Project scaffold**: Vite + React + TS + Tailwind frontend, FastAPI backend, docker-compose for dev (~2h)
2. **Workflow schema + validator**: Pydantic models, `/api/workflows/validate`, unit tests (~2h)
3. **React Flow canvas**: drag from a static sidebar, connect nodes, JSON download/upload (~3h)
4. **Server registry**: hardcoded JSON catalog of 10 MCP servers, `/api/registry`, sidebar wired up (~2h)
5. **Execution engine**: topological sort, httpx forwarder, output piping, mocked-upstream tests (~3h)
6. **SSE live output**: `/api/run` streams per-node events, canvas shows output in each node (~3h)
7. **docker-compose exporter**: `/api/export`, generates valid YAML + per-server configs, unit tests (~2h)
8. **Template library**: 4-5 bundled workflows (web research, file summarizer, GitHub triage, etc.), template picker (~2h)
9. **Tests**: full backend suite, frontend smoke tests via Vitest (~2h)
10. **Docker + README**: production-ready compose, README with quickstart, architecture, limitations (~2h)
