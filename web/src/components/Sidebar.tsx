import { useEffect, useState } from "react";
import {
  fetchRegistry,
  fetchTemplate,
  fetchTemplateIndex,
} from "../api/client";
import type {
  RegisteredServer,
  TemplateSummary,
  ToolDef,
  Workflow,
} from "../types/workflow";

interface Props {
  onLoadTemplate: (workflow: Workflow) => void;
}

interface DragPayload {
  server: RegisteredServer;
  tool: ToolDef;
}

export function Sidebar({ onLoadTemplate }: Props) {
  const [servers, setServers] = useState<RegisteredServer[]>([]);
  const [templates, setTemplates] = useState<TemplateSummary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [openServer, setOpenServer] = useState<string | null>(null);

  useEffect(() => {
    fetchRegistry().then(setServers).catch((e) => setError(String(e)));
    fetchTemplateIndex().then(setTemplates).catch((e) => setError(String(e)));
  }, []);

  function onDragStart(e: React.DragEvent, payload: DragPayload) {
    e.dataTransfer.setData("application/x-mcp-tool", JSON.stringify(payload));
    e.dataTransfer.effectAllowed = "move";
  }

  async function loadTemplate(id: string) {
    try {
      const wf = await fetchTemplate(id);
      onLoadTemplate(wf);
    } catch (e) {
      setError(String(e));
    }
  }

  return (
    <aside className="w-72 shrink-0 border-r border-slate-200 bg-white overflow-y-auto">
      <div className="p-3 border-b border-slate-200">
        <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
          Templates
        </h2>
        <ul className="mt-2 space-y-1">
          {templates.map((t) => (
            <li key={t.id}>
              <button
                onClick={() => loadTemplate(t.id)}
                className="w-full text-left text-sm px-2 py-1 rounded hover:bg-slate-100"
              >
                {t.name}
                <span className="text-xs text-slate-400 ml-2">
                  {t.node_count} nodes
                </span>
              </button>
            </li>
          ))}
          {templates.length === 0 && !error && (
            <li className="text-xs text-slate-400 px-2">Loading…</li>
          )}
        </ul>
      </div>

      <div className="p-3">
        <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
          MCP servers
        </h2>
        <p className="text-xs text-slate-400 mb-2">Drag a tool onto the canvas.</p>
        <ul className="space-y-1">
          {servers.map((s) => {
            const open = openServer === s.id;
            return (
              <li key={s.id} className="border border-slate-200 rounded">
                <button
                  onClick={() => setOpenServer(open ? null : s.id)}
                  className="w-full text-left px-2 py-1.5 text-sm flex items-center justify-between hover:bg-slate-50"
                >
                  <span className="font-medium">{s.name}</span>
                  <span className="text-xs text-slate-400">
                    {s.tools.length}
                  </span>
                </button>
                {open && (
                  <ul className="border-t border-slate-100">
                    {s.tools.map((tool) => (
                      <li
                        key={tool.name}
                        draggable
                        onDragStart={(e) =>
                          onDragStart(e, { server: s, tool })
                        }
                        className="px-3 py-1.5 text-xs font-mono cursor-grab hover:bg-slate-100 active:cursor-grabbing"
                        title={tool.description}
                      >
                        {tool.name}
                      </li>
                    ))}
                  </ul>
                )}
              </li>
            );
          })}
        </ul>
      </div>

      {error && (
        <div className="mx-3 mb-3 p-2 bg-red-50 text-xs text-red-700 rounded border border-red-200">
          {error}
        </div>
      )}
    </aside>
  );
}
