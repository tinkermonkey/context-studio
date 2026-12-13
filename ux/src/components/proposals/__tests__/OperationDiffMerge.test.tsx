/** A merge in the operations list names the individuals it absorbs by title (#2068). */
import { describe, it, expect } from "vitest";
import { screen } from "@testing-library/react";
import { render } from "@/test/test-utils";
import { createProposedOperation } from "@/api/services/__tests__/fixtures/proposals.fixtures";
import { OperationDiff } from "../OperationDiff";
import type { OperationContext } from "../useOperationContext";

const operation = createProposedOperation({
  id: "op-merge",
  op: "merge",
  kind: "individual",
  target_id: "ind-1",
  fields: { merged_ids: ["ind-2", "ind-3"] },
  merged_titles: { "ind-2": "Router A", "ind-3": "Router B" },
});

const context = {
  nameOf: (id: string | null | undefined, op: { merged_titles?: Record<string, string> }) =>
    id === "ind-1" ? "Router" : id ? op.merged_titles?.[id] : undefined,
  endLabel: (id: string) => id,
} as unknown as OperationContext;

describe("a merge in the operation list", () => {
  it("names the survivor and the individuals it absorbs by title", () => {
    render(<OperationDiff operation={operation} context={context} />);

    expect(screen.getByTestId("operation-diff-op-merge")).toHaveTextContent("merge Router");
    expect(screen.getByTestId("operation-diff-merged-op-merge")).toHaveTextContent(
      "absorbs Router A, Router B",
    );
  });
});
