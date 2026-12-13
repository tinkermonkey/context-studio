import { describe, it, expect, vi, beforeEach } from "vitest";
import { screen } from "@testing-library/react";
import { render } from "@/test/test-utils";
import * as ontologyHooks from "@/api/hooks/ontology";
import { ClassOpenProperties } from "../ClassOpenProperties";

vi.mock("@/api/hooks/ontology", () => ({ useProperties: vi.fn() }));

function mockProperties(state: Record<string, unknown>) {
  vi.mocked(ontologyHooks.useProperties).mockReturnValue({
    data: undefined,
    isPending: false,
    error: null,
    ...state,
  } as unknown as ReturnType<typeof ontologyHooks.useProperties>);
}

const property = (id: string, range: string | null) => ({
  id,
  identifier: `${id}_id`,
  title: `${id} title`,
  domain_class_id: "svc",
  range_class_id: range,
});

describe("ClassOpenProperties", () => {
  beforeEach(() => vi.clearAllMocks());

  it("asks for the class's properties by domain", () => {
    mockProperties({ isPending: true });
    render(<ClassOpenProperties classId="svc" />);
    expect(ontologyHooks.useProperties).toHaveBeenCalledWith(undefined, {
      domain_class_id: "svc",
      limit: 500,
    });
    expect(screen.getByText("Loading…")).toBeInTheDocument();
  });

  it("lists only the properties with no range class, in a labelled section", () => {
    mockProperties({
      data: { items: [property("drawn", "op"), property("open", null)], total: 2 },
    });
    render(<ClassOpenProperties classId="svc" />);
    const section = screen.getByTestId("class-open-properties");
    expect(section).toHaveClass("class-open-properties");
    expect(screen.getByRole("region", { name: "Properties with no range class" })).toBe(section);
    expect(screen.getByText("open title")).toBeInTheDocument();
    expect(screen.getByText("open_id")).toBeInTheDocument();
    expect(screen.queryByText("drawn title")).not.toBeInTheDocument();
  });

  it("says so when every property is drawn as an edge", () => {
    mockProperties({ data: { items: [property("drawn", "op")], total: 1 } });
    render(<ClassOpenProperties classId="svc" />);
    expect(screen.getByText("None: every property is drawn as an edge.")).toBeInTheDocument();
  });

  it("reports a failed lookup as an alert", () => {
    mockProperties({ error: new Error("boom") });
    render(<ClassOpenProperties classId="svc" />);
    expect(screen.getByRole("alert")).toHaveTextContent("Could not load");
  });
});
