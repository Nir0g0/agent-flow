import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ReactFlowProvider } from "reactflow";
import { MCPNode, type MCPNodeData } from "./MCPNode";

function renderNode(data: MCPNodeData) {
  return render(
    <ReactFlowProvider>
      <MCPNode
        id="n1"
        data={data}
        selected={false}
        type="mcp_tool"
        zIndex={0}
        isConnectable={false}
        xPos={0}
        yPos={0}
        dragging={false}
      />
    </ReactFlowProvider>,
  );
}

describe("MCPNode", () => {
  const base: MCPNodeData = {
    server_id: "github",
    upstream_url: "http://github:8083/mcp",
    tool_name: "list_issues",
    arguments: {},
  };

  it("renders the server id and tool name", () => {
    renderNode(base);
    expect(screen.getByText("github")).toBeInTheDocument();
    expect(screen.getByText("list_issues")).toBeInTheDocument();
    expect(screen.getByText("idle")).toBeInTheDocument();
  });

  it("shows latency on the ok badge and previews output", () => {
    renderNode({
      ...base,
      runtime: {
        status: "ok",
        latency_ms: 142,
        output: "issue: agent-flow-bug-1",
      },
    });
    expect(screen.getByText(/ok · 142ms/)).toBeInTheDocument();
    expect(screen.getByText(/issue: agent-flow-bug-1/)).toBeInTheDocument();
  });

  it("renders the error message when status is error", () => {
    renderNode({
      ...base,
      runtime: { status: "error", error: "upstream 502", latency_ms: 7 },
    });
    expect(screen.getByText("upstream 502")).toBeInTheDocument();
  });
});
