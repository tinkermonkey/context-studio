import type { ReviewValueFigures, ReviewValueRow } from "@/api/services/proposals";
import { REJECTION_REASONS } from "../review/reviewModel";

/** The periods the page offers: the last 30 days, or all time. */
export const RANGES = [
  { value: "30", label: "30 days" },
  { value: "all", label: "All time" },
] as const;
export type Range = (typeof RANGES)[number]["value"];

/** The `days` a range asks the server for. */
export function daysOf(range: Range): number | null {
  return range === "all" ? null : Number(range);
}

const DASH = "—";

/** A share as a whole percent; a dash when nothing was decided. */
export function percent(share: number | null | undefined): string {
  return share === null || share === undefined ? DASH : `${Math.round(share * 100)}%`;
}

/** A count per review, to one decimal; a dash without reviews. */
export function perReview(value: number | null | undefined): string {
  return value === null || value === undefined ? DASH : value.toFixed(1);
}

/** Minutes to one decimal (two under a minute); a dash when no review was timed. */
export function minutes(value: number | null | undefined): string {
  if (value === null || value === undefined) return DASH;
  return value < 1 ? value.toFixed(2) : value.toFixed(1);
}

/** USD to the cent (to a tenth of a cent under ten cents); a dash when no run recorded a cost. */
export function usd(value: number | null | undefined): string {
  if (value === null || value === undefined) return DASH;
  return value < 0.1 ? `$${value.toFixed(3)}` : `$${value.toFixed(2)}`;
}

/** What a reason code says, as the Review page offers it; "No reason given" for none. */
export function reasonLabel(code: string): string {
  if (code === "none") return "No reason given";
  return REJECTION_REASONS.find((r) => r.code === code)?.label ?? code;
}

export interface ReasonBar {
  code: string;
  label: string;
  count: number;
  /** The bar's length: this reason's count against the most given one, 0 to 100. */
  percent: number;
}

/** The rejection reasons as bars, the most given first (the server's order). */
export function reasonBars(figures: ReviewValueFigures): ReasonBar[] {
  const reasons = figures.reasons ?? [];
  const most = Math.max(0, ...reasons.map((r) => r.count));
  return reasons.map((r) => ({
    code: r.reason_code,
    label: reasonLabel(r.reason_code),
    count: r.count,
    percent: most ? Math.round((r.count / most) * 100) : 0,
  }));
}

/** A row's stable key: its origin's implementation, configuration, version and model (the server's grouping). */
export function rowKey(row: ReviewValueRow): string {
  const o = row.origin;
  return `${o.implementation_id}:${o.configuration_ref}:${o.configuration_version}:${o.model ?? ""}`;
}

/** The version line under a row's pipeline: its configuration, version and model. */
export function versionLine(row: ReviewValueRow): string {
  if (row.baseline) return "no pipeline: every element added by hand";
  const o = row.origin;
  const version = `${o.configuration_ref} v${o.configuration_version}`;
  return o.model ? `${version} · ${o.model}` : version;
}

/** One row of the by-pipeline table, its figures written out. */
export interface ValueTableRow {
  key: string;
  /** The from-scratch reviews' row: the baseline the pipelines are measured against. */
  baseline: boolean;
  name: string;
  version: string;
  reviews: number;
  kept: string;
  changed: string;
  rejected: string;
  added: string;
  minutes: string;
  cost: string;
}

/**
 * The by-pipeline table's rows, in the server's order: the from-scratch
 * baseline first, then the most reviewed.
 */
export function tableRows(rows: ReviewValueRow[]): ValueTableRow[] {
  return rows.map((row) => {
    const f = row.figures;
    return {
      key: rowKey(row),
      baseline: row.baseline,
      name: row.baseline ? "From scratch" : row.origin.implementation_id,
      version: versionLine(row),
      reviews: f.reviews,
      kept: percent(f.kept_share),
      changed: percent(f.class_changed_share),
      rejected: percent(f.rejected_share),
      added: perReview(f.added_per_review),
      minutes: minutes(f.minutes_per_kept_element),
      cost: usd(f.cost_per_review_usd),
    };
  });
}
