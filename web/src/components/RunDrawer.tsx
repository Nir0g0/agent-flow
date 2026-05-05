import { useEffect, useRef } from "react";
import type { RunEvent } from "../api/client";

interface Props {
  events: RunEvent[];
  running: boolean;
  error: string | null;
  onClose: () => void;
}

function formatEvent(ev: RunEvent): string {
  if (ev.event === "node.start") return `▶ ${ev.node_id} started`;
  if (ev.event === "run.done") return `✓ run complete`;
  if (ev.event === "node.done" && ev.result) {
    const r = ev.result;
    if (r.status === "ok") {
      return `✓ ${ev.node_id} ok (${r.latency_ms}ms)`;
    }
    return `✗ ${ev.node_id} error: ${r.error}`;
  }
  return JSON.stringify(ev);
}

export function RunDrawer({ events, running, error, onClose }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView?.({ behavior: "smooth" });
  }, [events.length]);

  return (
    <div className="border-t border-slate-200 bg-slate-900 text-slate-100 h-48 flex flex-col">
      <div className="flex items-center justify-between px-3 py-1.5 border-b border-slate-700 text-xs">
        <span className="font-semibold uppercase tracking-wide text-slate-300">
          Run log {running && <span className="text-amber-400 ml-1">(running)</span>}
        </span>
        <button
          onClick={onClose}
          className="text-slate-400 hover:text-slate-100"
          aria-label="close"
        >
          ✕
        </button>
      </div>
      <div className="flex-1 overflow-y-auto px-3 py-2 font-mono text-xs">
        {events.map((ev, i) => (
          <div key={i} className="whitespace-pre-wrap">
            {formatEvent(ev)}
          </div>
        ))}
        {error && <div className="text-red-400">stream error: {error}</div>}
        {!running && events.length === 0 && !error && (
          <div className="text-slate-500">No events yet.</div>
        )}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
