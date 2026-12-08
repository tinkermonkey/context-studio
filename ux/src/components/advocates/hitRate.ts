import type { Advocate } from "@/api/services/advocates";
import { advocatesCopy } from "./copy";

/** An advocate's hit rate over all its versions, or one persona version's. */
export type HitRate = Advocate["hit_rate"];

const copy = advocatesCopy.hitRate;

/** "67%" (real defects over judged claims), or a dash while no claim is judged. */
export function hitRatePercent(hitRate: HitRate): string {
  return hitRate.rate === null || hitRate.rate === undefined
    ? copy.none
    : `${Math.round(hitRate.rate * 100)}%`;
}

/** The judged claims by verdict: "2 real defect · 1 judgment call", zero counts left out. */
export function hitRateBreakdown(hitRate: HitRate): string {
  return copy.validities
    .filter(({ key }) => hitRate[key] > 0)
    .map(({ key, label }) => `${hitRate[key]} ${label}`)
    .join(" · ");
}
