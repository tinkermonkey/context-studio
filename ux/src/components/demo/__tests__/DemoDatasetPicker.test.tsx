import { describe, it, expect, beforeAll, afterEach, afterAll } from "vitest";
import { screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import { DemoDatasetPicker } from "../DemoDatasetPicker";

const DEMO_DATASETS = [
  {
    name: "software-architecture",
    title: "Software Architecture",
    description: "A curated taxonomy of software-architecture concepts.",
    paper_count: 15,
    taxonomy_count: 1,
    class_count: 60,
    audience: "users",
  },
  {
    name: "dr-spec",
    title: "Documentation Robotics spec",
    description: "The DR specification's taxonomy.",
    paper_count: 0,
    taxonomy_count: 2,
    class_count: 202,
    audience: "developers",
  },
];

const server = setupServer(
  http.get("*/api/v1/admin/demo-datasets", () => HttpResponse.json(DEMO_DATASETS)),
);

beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

describe("DemoDatasetPicker", () => {
  it("lists every demo dataset and marks the ones for developers (#1939)", async () => {
    render(<DemoDatasetPicker open onClose={() => {}} />);

    const devCard = await screen.findByTestId("demo-dataset-card-dr-spec");
    expect(devCard).toHaveClass("demo-dataset-card");
    expect(screen.getByTestId("demo-dataset-audience-dr-spec")).toHaveTextContent("For developers");
    expect(screen.getByTestId("demo-dataset-card-software-architecture")).toBeInTheDocument();
    expect(
      screen.queryByTestId("demo-dataset-audience-software-architecture"),
    ).not.toBeInTheDocument();
    expect(screen.getByTestId("demo-dataset-meta-software-architecture")).toHaveTextContent(
      "15 papers · 1 taxonomy · 60 classes",
    );
    expect(
      screen.getByRole("button", { name: "Load Documentation Robotics spec" }),
    ).toBeInTheDocument();
  });
});
