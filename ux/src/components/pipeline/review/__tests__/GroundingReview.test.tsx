import { describe, it, expect } from "vitest";
import { screen, within } from "@testing-library/react";
import { render } from "@/test/test-utils";
import { GroundingReview } from "../GroundingReview";
import type { SchemaNodeGroundingOutputSummary } from "@/api/hooks/pipeline/outputSummaryTypes";

const candidate = {
  uri: "http://dbpedia.org/resource/Bicycle",
  label: "Bicycle",
  description: "A pedal-driven vehicle",
  confidence: 0.9,
  source: "DBpedia",
};

function summary(
  overrides?: Partial<SchemaNodeGroundingOutputSummary>,
): SchemaNodeGroundingOutputSummary {
  return { node_label: "Bicycle", groundings: [candidate], ...overrides };
}

describe("GroundingReview failed sources", () => {
  it("names a source that was down, with its reason, beside the candidates that did come back", () => {
    render(
      <GroundingReview
        outputSummary={summary({
          failed_sources: [{ source: "ConceptNet", reason: "ConceptNet answered HTTP 502" }],
        })}
      />,
    );

    const notice = screen.getByTestId("grounding-failed-sources");
    expect(within(notice).getByText("ConceptNet answered HTTP 502")).toBeInTheDocument();
    expect(notice).toHaveAttribute("role", "status");
    expect(screen.getByTestId("grounding-review")).toBeInTheDocument();
    expect(screen.getByText("Bicycle", { selector: ".grounding-candidate-label" })).toBeVisible();
  });

  it("lists every failed source", () => {
    render(
      <GroundingReview
        outputSummary={summary({
          failed_sources: [
            { source: "ConceptNet", reason: "ConceptNet answered HTTP 502" },
            { source: "Wikidata", reason: "Could not reach Wikidata" },
          ],
        })}
      />,
    );

    const notice = screen.getByTestId("grounding-failed-sources");
    expect(within(notice).getByText("ConceptNet answered HTTP 502")).toBeInTheDocument();
    expect(within(notice).getByText("Could not reach Wikidata")).toBeInTheDocument();
  });

  it("does not read as 'no candidates found' when the only sources that could answer were down", () => {
    render(
      <GroundingReview
        outputSummary={summary({
          groundings: [],
          failed_sources: [{ source: "ConceptNet", reason: "Could not reach ConceptNet" }],
        })}
      />,
    );

    expect(screen.getByTestId("grounding-failed-sources")).toHaveTextContent(
      "Could not reach ConceptNet",
    );
    expect(screen.getByTestId("grounding-empty")).toHaveTextContent(
      "No grounding candidates from the sources that answered",
    );
    expect(screen.queryByText("No grounding candidates found")).not.toBeInTheDocument();
  });

  it("shows nothing about failures when every source answered", () => {
    render(<GroundingReview outputSummary={summary({ failed_sources: [] })} />);

    expect(screen.queryByTestId("grounding-failed-sources")).not.toBeInTheDocument();
    expect(screen.getByTestId("grounding-review")).toBeInTheDocument();
  });

  it("keeps the plain empty message when no source failed", () => {
    render(<GroundingReview outputSummary={summary({ groundings: [] })} />);

    expect(screen.queryByTestId("grounding-failed-sources")).not.toBeInTheDocument();
    expect(screen.getByTestId("grounding-empty")).toHaveTextContent(
      "No grounding candidates found",
    );
  });
});
