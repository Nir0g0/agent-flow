export interface NodeData {
  server_id: string;
  upstream_url: string;
  tool_name: string;
  arguments: Record<string, unknown>;
}

export interface FlowNode {
  id: string;
  type: "mcp_tool";
  position: { x: number; y: number };
  data: NodeData;
}

export interface FlowEdge {
  id: string;
  source: string;
  target: string;
}

export interface Workflow {
  id: string;
  name: string;
  nodes: FlowNode[];
  edges: FlowEdge[];
}

export interface ToolDef {
  name: string;
  description: string;
  input_schema: Record<string, unknown>;
}

export interface RegisteredServer {
  id: string;
  name: string;
  description: string;
  docker_image: string;
  default_port: number;
  tools: ToolDef[];
}

export interface TemplateSummary {
  id: string;
  name: string;
  node_count: number;
}

export type NodeStatus = "idle" | "running" | "ok" | "error";

export interface NodeRuntimeState {
  status: NodeStatus;
  output?: unknown;
  error?: string | null;
  latency_ms?: number;
}
