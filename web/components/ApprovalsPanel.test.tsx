import { fireEvent, render, screen } from "@testing-library/react";
import { expect, test, vi } from "vitest";

import type { Action } from "@/api/model";

import { ApprovalsPanel } from "./ApprovalsPanel";

const NOW = new Date().toISOString();

function action(change: Partial<Action>): Action {
  return {
    id: "01a27c34-acad-7f75-bf26-65f97535295b",
    tool: "create_github_issue",
    arguments: { repository: "teselia-demo/handbook", title: "Revisar vacaciones", body: "Días de 2027" },
    status: "pending",
    result: null,
    created_at: NOW,
    updated_at: NOW,
    ...change,
  };
}

test("a pending action shows exactly what will run and can be approved once", () => {
  const onDecide = vi.fn();
  const pending = action({});
  const { rerender } = render(
    <ApprovalsPanel actions={[pending]} failed={false} deciding={new Set()} onDecide={onDecide} onRetry={() => {}} />,
  );
  expect(screen.getByText("teselia-demo/handbook")).toBeDefined();
  expect(screen.getByText("Días de 2027")).toBeDefined();
  fireEvent.click(screen.getByRole("button", { name: "Aprobar" }));
  expect(onDecide).toHaveBeenCalledWith(pending.id, "approve");

  rerender(
    <ApprovalsPanel
      actions={[pending]}
      failed={false}
      deciding={new Set([pending.id])}
      onDecide={onDecide}
      onRetry={() => {}}
    />,
  );
  expect(screen.getByRole("button", { name: "Aprobando…" }).hasAttribute("disabled")).toBe(true);
  expect(screen.getByRole("button", { name: "Rechazar" }).hasAttribute("disabled")).toBe(true);
});

test("resolved actions show their outcome and an empty inbox says so", () => {
  const url = "https://github.com/teselia-demo/handbook/issues/1";
  const { rerender } = render(
    <ApprovalsPanel
      actions={[
        action({ status: "executed", result: { url, number: 1 } }),
        action({
          id: "01a27c34-acc3-739a-a4d3-3724a3fb05b6",
          tool: "post_slack_message",
          arguments: { channel: "#ventas", text: "Hola" },
          status: "failed",
          result: { error: "RuntimeError: Slack chat.postMessage: channel_not_found" },
        }),
      ]}
      failed={false}
      deciding={new Set()}
      onDecide={() => {}}
      onRetry={() => {}}
    />,
  );
  expect(screen.getByRole("link", { name: "Ver issue" }).getAttribute("href")).toBe(url);
  expect(screen.getByText("Mensaje en #ventas")).toBeDefined();
  expect(screen.getByText(/channel_not_found/)).toBeDefined();
  expect(screen.queryByRole("button", { name: "Aprobar" })).toBeNull();

  rerender(<ApprovalsPanel actions={[]} failed={false} deciding={new Set()} onDecide={() => {}} onRetry={() => {}} />);
  expect(screen.getByText("Nada pendiente")).toBeDefined();
});
