import type { ChipVariant } from "@tinkermonkey/heimdall-ui";
import type { Opinion, ProposalOpinions, StaleReason, Stance } from "@/api/services/advocates";

/** How each stance reads, and its chip's tone. Advice only: none of it gates a decision. */
export const STANCE_LABEL: Record<Stance, string> = {
  support: "supports",
  oppose: "opposes",
  concern: "concerned",
  no_view: "no view",
};

export const STANCE_VARIANT: Record<Stance, ChipVariant> = {
  support: "emerald",
  oppose: "rose",
  concern: "amber",
  no_view: "neutral",
};

/** The order a summary lists stances in. */
export const STANCES: Stance[] = ["support", "concern", "oppose", "no_view"];

const STALE_TEXT: Record<StaleReason, string> = {
  operation_amended: "given before the last amendment",
  operation_withdrawn: "given on an operation since withdrawn",
  proposal_changed: "given before the proposal changed",
  advocate_edited: "given by an earlier version of the advocate",
};

/** Why an opinion is stale, as one phrase for its note. */
export function staleText(opinion: Opinion): string {
  return (opinion.stale_reasons ?? []).map((r) => STALE_TEXT[r]).join("; ");
}

/** The advocate's name, else a stand-in when it no longer exists. */
export function advocateName(opinion: Opinion): string {
  return opinion.advocate_name ?? "Removed advocate";
}

/**
 * Each advocate's latest opinion in the list (they arrive oldest first): a
 * re-asked advocate speaks once on a row, and its earlier answers stay in the inspector.
 */
export function latestPerAdvocate(opinions: Opinion[]): Opinion[] {
  const latest = new Map<string, Opinion>();
  for (const opinion of opinions) latest.set(opinion.advocate_id, opinion);
  return [...latest.values()];
}

/** The opinions on each operation, by operation id (oldest first). */
export function opinionsByOperation(data: ProposalOpinions | undefined): Map<string, Opinion[]> {
  return new Map((data?.operations ?? []).map((group) => [group.operation_id, group.opinions]));
}

export interface PanelSummary {
  /** Advocates heard from, by their latest opinion anywhere on the proposal. */
  advocates: number;
  /** Their current (not stale) opinions, by stance. */
  byStance: Record<Stance, number>;
  /** Opinions that no longer speak to what is there. */
  stale: number;
  total: number;
}

/** The tally of a proposal's opinions: current ones by stance, stale ones apart. */
export function summarize(data: ProposalOpinions | undefined): PanelSummary {
  // Each advocate counts once per row: its latest answer. Earlier ones are history.
  const all = [
    ...latestPerAdvocate(data?.proposal ?? []),
    ...(data?.operations ?? []).flatMap((g) => latestPerAdvocate(g.opinions)),
  ];
  const byStance: Record<Stance, number> = { support: 0, concern: 0, oppose: 0, no_view: 0 };
  for (const opinion of all) if (!opinion.stale) byStance[opinion.stance] += 1;
  return {
    advocates: new Set(all.map((o) => o.advocate_id)).size,
    byStance,
    stale: all.filter((o) => o.stale).length,
    total: all.length,
  };
}
