import { describe, it, expect, beforeAll, afterEach, afterAll } from "vitest";
import { screen, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import { ToastViewport, useToasts } from "@/components/ui/Toast";
import { DemoDatasetPicker } from "../DemoDatasetPicker";

/** The picker with the toasts it raises shown, as the app shell shows them. */
function PickerWithToasts() {
  const { toasts, dismiss } = useToasts();
  return (
    <>
      <DemoDatasetPicker open onClose={() => {}} />
      <ToastViewport toasts={toasts} onDismiss={dismiss} />
    </>
  );
}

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

  it("says inline when a dataset is already loaded", async () => {
    server.use(
      http.post("*/api/v1/admin/demo-datasets/:name/load", () =>
        HttpResponse.json(
          { detail: "Demo dataset 'software-architecture' is already loaded" },
          { status: 409 },
        ),
      ),
    );
    render(<DemoDatasetPicker open onClose={() => {}} />);

    (await screen.findByRole("button", { name: "Load Software Architecture" })).click();

    const error = await screen.findByTestId("demo-dataset-error-software-architecture");
    expect(error).toHaveClass("demo-dataset-card-error");
    expect(error).toHaveAttribute("role", "alert");
    expect(screen.queryByTestId("demo-dataset-error-dr-spec")).not.toBeInTheDocument();
  });

  it("reports any other load failure in a toast, not inline", async () => {
    server.use(
      http.post("*/api/v1/admin/demo-datasets/:name/load", () =>
        HttpResponse.json({ detail: "boom" }, { status: 500 }),
      ),
    );
    render(<PickerWithToasts />);

    (await screen.findByRole("button", { name: "Load Software Architecture" })).click();

    expect(await screen.findByText("Failed to load demo dataset")).toBeInTheDocument();
    expect(
      screen.queryByTestId("demo-dataset-error-software-architecture"),
    ).not.toBeInTheDocument();
  });

  it("names the drawer by its title", async () => {
    render(<DemoDatasetPicker open onClose={() => {}} />);

    const dialog = await screen.findByRole("dialog", { name: "Load Demo Dataset" });
    expect(within(dialog).getAllByRole("button", { name: "Close drawer" })).toHaveLength(1);
  });
});
