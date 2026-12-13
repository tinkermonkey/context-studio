/**
 * SCHEMA NEEDS TO CHANGE (#2131): a decided element's review finding that the
 * schema needs to change, recorded as a claim and linked from its decision.
 */
import { describe, it, expect, beforeAll, afterEach, afterAll, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import { SchemaChangeFlag, claimHref, namesOf } from "../SchemaChangeFlag";
import { schemaChangeOf } from "../goldModel";

vi.mock("@tanstack/react-router", async () => {
  const actual = await vi.importActual("@tanstack/react-router");
  return { ...actual, useNavigate: () => vi.fn() };
});

const server = setupServer();
beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

const LINK = {
  claim_id: "claim-1",
  claim_key: "decision:d-1#schema",
  text: "Editors are a role, not an actor",
  intended_class: "business.businessrole",
};

function renderFlag(link?: typeof LINK) {
  render(
    <SchemaChangeFlag proposalId="proposal-1" taxonomyId="tax-1" operationId="op-1" link={link} />,
  );
}

describe("schemaChangeOf", () => {
  it("reads the link from a decision's annotations, else undefined", () => {
    expect(schemaChangeOf({ tier: "core", schema_change: LINK })).toEqual(LINK);
    expect(schemaChangeOf({ tier: "core" })).toBeUndefined();
    expect(schemaChangeOf({ schema_change: { text: "no claim" } })).toBeUndefined();
    expect(schemaChangeOf(null)).toBeUndefined();
  });
});

describe("namesOf and claimHref", () => {
  it("splits names on commas and lines, and links the claim on the Claims page", () => {
    expect(namesOf(" Room, Workspace\n\nRoom.purpose ,")).toEqual([
      "Room",
      "Workspace",
      "Room.purpose",
    ]);
    expect(claimHref("tax-1", "claim-1")).toBe("/app/claims?taxonomy=tax-1&selected=claim-1");
  });
});

describe("SchemaChangeFlag", () => {
  it("offers the action on an unflagged decision, with its classes and roles", () => {
    renderFlag();

    expect(screen.getByTestId("review-schema-change")).toHaveClass("review-schema-change");
    const open = screen.getByTestId("review-schema-change-open");
    expect(open).toHaveTextContent("Schema needs to change");
    expect(open).toHaveAttribute("aria-controls", "review-schema-change-form");
    expect(screen.queryByTestId("review-schema-change-flag")).not.toBeInTheDocument();
  });

  it("shows the flag with its intended class and a link to its claim", () => {
    renderFlag(LINK);

    const flag = screen.getByTestId("review-schema-change-flag");
    expect(flag).toHaveTextContent(LINK.text);
    expect(flag).toHaveTextContent("Typed as business.businessrole once it does.");
    expect(flag).toHaveTextContent('judging the claim "not a defect"');
    expect(screen.getByTestId("review-schema-change-claim")).toHaveAttribute(
      "href",
      "/app/claims?taxonomy=tax-1&selected=claim-1",
    );
    expect(screen.getByTestId("review-schema-change-open")).toHaveTextContent(
      "Change the schema finding",
    );
  });

  it("needs what needs to change, and the error clears as it is typed", async () => {
    const user = userEvent.setup();
    renderFlag();
    await user.click(screen.getByTestId("review-schema-change-open"));

    await user.click(screen.getByTestId("review-schema-change-save"));

    expect(screen.getByTestId("review-schema-change-text-error")).toHaveAttribute("role", "alert");
    await user.type(screen.getByTestId("review-schema-change-text"), "A");
    expect(screen.queryByText("Write what needs to change.")).not.toBeInTheDocument();
  });

  it("records the finding and closes the form", async () => {
    const user = userEvent.setup();
    let sent: unknown;
    server.use(
      http.post(
        "*/api/proposals/proposal-1/operations/op-1/schema-change",
        async ({ request }) => {
          sent = await request.json();
          return HttpResponse.json({ id: "d-1", annotations: { schema_change: LINK } });
        },
      ),
    );
    renderFlag();
    await user.click(screen.getByTestId("review-schema-change-open"));

    await user.type(screen.getByTestId("review-schema-change-text"), "  Needs a role  ");
    await user.type(screen.getByTestId("review-schema-change-class"), "business.businessrole");
    await user.type(screen.getByTestId("review-schema-change-affected"), "Editors, Role");
    await user.click(screen.getByTestId("review-schema-change-save"));

    await waitFor(() =>
      expect(sent).toEqual({
        text: "Needs a role",
        affected_ids: ["Editors", "Role"],
        intended_class: "business.businessrole",
        proposed_change: null,
      }),
    );
    await waitFor(() =>
      expect(screen.queryByTestId("review-schema-change-form")).not.toBeInTheDocument(),
    );
  });

  it("says why the server refused it", async () => {
    const user = userEvent.setup();
    server.use(
      http.post("*/api/proposals/proposal-1/operations/op-1/schema-change", () =>
        HttpResponse.json({ detail: "seq 1 is not decided" }, { status: 409 }),
      ),
    );
    renderFlag();
    await user.click(screen.getByTestId("review-schema-change-open"));
    await user.type(screen.getByTestId("review-schema-change-text"), "x");

    await user.click(screen.getByTestId("review-schema-change-save"));

    expect(await screen.findByTestId("review-schema-change-error")).toHaveTextContent(
      "not decided",
    );
  });
});
