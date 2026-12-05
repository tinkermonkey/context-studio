/**
 * Deciding a change proposal, worked out in the browser: the probability
 * threshold, stale causes, relationship-type deletes blocked by relationships
 * still using the type, a DR triple edit (checked as it is typed, and the
 * `edits` entry and decision line it makes), apply outcomes and what a revert
 * undoes. Read-only views live in proposalModel.
 */
import { ApiError } from "@/api/client/interceptors";
import type {
  ChangeProposal,
  ChangeProposalRevertConflict,
  DrDecision,
  ProposedOperation,
} from "@/api/services/proposals";
import type { components } from "@/api/types";
import { isAwaiting, propertyTriples, type ChipVariant, type TripleSource } from "./proposalModel";
import { isNearMatch, matchedAlternative, nearMatchesOf } from "./sourceModel";

export type DeleteBlockers = components["schemas"]["DeleteBlockersResponse"];
export type BlockingEdge = components["schemas"]["BlockingEdgeResponse"];
export type ReplacementType = components["schemas"]["ReplacementTypeResponse"];
export type Resolution = components["schemas"]["InUseResolutionRequest"];
export type Resolutions = Record<string, Resolution>;
export type DatasetImpact = components["schemas"]["DatasetImpactResponse"];

// ==================== Data that yields to the schema ====================

function counted(n: number, noun: string, verb: string): string | null {
  if (!n) return null;
  return `${n} ${noun}${n === 1 ? "" : "s"} will ${verb}`;
}

/**
 * What a schema operation does to a dataset that yields to the schema, e.g.
 * "context-studio: 12 relationships will move, 3 relationships will be dropped".
 */
export function datasetImpactText(impact: DatasetImpact): string {
  const parts = [
    counted(impact.relationships_moved ?? 0, "relationship", "move"),
    counted(impact.relationships_dropped ?? 0, "relationship", "be dropped"),
    counted(impact.individuals_untyped ?? 0, "individual", "lose the class"),
    counted(impact.individuals_dropped ?? 0, "individual", "be dropped"),
    counted(impact.values_dropped ?? 0, "value", "be dropped"),
  ].filter(Boolean);
  return `${impact.identifier}: ${parts.join(", ")}`;
}

// ==================== Mapping rules that name what a change removes ====================

export type MappingUse = components["schemas"]["MappingUseResponse"];

/**
 * One mapping rule that names what an operation removes, e.g. "element rule #2 of
 * mapping c4 (when.attribute), on DR spec, its guard tests human: fixed by seq 1".
 */
export function mappingUseText(use: MappingUse): string {
  const where = use.rule_kind
    ? `${use.rule_kind} rule #${(use.rule_position ?? 0) + 1}${use.rule_identifier ? ` '${use.rule_identifier}'` : ""} of mapping ${use.mapping_identifier}`
    : `the settings of mapping ${use.mapping_identifier}`;
  const owner = use.owner_taxonomy_title ? `, on ${use.owner_taxonomy_title}` : "";
  const detail = use.detail ? `, ${use.detail}` : "";
  const fix = use.fixed_by_seq != null ? `: fixed by seq ${use.fixed_by_seq}` : "";
  return `${where} (${use.role})${owner}${detail}${fix}`;
}

/**
 * Where an operation whose apply mapping rules refused (mapping_in_use) stands
 * now (#1869). The server reads its rules again on every read of the proposal,
 * so this changes as the rules are fixed, here or on another taxonomy:
 * - blocked: a rule still names what it removes and nothing in the proposal fixes it;
 * - fixed: operations of this proposal fix every rule; retrying applies them
 *   with it (fixIds, by seq), and a fix with a later seq runs just ahead of it;
 * - clear: nothing names it any more, so it can be retried alone.
 */
export type MappingFailure =
  | { state: "blocked" }
  | { state: "fixed"; fixSeqs: number[]; fixIds: string[] }
  | { state: "clear" };

/** The mapping failure of a failed operation, or undefined when it failed for another reason. */
export function mappingFailureOf(
  operation: ProposedOperation,
  operations: ProposedOperation[],
): MappingFailure | undefined {
  if (operation.status !== "failed" || !operation.reason?.startsWith("mapping_in_use")) {
    return undefined;
  }
  const uses = operation.mapping_in_use?.uses ?? [];
  if (uses.length === 0) return { state: "clear" };
  if (uses.some((u) => u.fixed_by_seq == null)) return { state: "blocked" };
  const fixSeqs = [...new Set(uses.map((u) => u.fixed_by_seq as number))].sort((a, b) => a - b);
  const fixIds = operations
    .filter((o) => fixSeqs.includes(o.seq) && isAwaiting(o))
    .map((o) => o.id);
  return { state: "fixed", fixSeqs, fixIds };
}

// ==================== Who can decide ====================

/** A proposal takes decisions until it is reverted, or reversed by a landed reversal. */
export function takesDecisions(proposal: ChangeProposal): boolean {
  // A withdrawn proposal (#1624), superseded or taken back by its proposer, takes none either.
  return (
    proposal.status !== "reverted" &&
    proposal.status !== "withdrawn" &&
    proposal.status !== "reversed"
  );
}

/** Awaiting operations among `ids`, split into those that apply and those needing Apply anyway. */
export function splitStale(
  operations: ProposedOperation[],
  ids: Iterable<string>,
): { fresh: string[]; stale: string[] } {
  const wanted = new Set(ids);
  const chosen = operations.filter((o) => wanted.has(o.id) && isAwaiting(o));
  return {
    fresh: chosen.filter((o) => !o.stale).map((o) => o.id),
    stale: chosen.filter((o) => o.stale).map((o) => o.id),
  };
}

// ==================== Probability threshold ====================

export const DEFAULT_THRESHOLD = 0.6;

export function hasProbabilities(operations: ProposedOperation[]): boolean {
  return operations.some((o) => typeof o.probability === "number");
}

/** Slider steps are 0.05; compare with a little slack so 0.6 counts as at 0.60. */
const EPSILON = 1e-9;

/** True when the operation has a probability below the threshold (muted in the table). */
export function isBelowThreshold(operation: ProposedOperation, threshold: number): boolean {
  return typeof operation.probability === "number" && operation.probability < threshold - EPSILON;
}

/**
 * The operations "Select N" picks: awaiting, not stale, not blocked, with a
 * probability at or above the threshold. Stale ones are never picked (they need
 * Apply anyway), nor blocked deletes (they need a resolution in the inspector).
 */
export function atOrAboveThreshold(
  operations: ProposedOperation[],
  threshold: number,
): ProposedOperation[] {
  return operations.filter(
    (o) =>
      isAwaiting(o) &&
      !o.stale &&
      !isBlocked(o) &&
      typeof o.probability === "number" &&
      !isBelowThreshold(o, threshold),
  );
}

// ==================== Stale operations ====================

/** Why a stale operation needs Apply anyway, as far as the browser can tell. */
export interface StaleCause {
  /** The target is gone; applying fails with target_missing even when forced. */
  gone: boolean;
  /** Fields that changed since proposed; empty when unknown. */
  fields: string[];
  /** Anchored edits (#1630) that no longer fit their field's text, e.g. "vision edit 1: anchor 'x' is not in the text". */
  anchors: string[];
}

/** An operation's anchored edits of one field, as the API sends them. */
type TextEdit = Record<string, string>;

/**
 * Why `edits` can't be applied to `text`, in the server's words (see
 * domain/versioning/text_edits.py), or undefined when they all apply.
 */
export function textEditsProblem(text: unknown, edits: TextEdit[]): string | undefined {
  let result = typeof text === "string" ? text : "";
  for (const [index, edit] of edits.entries()) {
    const anchor = edit.after ?? edit.replace ?? edit.delete ?? "";
    // Every place it starts, overlapping ones included.
    let count = 0;
    for (
      let at = anchor ? result.indexOf(anchor) : -1;
      at !== -1;
      at = result.indexOf(anchor, at + 1)
    ) {
      count += 1;
    }
    if (count !== 1) {
      const where =
        count === 0 ? "is not in the text" : `appears ${count} times: extend it until it is unique`;
      return `edit ${index + 1}: anchor '${anchor}' ${where}`;
    }
    const start = result.indexOf(anchor);
    const replacement =
      "after" in edit ? anchor + (edit.insert ?? "") : "replace" in edit ? (edit.with ?? "") : "";
    result = result.slice(0, start) + replacement + result.slice(start + anchor.length);
  }
  return undefined;
}

/** Bookkeeping that changes on every write; the server ignores it for staleness. */
const VOLATILE = new Set(["id", "created_at", "last_modified", "version"]);

function sameJson(a: unknown, b: unknown): boolean {
  return JSON.stringify(a ?? null) === JSON.stringify(b ?? null);
}

/**
 * A stale operation's cause: from its failure reason when an apply already
 * said ("target_changed: a, b changed since proposed", "target_missing: …"),
 * else by comparing its base with the current target (`current`, when loaded;
 * `targetGone` when it is known not to exist).
 */
export function staleCause(
  operation: ProposedOperation,
  current?: Record<string, unknown>,
  targetGone = false,
): StaleCause {
  const reason = operation.reason ?? "";
  if (reason.startsWith("target_missing")) return { gone: true, fields: [], anchors: [] };
  const changed = /^target_changed: (.+?) changed since proposed(?:; (.+))?$/.exec(reason);
  if (changed) {
    return { gone: false, fields: changed[1].split(", "), anchors: changed[2]?.split("; ") ?? [] };
  }
  if (current) {
    const base = operation.base ?? {};
    const edited = operation.text_edits ?? {};
    const anchors: string[] = [];
    const fields = Object.keys(base)
      .filter((name) => !VOLATILE.has(name) && name in current)
      .filter((name) => !sameJson(current[name], base[name]))
      .filter((name) => {
        // A field proposed as anchored edits changed harmlessly while they still fit.
        if (!edited[name]) return true;
        const problem = textEditsProblem(current[name], edited[name]);
        if (problem) anchors.push(`${name} ${problem}`);
        return !!problem;
      })
      .sort();
    return { gone: false, fields, anchors };
  }
  return { gone: targetGone, fields: [], anchors: [] };
}

/** "description changed since it was proposed." / "Its target is gone, …" */
export function staleCauseText(cause: StaleCause): string {
  if (cause.gone) return "Its target is gone, so applying it fails even with Apply anyway.";
  if (cause.anchors.length > 0) {
    return `${cause.fields.join(", ")} changed since it was proposed, and its edits no longer fit: ${cause.anchors.join("; ")}.`;
  }
  if (cause.fields.length > 0) return `${cause.fields.join(", ")} changed since it was proposed.`;
  return "Its target changed after it was proposed.";
}

// ==================== Blocked relationship-type deletes ====================

/** An awaiting relationship-type delete's blockers: the relationships still using the type. */
export function blockersOf(operation: ProposedOperation): DeleteBlockers | undefined {
  const blockers = operation.blockers;
  return isAwaiting(operation) && blockers && blockers.edges.length > 0 ? blockers : undefined;
}

export function isBlocked(operation: ProposedOperation): boolean {
  return !!blockersOf(operation);
}

/**
 * Awaiting operations among `ids`, split into those a bulk accept sends and
 * the blocked deletes it skips: those need a resolution, chosen in the inspector.
 */
export function splitBlocked(
  operations: ProposedOperation[],
  ids: Iterable<string>,
): { unblocked: string[]; blocked: string[] } {
  const wanted = new Set(ids);
  const chosen = operations.filter((o) => wanted.has(o.id) && isAwaiting(o));
  return {
    unblocked: chosen.filter((o) => !isBlocked(o)).map((o) => o.id),
    blocked: chosen.filter(isBlocked).map((o) => o.id),
  };
}

export function plural(count: number, noun: string): string {
  return `${count} ${noun}${count === 1 ? "" : "s"}`;
}

/** "Entity Changed Event (BusinessEvent)" */
export function edgeEndLabel(end: BlockingEdge["source"]): string {
  const classes = end.class_titles ?? [];
  return classes.length > 0 ? `${end.title} (${classes.join(", ")})` : end.title;
}

/** The resolve button names its scope: what it moves or deletes, then the type. */
export function resolutionLabel(
  blockers: DeleteBlockers,
  strategy: Resolution["strategy"],
  replacementIdentifier?: string,
  /** What happens to the type after its relationships: deleted, or retargeted by an edit. */
  then: "delete" | "retarget" = "delete",
): string {
  const edges = plural(blockers.edges.length, "relationship");
  const after = then === "delete" ? "delete the type" : "retarget the type";
  return strategy === "move"
    ? `Apply: move ${edges} to ${replacementIdentifier ?? "another type"} and ${after}`
    : then === "delete"
      ? `Apply: delete ${edges} and the type`
      : `Apply: delete ${edges} and ${after}`;
}

/** A move target in the picker: "(proposed)" and "(reversed: ends swap)" as they apply. */
export function replacementLabel(replacement: ReplacementType, proposed: boolean): string {
  const notes = [proposed && "proposed", replacement.reversed && "reversed: ends swap"].filter(
    Boolean,
  );
  return notes.length > 0
    ? `${replacement.identifier} (${notes.join(", ")})`
    : replacement.identifier;
}

/** What an applied resolution did, or undefined for an operation without one. */
export function resolutionResult(operation: ProposedOperation): string | undefined {
  const resolution = operation.resolution;
  if (operation.status !== "applied" || !resolution) return undefined;
  const edges = plural(resolution.edges?.length ?? 0, "relationship");
  const replacement = resolution.replacement_identifier ?? resolution.replacement_property_id;
  const swapped = resolution.reversed ? " with their ends swapped" : "";
  return resolution.strategy === "move"
    ? `moved ${edges} to ${replacement}${swapped}, removed the type`
    : `deleted ${edges} and the type`;
}

// ==================== Decision state (colour means you have something to decide) ====================

/**
 * Where an operation stands for the reviewer. Amber: it needs a decision or a
 * choice; rose: it failed; once decided it is applied (emerald) or rejected.
 */
export type DecisionState =
  | "needs_decision"
  | "needs_choice"
  | "failed"
  | "applied"
  | "applied_with_edits"
  | "rejected"
  | "reverted"
  | "withdrawn";

export interface DecisionStateView {
  state: DecisionState;
  label: string;
  variant: ChipVariant;
}

/**
 * The one status chip an operation row shows, from its status, blockers and
 * edit. Once the proposal is `reverted`, what it applied is undone: neutral "reverted".
 */
export function decisionState(operation: ProposedOperation, reverted = false): DecisionStateView {
  if (reverted && operation.status === "applied") {
    return { state: "reverted", label: "reverted", variant: "neutral" };
  }
  if (isBlocked(operation)) {
    return { state: "needs_choice", label: "needs a choice", variant: "amber" };
  }
  switch (operation.status) {
    case "pending":
      return { state: "needs_decision", label: "needs decision", variant: "amber" };
    case "failed":
      return { state: "failed", label: "failed", variant: "rose" };
    case "withdrawn":
      return { state: "withdrawn", label: "withdrawn", variant: "neutral" };
    case "applied":
      return operation.applied_fields
        ? { state: "applied_with_edits", label: "applied with edits", variant: "emerald" }
        : { state: "applied", label: "applied", variant: "emerald" };
    default:
      return { state: "rejected", label: "rejected", variant: "neutral" };
  }
}

/** A flag's colour while the operation awaits a decision; neutral (a record) once decided. */
export function flagVariant(operation: ProposedOperation, variant: ChipVariant): ChipVariant {
  return isAwaiting(operation) ? variant : "neutral";
}

/** "moved 2 relationships" / "dropped 1 relationship": a decided delete's resolution, for its row. */
export function resolutionChip(operation: ProposedOperation): string | undefined {
  const resolution = operation.resolution;
  if (isAwaiting(operation) || !resolution) return undefined;
  const verb = resolution.strategy === "move" ? "moved" : "dropped";
  const count = resolution.edges?.length;
  return count ? `${verb} ${plural(count, "relationship")}` : `${verb} relationships`;
}

const PAIR_RECORD: Partial<Record<string, string>> = {
  reversed: "The replacement linked the pair reversed",
  different: "The replacement linked a different pair",
  missing: "The named replacement was gone",
};

/**
 * One line on what a decided operation did beyond its change: how its
 * replacement's pair compared and what happened to the relationships using the
 * type ("The replacement linked the pair reversed; 2 relationships moved to x
 * with their ends swapped."). Undefined when there is nothing to add.
 */
export function decidedRecord(operation: ProposedOperation): string | undefined {
  if (isAwaiting(operation)) return undefined;
  const parts: string[] = [];
  const pair = PAIR_RECORD[operation.replacement_check?.pair ?? ""];
  if (pair) parts.push(pair);
  const resolution = operation.status === "applied" ? operation.resolution : undefined;
  if (resolution) {
    const count = resolution.edges?.length;
    const edges = count ? plural(count, "relationship") : "relationships";
    const replacement = resolution.replacement_identifier;
    const swapped = resolution.reversed ? " with their ends swapped" : "";
    parts.push(
      resolution.strategy === "move"
        ? `${edges} moved${replacement ? ` to ${replacement}` : ""}${swapped}`
        : `${edges} deleted with the type`,
    );
  }
  if (operation.status === "applied" && operation.applied_fields) {
    parts.push("applied with a reviewer's edit");
  }
  if (operation.status === "applied" && operation.matched) {
    const title = matchedAlternative(operation)?.title;
    parts.push(`used the existing individual${title ? ` ${title}` : ""} instead of creating one`);
  } else if (operation.status === "applied" && nearMatchesOf(operation).length > 0) {
    parts.push("created a new individual over its near matches");
  }
  if (parts.length === 0) return undefined;
  const text = parts.join("; ");
  return `${text.charAt(0).toUpperCase()}${text.slice(1)}.`;
}

/** "by you · Nov 6, 12:53" from a recorded decision; undefined when none was recorded. */
export function decidedByLabel(
  decidedBy: string | null | undefined,
  decidedAt: string | null | undefined,
  timeZone?: string,
): string | undefined {
  const parts: string[] = [];
  if (decidedBy && decidedBy !== "unknown") {
    parts.push(`by ${decidedBy === "user" ? "you" : decidedBy}`);
  }
  const at = decidedAt ? new Date(decidedAt) : undefined;
  if (at && !Number.isNaN(at.getTime())) {
    const date = new Intl.DateTimeFormat("en-US", {
      month: "short",
      day: "numeric",
      timeZone,
    }).format(at);
    const time = new Intl.DateTimeFormat("en-US", {
      hour: "2-digit",
      minute: "2-digit",
      hourCycle: "h23",
      timeZone,
    }).format(at);
    parts.push(`${date}, ${time}`);
  }
  return parts.length > 0 ? parts.join(" · ") : undefined;
}

// ==================== Decision progress (the summary banner) ====================

export interface DecisionProgress {
  total: number;
  /** Still needing a decision: pending or failed. */
  awaiting: number;
  applied: number;
  rejected: number;
  /** Pending, not blocked, not stale, neither a near match nor low confidence: accept or reject. */
  toDecide: number;
  /** Pending individual creates (not stale) that may be an individual already in the dataset. */
  nearMatches: number;
  /** Pending, not stale, not a near match, with a probability below the threshold. */
  lowConfidence: number;
  /** Blocked deletes (pending or failed): move or drop the relationships using the type. */
  needChoice: number;
  /** Failed, not blocked: apply again or reject. */
  failed: number;
  /** Pending and stale, not blocked: Apply anyway or reject. */
  stale: number;
  /** What "Accept N ready" sends: awaiting, not stale, not blocked. */
  ready: number;
  /** Share decided (applied or rejected), 0 to 100. */
  percent: number;
}

/**
 * The banner's counts; toDecide + nearMatches + lowConfidence + needChoice +
 * failed + stale = awaiting. Low confidence is a probability below `threshold`.
 */
export function decisionProgress(
  operations: ProposedOperation[],
  threshold: number = DEFAULT_THRESHOLD,
): DecisionProgress {
  const awaiting = operations.filter(isAwaiting);
  const unblocked = awaiting.filter((o) => !isBlocked(o));
  // Withdrawn by its proposer (#1624): not part of the review, so not counted.
  const total = operations.filter((o) => o.status !== "withdrawn").length;
  const fresh = unblocked.filter((o) => o.status === "pending" && !o.stale);
  const near = fresh.filter(isNearMatch);
  const low = fresh.filter((o) => !isNearMatch(o) && isBelowThreshold(o, threshold));
  return {
    total,
    awaiting: awaiting.length,
    applied: operations.filter((o) => o.status === "applied").length,
    rejected: operations.filter((o) => o.status === "rejected").length,
    toDecide: fresh.length - near.length - low.length,
    nearMatches: near.length,
    lowConfidence: low.length,
    needChoice: awaiting.length - unblocked.length,
    failed: unblocked.filter((o) => o.status === "failed").length,
    stale: unblocked.filter((o) => o.status === "pending" && o.stale).length,
    ready: unblocked.filter((o) => !o.stale).length,
    percent: total === 0 ? 100 : Math.round(((total - awaiting.length) / total) * 100),
  };
}

/** "3 of 79 need a decision", "All 79 decided", or "Nothing to decide yet" (an empty review, #1974). */
export function decisionHeadline(progress: DecisionProgress): string {
  if (progress.total === 0) return "Nothing to decide yet";
  return progress.awaiting > 0
    ? `${progress.awaiting} of ${progress.total} need a decision`
    : `All ${progress.total} decided`;
}

export interface ProgressPill {
  key: "to-decide" | "near-match" | "low-confidence" | "need-choice" | "failed" | "stale";
  count: number;
  label: string;
  variant: "amber" | "rose" | "violet";
}

/** The banner's breakdown of what needs a decision, each only when non-zero. */
export function progressPills(progress: DecisionProgress): ProgressPill[] {
  const pills: ProgressPill[] = [
    {
      key: "to-decide",
      count: progress.toDecide,
      label: `${progress.toDecide} to accept or reject`,
      variant: "amber",
    },
    {
      key: "near-match",
      count: progress.nearMatches,
      label: `${progress.nearMatches} near match${progress.nearMatches === 1 ? "" : "es"}`,
      variant: "violet",
    },
    {
      key: "low-confidence",
      count: progress.lowConfidence,
      label: `${progress.lowConfidence} low confidence`,
      variant: "amber",
    },
    {
      key: "need-choice",
      count: progress.needChoice,
      label: `${progress.needChoice} need an in-use choice`,
      variant: "amber",
    },
    {
      key: "failed",
      count: progress.failed,
      label: `${progress.failed} failed: retry or reject`,
      variant: "rose",
    },
    {
      key: "stale",
      count: progress.stale,
      label: `${progress.stale} stale: apply anyway or reject`,
      variant: "rose",
    },
  ];
  return pills.filter((pill) => pill.count > 0);
}

// ==================== Table filter ====================

export type OperationFilter = "needs" | "decided" | "all";

/**
 * True when a deep link (?selected=) names an operation that was already decided
 * when the page loaded: the table opens on "All", so its row is there. Work it
 * out once, at load; deciding the linked operation later must not switch the filter.
 */
export function linksToDecided(operations: ProposedOperation[], linkedId?: string): boolean {
  const linked = linkedId ? operations.find((o) => o.id === linkedId) : undefined;
  return !!linked && !isAwaiting(linked);
}

/** "Needs decision" while anything awaits, else "All"; `openOnAll` (see linksToDecided) forces "All". */
export function defaultOperationFilter(
  progress: DecisionProgress,
  openOnAll = false,
): OperationFilter {
  if (openOnAll) return "all";
  return progress.awaiting > 0 ? "needs" : "all";
}

export function filterOperations(
  operations: ProposedOperation[],
  filter: OperationFilter,
): ProposedOperation[] {
  if (filter === "all") return operations;
  // A withdrawn operation (#1624) was never decided: it shows under All only.
  return operations.filter(
    (o) => o.status !== "withdrawn" && isAwaiting(o) === (filter === "needs"),
  );
}

/** The secondary filters: an op and a scope, each "any" when cleared. */
export interface Facets {
  op: ProposedOperation["op"] | "any";
  scope: ProposedOperation["scope"] | "any";
}

export const ANY_FACETS: Facets = { op: "any", scope: "any" };

const OP_ORDER: ProposedOperation["op"][] = ["create", "update", "move", "delete"];
const SCOPE_ORDER: ProposedOperation["scope"][] = ["breaking", "additive", "editorial"];

/** The operations the primary filter shows, narrowed to the chosen op and scope. */
export function operationsShown(
  operations: ProposedOperation[],
  filter: OperationFilter,
  facets: Facets,
): ProposedOperation[] {
  return filterOperations(operations, filter).filter(
    (o) =>
      (facets.op === "any" || o.op === facets.op) &&
      (facets.scope === "any" || o.scope === facets.scope),
  );
}

export interface FacetCount<T> {
  value: T;
  count: number;
}

/**
 * Each op and scope the proposal has, with how many operations it would show
 * under the primary filter and the other facet's choice: picking it shows that many.
 */
export function facetCounts(
  operations: ProposedOperation[],
  filter: OperationFilter,
  facets: Facets,
): {
  ops: FacetCount<ProposedOperation["op"]>[];
  scopes: FacetCount<ProposedOperation["scope"]>[];
} {
  const byOp = operationsShown(operations, filter, { ...facets, op: "any" });
  const byScope = operationsShown(operations, filter, { ...facets, scope: "any" });
  return {
    ops: OP_ORDER.filter((op) => operations.some((o) => o.op === op)).map((op) => ({
      value: op,
      count: byOp.filter((o) => o.op === op).length,
    })),
    scopes: SCOPE_ORDER.filter((scope) => operations.some((o) => o.scope === scope)).map(
      (scope) => ({ value: scope, count: byScope.filter((o) => o.scope === scope).length }),
    ),
  };
}

/**
 * What to select once the selected operation drops out of the shown list (a
 * decision under Needs decision): the row that was below it, else the new last
 * row, else nothing. `before` and `after` are the shown ids, top to bottom.
 */
export function nextSelection(
  before: string[],
  after: string[],
  selectedId: string,
): string | undefined {
  const still = new Set(after);
  const index = before.indexOf(selectedId);
  const below = before.slice(index + 1).find((id) => still.has(id));
  return below ?? after[after.length - 1];
}

// ==================== DR triple edits (accept with edit) ====================

export const DR_SOURCE = "documentation_robotics";
export const DR_TAXONOMY_IDENTIFIER = "dr_spec";

/** A DR relationship's triple by spec node ids: business.businessrole performs business.businessprocess. */
export interface DrTriple {
  source: string;
  predicate: string;
  destination: string;
}

/** What checking an edited DR triple needs: dr_spec's classes and predicate catalog. */
export interface DrSpec {
  /** Spec node id (e.g. "business.businessrole") -> class id. */
  classIdByNode: Map<string, string>;
  nodeByClassId: Map<string, string>;
  /** dr_spec's predicate catalog; undefined when it has none (no edit can apply then). */
  predicates?: Set<string>;
}

interface ExternalRef {
  source: string;
  identifier: string;
}

/** The DR id among external references (spec node id of a class, relationship id of a property). */
export function drIdentifier(refs: unknown): string | undefined {
  if (!Array.isArray(refs)) return undefined;
  const ref = (refs as ExternalRef[]).find(
    (r) => r && r.source === DR_SOURCE && typeof r.identifier === "string",
  );
  return ref?.identifier;
}

/** A predicate of a taxonomy's catalog, as the predicates API returns it. */
export interface CatalogPredicate {
  identifier: string;
  description?: string | null;
}

/** A taxonomy's predicate verbs; undefined until loaded, or when its catalog is empty. */
export function predicateCatalog(predicates?: CatalogPredicate[]): Set<string> | undefined {
  return predicates && predicates.length > 0
    ? new Set(predicates.map((p) => p.identifier))
    : undefined;
}

/** A taxonomy's predicate definitions, by predicate; empty until loaded. */
export function predicateDescriptions(predicates?: CatalogPredicate[]): Map<string, string> {
  return new Map(
    (predicates ?? []).flatMap((p) => (p.description ? [[p.identifier, p.description]] : [])),
  );
}

export function drSpecOf(
  classes: { id: string; external_references?: ExternalRef[] | null }[],
  predicates?: Set<string>,
): DrSpec {
  const classIdByNode = new Map<string, string>();
  const nodeByClassId = new Map<string, string>();
  for (const cls of classes) {
    const node = drIdentifier(cls.external_references);
    if (!node) continue;
    classIdByNode.set(node, cls.id);
    nodeByClassId.set(cls.id, node);
  }
  return { classIdByNode, nodeByClassId, predicates };
}

/** "business.businessrole.performs.business.businessprocess" */
export function drTripleId(triple: DrTriple): string {
  return `${triple.source}.${triple.predicate}.${triple.destination}`;
}

/** Parse a DR relationship id into its triple (spec node ids have one dot). */
export function parseDrTripleId(id: string): DrTriple | undefined {
  const parts = id.split(".");
  if (parts.length !== 5 || parts.some((p) => !p)) return undefined;
  return {
    source: `${parts[0]}.${parts[1]}`,
    predicate: parts[2],
    destination: `${parts[3]}.${parts[4]}`,
  };
}

export function sameDrTriple(a?: DrTriple, b?: DrTriple): boolean {
  return (
    !!a &&
    !!b &&
    a.source === b.source &&
    a.predicate === b.predicate &&
    a.destination === b.destination
  );
}

/** True for a property update or delete on dr_spec: the reviewer can edit its triple. */
export function isDrEditable(
  operation: ProposedOperation,
  taxonomyIdentifier: string | undefined,
): boolean {
  return (
    taxonomyIdentifier === DR_TAXONOMY_IDENTIFIER &&
    operation.kind === "property" &&
    (operation.op === "update" || operation.op === "delete") &&
    !!operation.target_id
  );
}

/**
 * An operation's current and proposed triples by spec node id. The current one
 * is the target's (or a delete's base); the proposed one an update's result.
 */
export function drTriplesOf(
  operation: ProposedOperation,
  spec: DrSpec,
  current?: TripleSource,
): { current?: DrTriple; proposed?: DrTriple } {
  const { before, after } = propertyTriples(operation, current);
  const toDr = (t?: typeof before): DrTriple | undefined => {
    if (!t?.predicate || !t.domain || !t.range) return undefined;
    const source = spec.nodeByClassId.get(t.domain);
    const destination = spec.nodeByClassId.get(t.range);
    return source && destination ? { source, predicate: t.predicate, destination } : undefined;
  };
  return { current: toDr(before), proposed: toDr(after) };
}

/** A property definition as far as the "already exists" check reads it. */
export interface ExistingProperty {
  id: string;
  identifier: string;
  canonical_predicate?: string | null;
  domain_class_id?: string | null;
  range_class_id?: string | null;
}

export const NO_CATALOG =
  "The DR spec was imported without its predicate catalog; re-import it to edit triples.";

export interface TripleErrors {
  source?: string;
  predicate?: string;
  destination?: string;
  /** About the triple as a whole: it already exists, or another operation makes it. */
  triple?: string;
  /** No predicate catalog: the server refuses every edit until the DR spec is re-imported. */
  catalog?: string;
}

export function hasTripleErrors(errors: TripleErrors): boolean {
  return !!(
    errors.source ||
    errors.predicate ||
    errors.destination ||
    errors.triple ||
    errors.catalog
  );
}

/**
 * Check an edited triple the way DrRelationshipRules will: both ends are
 * imported dr_spec classes, the predicate is in the catalog, no other
 * relationship type has the triple, and no other open operation of the
 * proposal makes it. The server checks again on apply.
 *
 * Args:
 *   existing: Property definitions whose domain is the edited source class
 *   operation: The operation being edited (its target may keep its own triple)
 *   others: The proposal's other operations
 *   current: The target's current triple; a replaced delete must change it
 */
export function checkDrTriple(
  triple: DrTriple,
  spec: DrSpec,
  context: {
    existing?: ExistingProperty[];
    operation: ProposedOperation;
    others: ProposedOperation[];
    current?: DrTriple;
    /** An update's proposed triple: editing back to it applies as proposed. */
    proposed?: DrTriple;
  },
): TripleErrors {
  const errors: TripleErrors = {};
  if (!spec.predicates) errors.catalog = NO_CATALOG;
  const end = (node: string) =>
    !node ? "Required" : spec.classIdByNode.has(node) ? undefined : `No class ${node} in dr_spec`;
  errors.source = end(triple.source);
  errors.destination = end(triple.destination);
  if (!triple.predicate) errors.predicate = "Required";
  else if (/[.\s]/.test(triple.predicate))
    errors.predicate = `${triple.predicate} is not a DR predicate`;
  else if (spec.predicates && !spec.predicates.has(triple.predicate)) {
    errors.predicate = `${triple.predicate} is not in the predicate catalog`;
  }
  if (errors.source || errors.destination || errors.predicate) return errors;

  const id = drTripleId(triple);
  const { operation } = context;
  if (sameDrTriple(triple, context.current) && !sameDrTriple(triple, context.proposed)) {
    errors.triple = `${id} is the current triple. To keep it, reject the ${operation.op}.`;
    return errors;
  }
  const domain = spec.classIdByNode.get(triple.source);
  const range = spec.classIdByNode.get(triple.destination);
  const holder = (context.existing ?? []).find(
    (p) =>
      p.id !== operation.target_id &&
      p.canonical_predicate === triple.predicate &&
      p.domain_class_id === domain &&
      p.range_class_id === range,
  );
  if (holder) {
    errors.triple = `${id} already exists as ${holder.identifier}. Reject this operation instead, or pick another triple.`;
    return errors;
  }
  const producer = context.others.find((o) => {
    if (o.id === operation.id || !isAwaiting(o)) return false;
    const made = parseDrTripleId(drIdentifier(o.fields?.external_references) ?? "");
    return sameDrTriple(made, triple);
  });
  if (producer) errors.triple = `seq ${producer.seq} also produces ${id}.`;
  return errors;
}

/** The `edits[op_id]` entry for an edited triple, in Context Studio fields. */
export function drEditFields(triple: DrTriple, spec: DrSpec): Record<string, unknown> {
  return {
    canonical_predicate: triple.predicate,
    domain_class_id: spec.classIdByNode.get(triple.source),
    range_class_id: spec.classIdByNode.get(triple.destination),
  };
}

/** What DR's decisions file will say for the operation once applied (with the edit, if any). */
export function decisionPreview(
  operation: ProposedOperation,
  edited?: DrTriple,
): Omit<DrDecision, "result_entity_id"> {
  return {
    seq: operation.seq,
    op_id: operation.id,
    status: "applied",
    ...(edited
      ? {
          fields: {
            predicate: edited.predicate,
            source_spec_node_id: edited.source,
            destination_spec_node_id: edited.destination,
          },
        }
      : {}),
    reason: null,
  };
}

// ==================== Apply outcomes ====================

export interface OutcomeRow {
  operation: ProposedOperation;
  /** A reviewer's edit was applied (applied_fields set). */
  edited: boolean;
  /** A blocked delete was applied with its relationships moved or deleted (resolution set). */
  resolved: boolean;
  /** "<code>: <detail>" on a failure, else what it made or changed. */
  result: string;
}

/** The outcome of each operation an apply sent, in seq order, as they stand now. */
export function outcomeRows(proposal: ChangeProposal, operationIds: string[]): OutcomeRow[] {
  const sent = new Set(operationIds);
  return proposal.operations
    .filter((o) => sent.has(o.id))
    .map((operation) => {
      const edited = operation.status === "applied" && !!operation.applied_fields;
      const appliedIdentifier =
        operation.applied_fields?.identifier ?? operation.fields?.identifier;
      const resolved = resolutionResult(operation);
      let result: string;
      if (resolved) {
        result = resolved;
      } else if (operation.status === "failed" || operation.status === "rejected") {
        result = operation.reason ?? operation.status;
      } else if (operation.status === "applied" && operation.matched) {
        // A matched create made nothing: its result is the individual it used.
        const title = matchedAlternative(operation)?.title;
        result = `used existing ${title ?? operation.result_entity_id ?? "individual"}`;
      } else if (operation.status === "applied") {
        result =
          operation.op === "delete" && !edited
            ? "removed"
            : typeof appliedIdentifier === "string"
              ? appliedIdentifier
              : (operation.result_entity_id ?? "applied");
      } else {
        result = "not applied";
      }
      return { operation, edited, resolved: !!resolved, result };
    });
}

// ==================== Revert ====================

export interface RevertSummary {
  applied: number;
  created: number;
  updated: number;
  deleted: number;
  edited: number;
  /** Relationships applied deletes moved or deleted with their type: restored on it. */
  relationships: number;
  /** Pending or failed: rejected by the revert. */
  open: number;
}

/** What reverting the proposal undoes. */
export function revertSummary(proposal: ChangeProposal): RevertSummary {
  const applied = proposal.operations.filter((o) => o.status === "applied");
  const count = (test: (o: ProposedOperation) => boolean) => applied.filter(test).length;
  const edited = (o: ProposedOperation) => !!o.applied_fields;
  return {
    applied: applied.length,
    created: count((o) => o.op === "create"),
    // An edited delete applied as an update.
    updated: count((o) => o.op === "update" || o.op === "move" || (o.op === "delete" && edited(o))),
    deleted: count((o) => o.op === "delete" && !edited(o)),
    edited: count(edited),
    relationships: applied.reduce((sum, o) => sum + (o.resolution?.edges?.length ?? 0), 0),
    open: proposal.operations.filter(isAwaiting).length,
  };
}

/** The blocked-revert explanation in a 409, or undefined for any other error. */
export function revertConflictOf(error: unknown): ChangeProposalRevertConflict | undefined {
  if (!(error instanceof ApiError) || error.status !== 409) return undefined;
  const body = error.body as Partial<ChangeProposalRevertConflict> | undefined;
  return {
    message: typeof body?.message === "string" ? body.message : error.detail,
    blocking: Array.isArray(body?.blocking) ? body.blocking : [],
  };
}
