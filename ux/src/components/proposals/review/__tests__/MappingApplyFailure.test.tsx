/**
 * A failed apply that mapping rules refused points to its fix and clears
 * itself once the rules are fixed (#1869).
 */
import { describe, it, expect, vi } from "vitest";
import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { render } from "@/test/test-utils";
import type { MappingUse } from "@/api/services/mappings";
import type { ProposedOperation } from "@/api/services/proposals";
import { createProposedOperation } from "@/api/services/__tests__/fixtures/proposals.fixtures";
import { mappingFailureOf } from "../../decisionModel";
import { MappingApplyFailure } from "../MappingApplyFailure";

vi.mock("@tanstack/react-router", async () => {
  const actual = await vi.importActual("@tanstack/react-router");
  return { ...actual, useNavigate: () => vi.fn() };
});

function use(extra: Partial<MappingUse> = {}): MappingUse {
  return {
    mapping_id: "map-1",
    mapping_identifier: "c4",
    mapping_title: "DR spec as C4",
    owner_taxonomy_id: "tax-1",
    owner_taxonomy_title: "DR spec",
    rule_id: "r-1",
    rule_kind: "element",
    rule_identifier: null,
    rule_position: 0,
    role: "source_class",
    side: "source",
    entity_kind: "class",
    entity_id: "c-persona",
    detail: null,
    fixed_by_seq: null,
    suggested_fixes: [
      {
        kind: "delete_rule",
        summary: "Remove the rule",
        basis: null,
        replacement_id: null,
        effect: null,
        taxonomy_id: "tax-1",
        taxonomy_title: "DR spec",
        in_this_proposal: true,
        operation: { seq: 3, op: "delete", kind: "mapping_rule", target_id: "r-1" },
      },
    ],
    ...extra,
  } as MappingUse;
}

function failed(
  uses: MappingUse[] | null,
  reason = "mapping_in_use: class persona is named",
): ProposedOperation {
  return createProposedOperation({
    id: "op-del",
    seq: 0,
    op: "delete",
    kind: "class",
    target_id: "c-persona",
    status: "failed",
    reason,
    mapping_in_use: uses ? { uses, order: [] } : null,
  });
}

const fixOp = createProposedOperation({
  id: "op-fix",
  seq: 3,
  op: "delete",
  kind: "mapping_rule",
  target_id: "r-1",
  status: "pending",
});

function renderFailure(operation: ProposedOperation, operations: ProposedOperation[] = []) {
  const all = [operation, ...operations];
  const failure = mappingFailureOf(operation, all);
  if (!failure) throw new Error("not a mapping failure");
  const onApply = vi.fn();
  render(
    <MappingApplyFailure
      operation={operation}
      failure={failure}
      operations={all}
      taxonomyId="tax-1"
      proposalId="p-1"
      onApply={onApply}
    />,
  );
  return onApply;
}

describe("mappingFailureOf", () => {
  it("is undefined for an operation that failed for another reason, or did not fail", () => {
    expect(mappingFailureOf(failed([use()], "apply_error: boom"), [])).toBeUndefined();
    const pending = createProposedOperation({ status: "pending", mapping_in_use: null });
    expect(mappingFailureOf(pending, [pending])).toBeUndefined();
  });

  it("is blocked while a rule still names it and nothing in the proposal fixes it", () => {
    expect(mappingFailureOf(failed([use()]), [])).toEqual({ state: "blocked" });
  });

  it("is fixed when operations of the proposal fix every rule, with their ids", () => {
    const operation = failed([use({ fixed_by_seq: 3, suggested_fixes: [] })]);
    expect(mappingFailureOf(operation, [operation, fixOp])).toEqual({
      state: "fixed",
      fixSeqs: [3],
      fixIds: ["op-fix"],
    });
  });

  it("is clear once nothing names it any more", () => {
    expect(mappingFailureOf(failed(null), [])).toEqual({ state: "clear" });
  });
});

describe("MappingApplyFailure", () => {
  it("names the rule with its fixes while it is blocked, and offers no retry", () => {
    renderFailure(failed([use()]));
    const root = screen.getByTestId("mapping-apply-failure");
    expect(root).toHaveAttribute("data-state", "blocked");
    expect(screen.getByTestId("mapping-apply-failure-text")).toHaveTextContent(
      "mapping rules name what it removes",
    );
    const rule = within(root).getByTestId("review-blocked-fix-0");
    expect(rule).toHaveTextContent("element rule #1 of mapping c4");
    expect(within(rule).getByRole("button", { name: "Remove rule" })).toBeInTheDocument();
    expect(screen.queryByTestId("mapping-apply-failure-retry")).not.toBeInTheDocument();
  });

  it("links a rule on another taxonomy to the taxonomy that owns it", () => {
    renderFailure(
      failed([
        use({ owner_taxonomy_id: "tax-c4", owner_taxonomy_title: "C4", suggested_fixes: [] }),
      ]),
    );
    expect(screen.getByTestId("review-blocked-fix-0-owner-taxonomy")).toHaveTextContent("C4");
    expect(screen.getByTestId("mapping-apply-failure-text")).toHaveTextContent(
      "mapping rules of another taxonomy name what it removes",
    );
    expect(screen.queryByTestId("mapping-apply-failure-retry")).not.toBeInTheDocument();
  });

  it("retries with its fixes, the fixes first, once the proposal fixes every rule", async () => {
    const onApply = renderFailure(failed([use({ fixed_by_seq: 3, suggested_fixes: [] })]), [fixOp]);
    expect(screen.getByTestId("mapping-apply-failure")).toHaveAttribute("data-state", "fixed");
    expect(screen.getByTestId("mapping-apply-failure-text")).toHaveTextContent(
      "Seq 3 of this proposal fixes them",
    );
    await userEvent.click(screen.getByRole("button", { name: "Retry with its fixes" }));
    expect(onApply).toHaveBeenCalledWith(["op-fix", "op-del"]);
  });

  it("offers Retry once nothing names it any more", async () => {
    const onApply = renderFailure(failed(null));
    expect(screen.getByTestId("mapping-apply-failure")).toHaveAttribute("data-state", "clear");
    expect(screen.getByTestId("mapping-apply-failure-text")).toHaveTextContent(
      "Nothing names it any more",
    );
    expect(screen.queryByTestId("review-blocked-fixes")).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(onApply).toHaveBeenCalledWith(["op-del"]);
  });

  it("offers no retry where the proposal takes no decisions", () => {
    const operation = failed(null);
    render(
      <MappingApplyFailure
        operation={operation}
        failure={{ state: "clear" }}
        operations={[operation]}
        taxonomyId="tax-1"
      />,
    );
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });
});
