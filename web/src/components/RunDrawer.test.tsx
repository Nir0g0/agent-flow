import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { RunDrawer } from "./RunDrawer";
import type { RunEvent } from "../api/client";

describe("RunDrawer", () => {
  it("formats node.start, node.done, and run.done events", () => {
    const events: RunEvent[] = [
      { event: "node.start", node_id: "a" },
      {
        event: "node.done",
        node_id: "a",
        result: { status: "ok", output: null, latency_ms: 33, error: null },
      },
      {
        event: "node.done",
        node_id: "b",
        result: {
          status: "error",
          output: null,
          latency_ms: 0,
          error: "predecessor_failed:a",
        },
      },
      { event: "run.done" },
    ];
    render(
      <RunDrawer
        events={events}
        running={false}
        error={null}
        onClose={() => {}}
      />,
    );
    expect(screen.getByText(/▶ a started/)).toBeInTheDocument();
    expect(screen.getByText(/✓ a ok \(33ms\)/)).toBeInTheDocument();
    expect(
      screen.getByText(/✗ b error: predecessor_failed:a/),
    ).toBeInTheDocument();
    expect(screen.getByText(/✓ run complete/)).toBeInTheDocument();
  });

  it("renders the empty placeholder and surfaces stream errors", () => {
    const { rerender } = render(
      <RunDrawer events={[]} running={false} error={null} onClose={() => {}} />,
    );
    expect(screen.getByText("No events yet.")).toBeInTheDocument();

    rerender(
      <RunDrawer
        events={[]}
        running={false}
        error="boom"
        onClose={() => {}}
      />,
    );
    expect(screen.getByText(/stream error: boom/)).toBeInTheDocument();
  });

  it("calls onClose when the close button is clicked", () => {
    const onClose = vi.fn();
    render(
      <RunDrawer events={[]} running={true} error={null} onClose={onClose} />,
    );
    screen.getByLabelText("close").click();
    expect(onClose).toHaveBeenCalled();
  });
});
