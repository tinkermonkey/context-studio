import type { Advocate, Opinion } from "@/api/services/advocates";

/** An advocate as the API returns it, with test defaults. */
export function createAdvocate(overrides: Partial<Advocate> = {}): Advocate {
  return {
    id: "adv-1",
    name: "Senior Ontologist",
    constituent: "the people who curate this taxonomy",
    perspective: "Cares about **clear definitions** and consistent hierarchies.",
    stated_bar: null,
    configuration_ref: null,
    version: 1,
    digest: "0123456789abcdef0123",
    retired: false,
    retired_at: null,
    created_at: "2026-12-01T10:00:00Z",
    updated_at: "2026-12-01T10:00:00Z",
    hit_rate: {
      judged: 0,
      real_defect: 0,
      works_as_designed: 0,
      judgment_call: 0,
      out_of_scope: 0,
      rate: null,
    },
    version_hit_rates: [],
    ...overrides,
  };
}

/** An advocate's opinion as the API returns it, with test defaults. */
export function createOpinion(overrides: Partial<Opinion> = {}): Opinion {
  return {
    id: "opn-1",
    advocate_id: "adv-1",
    advocate_name: "Senior Ontologist",
    advocate_version: 1,
    advocate_digest: "0123456789abcdef0123",
    run_id: "run-1",
    operation_id: "op-rename",
    seq: 1,
    stance: "support",
    rationale: "The new name matches how the taxonomy already reads.",
    cited_ids: [],
    suggested_change: null,
    tool_calls: [],
    created_at: "2026-12-04T10:00:00Z",
    stale: false,
    stale_reasons: [],
    ...overrides,
  };
}
