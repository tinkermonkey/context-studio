import { useRef, useState } from "react";
import {
  useApplyChangeProposal,
  useExportProposalDecisions,
  useRejectChangeProposal,
  useReopenProposalOperations,
  useRevertChangeProposal,
} from "@/api/hooks/proposals";
import { ApiError, isTimeout } from "@/api/client/interceptors";
import { APPLY_TIMEOUT_MS } from "@/api/services/proposals";
import type {
  ChangeProposal,
  ChangeProposalRevertConflict,
  ProposedOperation,
  RejectionReason,
  ReviewAnnotation,
} from "@/api/services/proposals";
import { useToasts } from "@/components/ui/Toast";
import { downloadJson } from "@/lib/download";
import {
  plural,
  revertConflictOf,
  splitBlocked,
  splitStale,
  type Resolutions,
} from "./decisionModel";
import {
  nearMatchHeldIds,
  nearMatchHeldNote,
  noPassageHeldIds,
  noPassageHeldNote,
} from "./sourceModel";
import { applyFailureNote, applyFailures } from "./review/reviewModel";
import { keptNote } from "./tieredModel";

export type Edits = Record<string, Record<string, unknown>>;
/** Operation id -> the alternative the reviewer chose over the plan's (recorded in gold). */
export type ChosenAlternatives = Record<string, Record<string, unknown>>;
/** Operation id -> the milliseconds the reviewer spent on it (recorded in its decision). */
export type ReviewMs = Record<string, number>;

/** Operation id -> what the reviewer notes for benchmark gold (tier, also defensible classes). */
export type Annotations = Record<string, ReviewAnnotation>;

/** What a reject records beside the operations: why, as a code, the time spent, gold notes. */
export interface RejectOptions {
  reasonCode?: RejectionReason;
  reviewMs?: ReviewMs;
  annotations?: Annotations;
}

/** How an apply ended: the server's error, or the reviewer cancelled the Apply anyway. */
export interface ApplyOutcome {
  error?: unknown;
  cancelled?: boolean;
  /** The proposal as the apply returned it. */
  proposal?: ChangeProposal;
}

interface ApplyOptions {
  edits?: Edits;
  chosenAlternatives?: ChosenAlternatives;
  /** How blocked relationship-type deletes resolve the relationships still using the type. */
  resolutions?: Resolutions;
  /** The time the reviewer spent on each operation sent. */
  reviewMs?: ReviewMs;
  /** What the reviewer notes for benchmark gold on each operation sent. */
  annotations?: Annotations;
  /** Add these outcomes to the results view instead of replacing it (a retry from it). */
  merge?: boolean;
  /**
   * The proposal's operations as they stand now, when the page has newer ones than
   * the last render (just reopened to decide again).
   */
  current?: ProposedOperation[];
}

/** An apply that includes stale operations, waiting for the reviewer to confirm Apply anyway. */
export interface ForceRequest extends ApplyOptions {
  operationIds: string[];
  settle: (outcome: ApplyOutcome) => void;
}

/** The apply or reject request in flight, and how many operations it sends. */
export interface PendingRequest {
  action: "apply" | "reject" | "reopen";
  count: number;
}

/** "Applying 105 operations…" */
export function pendingLabel({ action, count }: PendingRequest): string {
  const verb = { apply: "Applying", reject: "Rejecting", reopen: "Reopening" }[action];
  return `${verb} ${plural(count, "operation")}…`;
}

/** Reasons an edited apply leaves on the operation: the edit, not the proposal, failed. */
const EDIT_FAILURE = /^(invalid_edit|refused): /;

/**
 * The toast after a bulk accept: how many applied (and failed, if any), then
 * what it left for the reviewer. Skipped operations were never sent.
 */
export function bulkSummary(
  sent: string[],
  blocked: number,
  stale: number,
  after: ChangeProposal | undefined,
  /** Near matches (and what waits on them) left for the reviewer's choice. */
  nearMatches: ProposedOperation[] = [],
  /** Operations without a passage (and what names them) held back to accept one by one. */
  noPassage: ProposedOperation[] = [],
  /** What was skipped because it would fail at apply (applyFailureNote). */
  wouldFail?: string,
): ["success" | "info", string, string | undefined] {
  const sentIds = new Set(sent);
  const outcomes = (after?.operations ?? []).filter((o) => sentIds.has(o.id));
  const applied = outcomes.filter((o) => o.status === "applied").length;
  const failed = outcomes.filter((o) => o.status === "failed").length;
  const title =
    sent.length === 0
      ? "Nothing applied"
      : failed > 0
        ? `Applied ${applied}; ${failed} failed (see the results)`
        : `Applied ${applied}`;
  const left = [
    blocked > 0 &&
      `${blocked} still ${blocked === 1 ? "needs" : "need"} a decision (in use: choose move or drop in the inspector).`,
    stale > 0 && `${plural(stale, "stale operation")} left for Apply anyway.`,
    nearMatchHeldNote(nearMatches),
    noPassageHeldNote(noPassage),
    wouldFail,
  ].filter(Boolean);
  return [failed > 0 || sent.length === 0 ? "info" : "success", title, left.join(" ") || undefined];
}

function message(error: unknown): string {
  if (error instanceof ApiError) return error.detail;
  if (error instanceof Error) return error.message;
  return "An unexpected error occurred.";
}

/**
 * Apply, reject, revert and export one proposal. Applies return the server's
 * error instead of throwing, so an editor can show a 422 next to its fields;
 * this hook toasts it too ("Apply failed", or a timeout warning), as applies
 * skip the global mutation toast. One apply or reject runs at a time. The last apply's operation ids
 * drive the results view; a refused (409) revert is kept for the page to explain.
 */
/** Each operation's amended_at as the page shows it (null: as first proposed). */
export function amendedAtShown(
  operations: ProposedOperation[],
  operationIds: string[],
): Record<string, string | null> {
  const shown = new Map(operations.map((o) => [o.id, o.amended_at ?? null]));
  return Object.fromEntries(
    operationIds.filter((id) => shown.has(id)).map((id) => [id, shown.get(id) ?? null]),
  );
}

export function useProposalActions(proposal: ChangeProposal | undefined) {
  const { toast } = useToasts();
  const apply = useApplyChangeProposal();
  const reject = useRejectChangeProposal();
  const revert = useRevertChangeProposal();
  const reopen = useReopenProposalOperations();
  const exportDecisions = useExportProposalDecisions();
  const [lastApplied, setLastApplied] = useState<string[] | null>(null);
  const [forceRequest, setForceRequest] = useState<ForceRequest | null>(null);
  // The waiting request, claimed once: by Apply anyway or by Cancel, whichever comes first.
  const pendingForce = useRef<ForceRequest | null>(null);
  const [revertConflict, setRevertConflict] = useState<ChangeProposalRevertConflict | null>(null);
  // The edit each operation's last apply sent: the server keeps none for a failed one.
  const [lastEdits, setLastEdits] = useState<Edits>({});
  // Likewise the alternative each edited operation's last apply chose.
  const [lastAlternatives, setLastAlternatives] = useState<ChosenAlternatives>({});
  // Likewise the resolution each blocked delete's last apply sent.
  const [lastResolutions, setLastResolutions] = useState<Resolutions>({});
  const [pending, setPending] = useState<PendingRequest | null>(null);
  // Set synchronously, so a second click before the re-render can't send the same ops again.
  const inFlight = useRef(false);
  const id = proposal?.id ?? "";

  /** Run one apply or reject at a time; a request made while one runs is dropped. */
  const exclusive = async <T>(
    request: PendingRequest,
    run: () => Promise<T>,
  ): Promise<T | undefined> => {
    if (inFlight.current) return undefined;
    inFlight.current = true;
    setPending(request);
    try {
      return await run();
    } finally {
      inFlight.current = false;
      setPending(null);
    }
  };

  const send = async (
    operationIds: string[],
    forceStale: string[],
    options: ApplyOptions = {},
  ): Promise<ApplyOutcome> =>
    (await exclusive({ action: "apply", count: operationIds.length }, () =>
      sendNow(operationIds, forceStale, options),
    )) ?? { cancelled: true };

  const sendNow = async (
    operationIds: string[],
    forceStale: string[],
    {
      edits = {},
      chosenAlternatives = {},
      resolutions = {},
      reviewMs = {},
      annotations = {},
      merge = false,
    }: ApplyOptions,
  ): Promise<ApplyOutcome> => {
    const remember = <T>(previous: Record<string, T>, sent: Record<string, T>) => {
      const next = { ...previous };
      for (const opId of operationIds) {
        if (sent[opId]) next[opId] = sent[opId];
        else delete next[opId];
      }
      return next;
    };
    setLastEdits((previous) => remember(previous, edits));
    setLastAlternatives((previous) => remember(previous, chosenAlternatives));
    setLastResolutions((previous) => remember(previous, resolutions));
    // The version the page showed: the server refuses one amended since (#1624)
    const amendedAt = amendedAtShown(proposal?.operations ?? [], operationIds);
    try {
      const proposal = await apply.mutateAsync({
        id,
        data: {
          operation_ids: operationIds,
          force_stale: forceStale,
          amended_at: amendedAt,
          edits,
          ...(Object.keys(chosenAlternatives).length > 0
            ? { chosen_alternatives: chosenAlternatives }
            : {}),
          ...(Object.keys(resolutions).length > 0 ? { resolutions } : {}),
          ...(Object.keys(reviewMs).length > 0 ? { review_ms: reviewMs } : {}),
          ...(Object.keys(annotations).length > 0 ? { annotations } : {}),
        },
      });
      setLastApplied((previous) =>
        merge && previous ? [...new Set([...previous, ...operationIds])] : operationIds,
      );
      setRevertConflict(null);
      return { proposal };
    } catch (error) {
      if (isTimeout(error)) {
        toast(
          "warning",
          "Apply is taking longer than expected",
          `The page stopped waiting after ${APPLY_TIMEOUT_MS / 60_000} minutes; the server may still be applying. The operations were refreshed: check where they stand before applying again.`,
        );
      } else {
        toast("error", "Apply failed", message(error));
      }
      return { error };
    }
  };

  /**
   * Apply operations as they are (or with `edits`). Stale ones among them
   * wait for the Apply anyway confirmation instead; the rest apply then.
   * Settles once the apply does, or when the confirmation is cancelled.
   */
  const accept = async (
    operationIds: string[],
    options: ApplyOptions = {},
  ): Promise<ApplyOutcome> => {
    if (!proposal) return {};
    const { fresh, stale } = splitStale(options.current ?? proposal.operations, operationIds);
    if (stale.length > 0) {
      return new Promise((settle) => {
        const request = { ...options, operationIds: [...fresh, ...stale], settle };
        pendingForce.current = request;
        setForceRequest(request);
      });
    }
    if (fresh.length === 0) return {};
    return send(fresh, [], options);
  };

  /** The edit this operation's last apply sent, if any. */
  const lastEditOf = (opId: string) => lastEdits[opId];

  /** True when the operation's last apply was an edit, or its failure is the edit's. */
  const editFailed = (operation: ProposedOperation) =>
    operation.status === "failed" &&
    (!!lastEdits[operation.id] || EDIT_FAILURE.test(operation.reason ?? ""));

  /** True when the operation failed because its edit was refused (invalid_edit, refused). */
  const editRefused = (operation: ProposedOperation) =>
    operation.status === "failed" && EDIT_FAILURE.test(operation.reason ?? "");

  /** The resolution this blocked delete's last apply sent, if any. */
  const lastResolutionOf = (opId: string) => lastResolutions[opId];

  /**
   * Apply a failed operation again from the results: with its last edit or
   * resolution, and after the operations in fixes (a mapping failure's fixes, #1869).
   */
  const retry = (
    opId: string,
    { asProposed = false, fixes = [] }: { asProposed?: boolean; fixes?: string[] } = {},
  ) => {
    const edit = asProposed ? undefined : lastEdits[opId];
    // With an edit (a reflection's picks) or alone (a near match's existing individual).
    const alternative = asProposed ? undefined : lastAlternatives[opId];
    const resolution = asProposed ? undefined : lastResolutions[opId];
    return accept([...fixes, opId], {
      edits: edit ? { [opId]: edit } : undefined,
      chosenAlternatives: alternative ? { [opId]: alternative } : undefined,
      resolutions: resolution ? { [opId]: resolution } : undefined,
      merge: true,
    });
  };

  /**
   * Accept the operations that need no confirmation or choice: stale ones are
   * left for Apply anyway, and blocked deletes (relationships still use the
   * type) for a resolution in the inspector. Near matches and operations
   * without a passage (with what names them) are held back for the reviewer.
   * Once the apply returns, a toast says what applied and what still needs a
   * decision (never sent, so not failed).
   */
  const acceptFresh = async (operationIds: string[]) => {
    if (!proposal || inFlight.current) return;
    // A near match accepted without a choice would create a new individual: never in bulk.
    const held = nearMatchHeldIds(proposal.operations);
    // Nothing shows where an operation without a passage came from: accepted one by one.
    const unplaced = noPassageHeldIds(proposal.operations);
    // A relationship with a rejected end, or ends that don't fit its type, would fail at apply.
    const failures = applyFailures(proposal.operations);
    const chosen = operationIds.filter(
      (opId) => !held.has(opId) && !unplaced.has(opId) && !failures.has(opId),
    );
    const asked = (o: ProposedOperation) => operationIds.includes(o.id);
    const nearMatches = proposal.operations.filter((o) => held.has(o.id) && asked(o));
    const noPassage = proposal.operations.filter(
      (o) => unplaced.has(o.id) && !held.has(o.id) && asked(o),
    );
    const failing = proposal.operations.filter(
      (o) => failures.has(o.id) && !held.has(o.id) && !unplaced.has(o.id) && asked(o),
    );
    const { unblocked, blocked } = splitBlocked(proposal.operations, chosen);
    const { fresh, stale } = splitStale(proposal.operations, unblocked);
    let outcome: ApplyOutcome = {};
    if (fresh.length > 0) {
      outcome = await send(fresh, []);
      if (outcome.error || outcome.cancelled) return; // send says why
    }
    toast(
      ...bulkSummary(
        fresh,
        blocked.length,
        stale.length,
        outcome.proposal,
        nearMatches,
        noPassage,
        applyFailureNote(failing, failures),
      ),
    );
  };

  const confirmForce = async () => {
    const request = pendingForce.current;
    pendingForce.current = null;
    setForceRequest(null);
    if (!request || !proposal) return;
    const { stale } = splitStale(proposal.operations, request.operationIds);
    request.settle(await send(request.operationIds, stale, request));
  };

  const cancelForce = () => {
    const request = pendingForce.current;
    pendingForce.current = null;
    request?.settle({ cancelled: true });
    setForceRequest(null);
  };

  /** Reject operations, with an optional note, reason code and review time. */
  const rejectOperations = async (
    operationIds: string[],
    note?: string,
    options: RejectOptions = {},
  ) => {
    if (operationIds.length === 0) return false;
    const rejected = await exclusive({ action: "reject", count: operationIds.length }, () =>
      rejectNow(operationIds, note, options),
    );
    return rejected ?? false;
  };

  const rejectNow = async (
    operationIds: string[],
    note: string | undefined,
    { reasonCode, reviewMs = {}, annotations = {} }: RejectOptions,
  ) => {
    try {
      await reject.mutateAsync({
        id,
        data: {
          operation_ids: operationIds,
          note: note?.trim() || null,
          ...(reasonCode ? { reason_code: reasonCode } : {}),
          ...(Object.keys(reviewMs).length > 0 ? { review_ms: reviewMs } : {}),
          ...(Object.keys(annotations).length > 0 ? { annotations } : {}),
        },
      });
      toast(
        "info",
        operationIds.length === 1
          ? "Operation rejected"
          : `${operationIds.length} operations rejected`,
      );
      return true;
    } catch {
      return false; // the global mutation toast reports it
    }
  };

  /**
   * Reopen decided operations to decide them again (the applied relationships
   * that use one reopen with it): the proposal afterwards, or undefined when the
   * server refused (the global mutation toast says why) or another request runs.
   */
  const reopenOperations = async (operationIds: string[]) => {
    if (operationIds.length === 0) return undefined;
    return exclusive({ action: "reopen", count: operationIds.length }, async () => {
      try {
        return await reopen.mutateAsync({ id, data: { operation_ids: operationIds } });
      } catch {
        return undefined;
      }
    });
  };

  /**
   * Keep one operation of a conflict: apply it, then reject the others with
   * "conflict: kept seq N". Nothing is rejected unless it applied.
   */
  const keepConflict = async (keep: ProposedOperation, others: string[]) => {
    const outcome = await accept([keep.id]);
    if (outcome.error || outcome.cancelled) return;
    const kept = outcome.proposal?.operations.find((o) => o.id === keep.id);
    if (kept?.status !== "applied") return;
    await rejectOperations(others, keptNote(keep.seq));
  };

  const revertProposal = async () => {
    try {
      const result = await revert.mutateAsync(id);
      setLastApplied(null);
      setRevertConflict(null);
      toast(
        "success",
        "Proposal reverted",
        `${result.events_reverted} change${result.events_reverted === 1 ? "" : "s"} undone`,
      );
    } catch (error) {
      const conflict = revertConflictOf(error);
      if (conflict) setRevertConflict(conflict);
      else toast("error", "Revert failed", message(error));
    }
  };

  const downloadDecisions = async () => {
    try {
      const decisions = await exportDecisions.mutateAsync(id);
      downloadJson(`dr-decisions-${id.slice(0, 8)}.json`, decisions);
    } catch {
      // the global mutation toast reports it
    }
  };

  return {
    accept,
    acceptFresh,
    rejectOperations,
    reopenOperations,
    keepConflict,
    revertProposal,
    downloadDecisions,
    forceRequest,
    confirmForce,
    cancelForce,
    retry,
    lastEditOf,
    lastResolutionOf,
    editFailed,
    editRefused,
    /** Operation ids the last apply sent; null until one ran (or after a revert). */
    lastApplied,
    closeResults: () => setLastApplied(null),
    revertConflict,
    dismissRevertConflict: () => setRevertConflict(null),
    busy:
      pending !== null ||
      apply.isPending ||
      reject.isPending ||
      reopen.isPending ||
      revert.isPending,
    /** The apply or reject in flight, for a busy label; null when none is. */
    pending,
    exporting: exportDecisions.isPending,
  };
}

export type ProposalActions = ReturnType<typeof useProposalActions>;
