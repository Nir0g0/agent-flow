import { memo } from "react";
import { Handle, Position, type NodeProps } from "reactflow";
import type { NodeData, NodeRuntimeState } from "../types/workflow";

export type MCPNodeData = NodeData & { runtime?: NodeRuntimeState };

const STATUS_STYLES: Record<string, string> = {
  idle: "bg-slate-100 text-slate-600 border-slate-300",
  running: "bg-amber-100 text-amber-800 border-amber-300 animate-pulse",
  ok: "bg-emerald-100 text-emerald-800 border-emerald-300",
  error: "bg-red-100 text-red-800 border-red-300",
};

function previewOutput(output: unknown): string {
  if (output == null) return "";
  if (typeof output === "string") return output.slice(0, 80);
  try {
    return JSON.stringify(output).slice(0, 80);
  } catch {
    return String(output).slice(0, 80);
  }
}

function MCPNodeImpl({ data, selected }: NodeProps<MCPNodeData>) {
  const status = data.runtime?.status ?? "idle";
  const statusClass = STATUS_STYLES[status] ?? STATUS_STYLES.idle;
  const ring = selected ? "ring-2 ring-blue-400" : "";

  return (
    <div className={`w-64 rounded-md border bg-white shadow-sm ${ring} border-slate-300`}>
      <Handle type="target" position={Position.Left} className="!bg-slate-400" />
      <div className="px-3 py-2 border-b border-slate-200">
        <div className="text-xs uppercase tracking-wide text-slate-500">
          {data.server_id}
        </div>
        <div className="font-mono text-sm text-slate-900 truncate">
          {data.tool_name}
        </div>
      </div>
      <div className="px-3 py-2 flex items-center justify-between">
        <span className={`text-xs px-2 py-0.5 rounded-full border ${statusClass}`}>
          {status}
          {data.runtime?.latency_ms != null && status !== "running"
            ? ` · ${data.runtime.latency_ms}ms`
            : ""}
        </span>
      </div>
      {data.runtime?.error ? (
        <div className="px-3 pb-2 text-xs text-red-700 font-mono break-all">
          {data.runtime.error}
        </div>
      ) : data.runtime?.output != null ? (
        <div className="px-3 pb-2 text-xs text-slate-600 font-mono break-all">
          {previewOutput(data.runtime.output)}
        </div>
      ) : null}
      <Handle type="source" position={Position.Right} className="!bg-slate-400" />
    </div>
  );
}

export const MCPNode = memo(MCPNodeImpl);
