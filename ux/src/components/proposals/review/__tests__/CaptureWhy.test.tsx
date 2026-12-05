/**
 * WHY? (#1995): a reviewer says what an extracted element should have been and
 * why, and it is proposed as a litmus example or a draft test.
 */
import { describe, it, expect, beforeAll, afterEach, afterAll, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import type { components } from "@/api/types";
import {
  createChangeProposal,
  createProposedOperation,
} from "@/api/services/__tests__/fixtures/proposals.fixtures";
import { CaptureWhy, proposedWhyText } from "../CaptureWhy";

vi.mock("@tanstack/react-router", async () => {
  const actual = await vi.importActual("@tanstack/react-router");
  return { ...actual, useNavigate: () => vi.fn() };
});

type ClassResponse = components["schemas"]["ClassResponse"];

const server = setupServer();
beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

function cls(id: string, title: string): ClassResponse {
  return {
    id,
    title,
    identifier: title.toLowerCase(),
    concept_scheme_id: "scheme-1",
    taxonomy_id: "tax-1",
  } as ClassResponse;
}

const risk = cls("c-risk", "Risk");
const assessment = cls("c-assessment", "Assessment");
const element = createProposedOperation({
  id: "op-outage",
  op: "create",
  kind: "individual",
  target_id: null,
  fields: { title: "Outage", class_ids: [assessment.id] },
});

function renderWhy(onClose = vi.fn()) {
  render(
    <CaptureWhy
      proposalId="proposal-1"
      operation={element}
      classes={[risk, assessment]}
      current={assessment}
      classLabel={(id) => (id === risk.id ? "Risk" : "Assessment")}
      busy={false}
      onClose={onClose}
    />,
  );
  return onClose;
}

function draftTestProposal() {
  return createChangeProposal({
    id: "proposal-why",
    operations: [
      createProposedOperation({
        id: "w-1",
        op: "create",
        kind: "litmus_test",
        target_id: null,
        fields: {
          identifier: "risk_not_assessment",
          question: "Is this a Risk rather than an Assessment?",
        },
      }),
      createProposedOperation({
        id: "w-2",
        seq: 2,
        op: "create",
        kind: "litmus_example",
        target_id: null,
        fields: { test_id: "$test", expected_answer: true },
      }),
    ],
  });
}

describe("CaptureWhy", () => {
  it("names what it should have been, with its form, controls and roles", () => {
    renderWhy();

    const form = screen.getByTestId("review-why-form");
    expect(form).toHaveClass("review-why");
    expect(form).toHaveAttribute("aria-label", "Why");
    expect(screen.getByTestId("review-why-should-be")).toBeInTheDocument();
    for (const label of ["Another class", "A new entity", "Nothing"]) {
      expect(screen.getByText(label)).toBeInTheDocument();
    }
    expect(screen.getByTestId("review-why-class-picker")).toBeInTheDocument();
    expect(screen.getByLabelText("Why, in one line")).toHaveFocus();
    expect(screen.getByTestId("review-why-propose")).toHaveAttribute("type", "submit");
  });

  it("needs a class and a line, and each error clears as it is fixed", async () => {
    const user = userEvent.setup();
    renderWhy();

    await user.click(screen.getByTestId("review-why-propose"));

    expect(screen.getByText("Pick the class it should have been.")).toBeInTheDocument();
    expect(screen.getByText("Write one line on why.")).toBeInTheDocument();
    expect(screen.getByTestId("review-why-reason-error")).toHaveAttribute("role", "alert");

    await user.type(screen.getByLabelText("Why, in one line"), "A");
    expect(screen.queryByText("Write one line on why.")).not.toBeInTheDocument();

    await user.type(screen.getByLabelText("The class it should have been"), "Ri");
    await user.click(await screen.findByText("Risk"));
    expect(screen.queryByText("Pick the class it should have been.")).not.toBeInTheDocument();
    expect(screen.getByTestId("review-why-class")).toHaveTextContent("Risk");
  });

  it("proposes another class with its line, and links the proposal it made", async () => {
    const user = userEvent.setup();
    let sent: unknown;
    server.use(
      http.post("*/api/proposals/proposal-1/why", async ({ request }) => {
        sent = await request.json();
        return HttpResponse.json(draftTestProposal(), { status: 201 });
      }),
    );
    renderWhy();

    await user.type(screen.getByLabelText("The class it should have been"), "Ri");
    await user.click(await screen.findByText("Risk"));
    await user.type(screen.getByLabelText("Why, in one line"), "  It names a harm  ");
    await user.click(screen.getByTestId("review-why-propose"));

    expect(await screen.findByTestId("review-why-proposed")).toHaveTextContent(
      'Proposed for review. A draft test, "Is this a Risk rather than an Assessment?", with this as its example.',
    );
    expect(sent).toEqual({
      operation_id: "op-outage",
      should_be: "class",
      class_id: "c-risk",
      reason: "It names a harm",
    });
    expect(screen.getByTestId("review-why-proposal")).toHaveTextContent("Open the proposal");
  });

  it("proposes nothing without a class, and shows a refusal until the reviewer edits", async () => {
    const user = userEvent.setup();
    let sent: Record<string, unknown> = {};
    server.use(
      http.post("*/api/proposals/proposal-1/why", async ({ request }) => {
        sent = (await request.json()) as Record<string, unknown>;
        return HttpResponse.json(
          { detail: "It has no existing class to tell apart" },
          { status: 422 },
        );
      }),
    );
    renderWhy();

    await user.click(screen.getByText("Nothing"));
    expect(screen.queryByTestId("review-why-class-picker")).not.toBeInTheDocument();
    await user.type(screen.getByLabelText("Why, in one line"), "Mentioned in passing");
    await user.click(screen.getByTestId("review-why-propose"));

    expect(await screen.findByTestId("review-why-error")).toHaveTextContent(
      "It has no existing class to tell apart",
    );
    expect(sent.should_be).toBe("none");
    expect(sent.class_id).toBeUndefined();

    await user.type(screen.getByLabelText("Why, in one line"), ".");
    await waitFor(() => expect(screen.queryByTestId("review-why-error")).not.toBeInTheDocument());
  });

  it("closes on Cancel", async () => {
    const user = userEvent.setup();
    const onClose = renderWhy();

    await user.click(screen.getByTestId("review-why-cancel"));

    expect(onClose).toHaveBeenCalled();
  });
});

describe("proposedWhyText", () => {
  it("counts the examples on existing tests", () => {
    const example = (id: string) =>
      createProposedOperation({ id, op: "create", kind: "litmus_example", target_id: null });
    expect(
      proposedWhyText(createChangeProposal({ operations: [example("a"), example("b")] })),
    ).toBe("An example on 2 tests between the classes.");
    expect(proposedWhyText(createChangeProposal({ operations: [example("a")] }))).toBe(
      "An example on 1 test between the classes.",
    );
  });
});
