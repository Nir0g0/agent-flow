import { useCallback, useMemo, useRef, useState } from "react";
import ReactFlow, {
  addEdge,
  Background,
  Controls,
  MiniMap,
  ReactFlowProvider,
  useEdgesState,
  useNodesState,
  useReactFlow,
  type Connection,
  type Edge,
  type Node,
  type NodeTypes,
  type ReactFlowInstance,
} from "reactflow";
import "reactflow/dist/style.css";

import { exportBundle, streamRun, type RunEvent } from "./api/client";
import { MCPNode, type MCPNodeData } from "./canvas/MCPNode";
import { ExportModal } from "./components/ExportModal";
import { RunDrawer } from "./components/RunDrawer";
import { Sidebar } from "./components/Sidebar";
import type { NodeRuntimeState, Workflow } from "./types/workflow";

const nodeTypes: NodeTypes = { mcp_tool: MCPNode };

let nodeCounter = 1;
const nextNodeId = () => `node_${nodeCounter++}`;

interface DragPayload {
  server: { id: string; default_port: number };
  tool: { name: string };
}

function workflowFromGraph(
  id: string,
  name: string,
  nodes: Node<MCPNodeData>[],
  edges: Edge[],
): Workflow {
  return {
    id,
    name,
    nodes: nodes.map((n) => ({
      id: n.id,
      type: "mcp_tool",
      position: n.position,
      data: {
        server_id: n.data.server_id,
        upstream_url: n.data.upstream_url,
        tool_name: n.data.tool_name,
        arguments: n.data.arguments,
      },
    })),
    edges: edges.map((e) => ({ id: e.id, source: e.source, target: e.target })),
  };
}

function FlowEditor() {
  const [nodes, setNodes, onNodesChange] = useNodesState<MCPNodeData>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState<unknown>([]);
  const [rfInstance, setRfInstance] = useState<ReactFlowInstance | null>(null);
  const wrapperRef = useRef<HTMLDivElement>(null);
  const { project } = useReactFlow();

  const [events, setEvents] = useState<RunEvent[]>([]);
  const [running, setRunning] = useState(false);
  const [streamError, setStreamError] = useState<string | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [bundle, setBundle] = useState<
    { docker_compose: string; mcp_configs: Record<string, string> } | null
  >(null);
  const [globalError, setGlobalError] = useState<string | null>(null);

  const onConnect = useCallback(
    (params: Connection) =>
      setEdges((eds) =>
        addEdge({ ...params, id: `e_${params.source}_${params.target}` }, eds),
      ),
    [setEdges],
  );

  const onDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = "move";
  }, []);

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      const raw = e.dataTransfer.getData("application/x-mcp-tool");
      if (!raw || !wrapperRef.current || !rfInstance) return;
      const payload = JSON.parse(raw) as DragPayload;
      const bounds = wrapperRef.current.getBoundingClientRect();
      const position = project({
        x: e.clientX - bounds.left,
        y: e.clientY - bounds.top,
      });
      const id = nextNodeId();
      const newNode: Node<MCPNodeData> = {
        id,
        type: "mcp_tool",
        position,
        data: {
          server_id: payload.server.id,
          upstream_url: `http://${payload.server.id}:${payload.server.default_port}/mcp`,
          tool_name: payload.tool.name,
          arguments: {},
        },
      };
      setNodes((nds) => nds.concat(newNode));
    },
    [project, rfInstance, setNodes],
  );

  const loadTemplate = useCallback(
    (wf: Workflow) => {
      nodeCounter = wf.nodes.length + 1;
      setNodes(
        wf.nodes.map((n) => ({
          id: n.id,
          type: "mcp_tool",
          position: n.position,
          data: { ...n.data },
        })),
      );
      setEdges(
        wf.edges.map((e) => ({ id: e.id, source: e.source, target: e.target })),
      );
      setEvents([]);
      setStreamError(null);
    },
    [setEdges, setNodes],
  );

  const applyRuntime = useCallback(
    (nodeId: string, runtime: NodeRuntimeState) => {
      setNodes((nds) =>
        nds.map((n) =>
          n.id === nodeId ? { ...n, data: { ...n.data, runtime } } : n,
        ),
      );
    },
    [setNodes],
  );

  const handleRun = useCallback(() => {
    if (running) return;
    setNodes((nds) =>
      nds.map((n) => ({ ...n, data: { ...n.data, runtime: undefined } })),
    );
    setEvents([]);
    setStreamError(null);
    setDrawerOpen(true);
    setRunning(true);
    const wf = workflowFromGraph("editor", "editor", nodes, edges);
    streamRun(
      wf,
      (ev) => {
        setEvents((prev) => [...prev, ev]);
        if (ev.event === "node.start" && ev.node_id) {
          applyRuntime(ev.node_id, { status: "running" });
        } else if (ev.event === "node.done" && ev.node_id && ev.result) {
          applyRuntime(ev.node_id, {
            status: ev.result.status,
            output: ev.result.output,
            error: ev.result.error,
            latency_ms: ev.result.latency_ms,
          });
        }
      },
      (err) => {
        setStreamError(err);
        setRunning(false);
      },
      () => setRunning(false),
    );
  }, [applyRuntime, edges, nodes, running, setNodes]);

  const handleExport = useCallback(async () => {
    setGlobalError(null);
    try {
      const wf = workflowFromGraph("editor", "editor", nodes, edges);
      const b = await exportBundle(wf);
      setBundle(b);
    } catch (e) {
      setGlobalError((e as Error).message);
    }
  }, [edges, nodes]);

  const stats = useMemo(
    () => `${nodes.length} nodes · ${edges.length} edges`,
    [nodes.length, edges.length],
  );

  return (
    <div className="h-full flex flex-col">
      <header className="h-12 shrink-0 border-b border-slate-200 bg-white flex items-center px-4 gap-3">
        <h1 className="font-semibold text-slate-900">Agent Flow</h1>
        <span className="text-xs text-slate-400">{stats}</span>
        <div className="flex-1" />
        <button
          onClick={handleRun}
          disabled={running || nodes.length === 0}
          className="text-sm px-3 py-1 rounded bg-emerald-600 text-white hover:bg-emerald-700 disabled:bg-slate-300"
        >
          {running ? "Running…" : "Run"}
        </button>
        <button
          onClick={handleExport}
          disabled={nodes.length === 0}
          className="text-sm px-3 py-1 rounded bg-slate-800 text-white hover:bg-slate-900 disabled:bg-slate-300"
        >
          Export
        </button>
      </header>
      <div className="flex-1 flex overflow-hidden">
        <Sidebar onLoadTemplate={loadTemplate} />
        <div className="flex-1 flex flex-col">
          <div
            ref={wrapperRef}
            className="flex-1 relative"
            onDrop={onDrop}
            onDragOver={onDragOver}
          >
            <ReactFlow
              nodes={nodes}
              edges={edges as Edge[]}
              onNodesChange={onNodesChange}
              onEdgesChange={onEdgesChange}
              onConnect={onConnect}
              onInit={setRfInstance}
              nodeTypes={nodeTypes}
              fitView
            >
              <Background gap={16} />
              <MiniMap pannable zoomable />
              <Controls />
            </ReactFlow>
            {globalError && (
              <div className="absolute top-3 right-3 max-w-md p-2 bg-red-50 border border-red-200 text-xs text-red-700 rounded">
                {globalError}
              </div>
            )}
          </div>
          {drawerOpen && (
            <RunDrawer
              events={events}
              running={running}
              error={streamError}
              onClose={() => setDrawerOpen(false)}
            />
          )}
        </div>
      </div>
      {bundle && (
        <ExportModal bundle={bundle} onClose={() => setBundle(null)} />
      )}
    </div>
  );
}

export default function App() {
  return (
    <ReactFlowProvider>
      <FlowEditor />
    </ReactFlowProvider>
  );
}
