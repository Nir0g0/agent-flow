import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ExportModal } from "./ExportModal";

describe("ExportModal", () => {
  const bundle = {
    docker_compose:
      "services:\n  github:\n    image: ghcr.io/example/github-mcp:latest\n",
    mcp_configs: {
      "github.json":
        '{"name":"github","url":"http://github:8083/mcp","tools":[]}',
    },
  };

  it("renders the compose block and each config block", () => {
    render(<ExportModal bundle={bundle} onClose={() => {}} />);
    expect(screen.getByText("docker-compose.yml")).toBeInTheDocument();
    expect(screen.getByText("github.json")).toBeInTheDocument();
    expect(screen.getByText(/ghcr\.io\/example\/github-mcp/)).toBeInTheDocument();
  });

  it("invokes onClose when the close button is pressed", () => {
    const onClose = vi.fn();
    render(<ExportModal bundle={bundle} onClose={onClose} />);
    screen
      .getAllByRole("button")
      .find((b) => b.textContent === "✕")!
      .click();
    expect(onClose).toHaveBeenCalled();
  });
});
