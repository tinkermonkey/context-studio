import type { Advocate } from "@/api/services/advocates";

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
    ...overrides,
  };
}
