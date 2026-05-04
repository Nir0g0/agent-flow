import { useState } from "react";

interface Props {
  bundle: { docker_compose: string; mcp_configs: Record<string, string> };
  onClose: () => void;
}

function CopyBlock({ label, content }: { label: string; content: string }) {
  const [copied, setCopied] = useState(false);
  async function copy() {
    await navigator.clipboard.writeText(content);
    setCopied(true);
    setTimeout(() => setCopied(false), 1200);
  }
  return (
    <div className="border border-slate-200 rounded mb-3">
      <div className="flex items-center justify-between px-3 py-1.5 border-b border-slate-200 bg-slate-50">
        <span className="text-xs font-mono text-slate-700">{label}</span>
        <button
          onClick={copy}
          className="text-xs px-2 py-0.5 rounded bg-slate-200 hover:bg-slate-300"
        >
          {copied ? "copied" : "copy"}
        </button>
      </div>
      <pre className="text-xs font-mono p-3 overflow-x-auto max-h-72 bg-white text-slate-800">
        {content}
      </pre>
    </div>
  );
}

export function ExportModal({ bundle, onClose }: Props) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
      <div className="bg-white rounded shadow-xl w-[800px] max-h-[80vh] flex flex-col">
        <div className="flex items-center justify-between px-4 py-2 border-b border-slate-200">
          <h3 className="text-sm font-semibold">Export bundle</h3>
          <button
            onClick={onClose}
            className="text-slate-500 hover:text-slate-900"
          >
            ✕
          </button>
        </div>
        <div className="overflow-y-auto p-4">
          <CopyBlock label="docker-compose.yml" content={bundle.docker_compose} />
          {Object.entries(bundle.mcp_configs).map(([name, content]) => (
            <CopyBlock key={name} label={name} content={content} />
          ))}
        </div>
      </div>
    </div>
  );
}
