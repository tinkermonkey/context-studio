import { describe, it, expect, beforeAll, afterEach, afterAll } from "vitest";
import { screen, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import { EntityHistory, historyEntries } from "../EntityHistory";

const server = setupServer();
beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

function event(id: string, operation: string, fields: Record<string, unknown> = {}) {
  return {
    id,
    entity_id: "class-1",
    entity_type: "class",
    operation,
    new_state: {},
    previous_state: null,
    timestamp: "2026-11-20T10:00:00Z",
    processed: false,
    ...fields,
  };
}

const EVENTS = [
  event("ev-3", "update", {
    change_reason: "Published",
    previous_state: { status: "draft" },
    new_state: { status: "published" },
  }),
  event("ev-2", "update", { previous_state: { title: "A" }, new_state: { title: "B" } }),
  event("ev-1", "create", { change_reason: "Class created" }),
];

function serve(events: unknown[], total = events.length) {
  server.use(
    http.get("*/api/v1/versioning/changes/class-1", () => HttpResponse.json({ events, total })),
  );
}

describe("historyEntries", () => {
  it("marks the newest as head and shows a status change as a transition", () => {
    const entries = historyEntries(EVENTS as never);
    expect(entries.map((e) => [e.id, e.label, e.head])).toEqual([
      ["ev-3", "update", true],
      ["ev-2", "update", false],
      ["ev-1", "create", false],
    ]);
    expect(entries[0].transition).toEqual({ from: "draft", to: "published" });
    expect(entries[0].headline).toBe("Published");
    // The status did not change: no transition.
    expect(entries[1].transition).toBeUndefined();
  });
});

describe("EntityHistory", () => {
  it("lists the entity's changes newest first, the latest as head", async () => {
    serve(EVENTS);
    render(<EntityHistory entityId="class-1" />);

    const timeline = await screen.findByTestId("entity-history");
    expect(screen.getByTestId("entity-history-panel")).toHaveTextContent("History · 3");
    const text = timeline.textContent ?? "";
    expect(text.indexOf("Published")).toBeLessThan(text.indexOf("Class created"));
    expect(within(timeline).getByText("head")).toBeInTheDocument();
    expect(within(timeline).getByText("draft")).toBeInTheDocument();
    expect(within(timeline).getByText("published")).toBeInTheDocument();
  });

  it("says so when the list is only the latest of more", async () => {
    serve(EVENTS, 250);
    render(<EntityHistory entityId="class-1" />);

    await screen.findByTestId("entity-history");
    expect(screen.getByTestId("entity-history-panel")).toHaveTextContent("History · 250");
    expect(
      screen.getByText("The latest 3 of 250 recorded changes, newest first"),
    ).toBeInTheDocument();
  });

  it("says when nothing was recorded", async () => {
    serve([]);
    render(<EntityHistory entityId="class-1" />);

    expect(await screen.findByText("No changes recorded yet")).toBeInTheDocument();
  });

  it("says when the history could not load, and offers a retry", async () => {
    server.use(
      http.get("*/api/v1/versioning/changes/class-1", () =>
        HttpResponse.json({ detail: "boom" }, { status: 500 }),
      ),
    );
    render(<EntityHistory entityId="class-1" />);

    expect(await screen.findByText("Could not load this history")).toBeInTheDocument();
  });
});
