# DR triage snapshots

DR's split claims and triage bench gold, copied from the `documentation_robotics`
repo's `cli/scripts/spec-enrich/data/triage/` at commit `2890207e` ("enrich:
reflection stage (sorting questions) for relationship claims"). They exist only on
DR's `wf_7c26f604` worktree branch, not on DR main, so they are pinned here.

| File | Source | Rows |
|---|---|---|
| `claims.jsonl.xz` | `claims.jsonl`, xz-compressed | 1,462 claims |
| `bench-gold.jsonl` | `bench-gold.jsonl` | 10 adjudicated claims |

`scripts/import_dr_claims.py` loads them into the `dr_spec` taxonomy, and
`tests/integration/interchange/test_dr_claims.py` imports them against the pinned
DR 0.10.0 spec snapshot.

`categories.json` is DR's triage vocabulary (`cli/scripts/spec-enrich/lib/triage-types.ts`
CATEGORIES), as a DR pipeline configuration lists it: the default configurations' categories
are neutral, so the DR golden tests configure these.

`claims.context-studio-claims.jsonl.xz` is the same 1,462 claims and 10 gold verdicts converted
into the `context-studio-claims` format (#1895; see
`documentation/features/backend/claims-file-format.md`): DR's spec ids written as the identifiers
the pinned DR 0.10.0 spec gets on import (class, relationship type, `<class>.<attribute>`), ids that
map to nothing left as they are, and each gold row as its claim's `verdict` (`adjudicated_by`
`dr-bench-gold`). It was made by resolving each DR id with `adapters/interchange/dr_claims.py`'s
`DrIdResolver`; `tests/integration/interchange/test_dr_claims.py` checks that importing it stores
what the DR importer stores, and `test_claims_file.py` imports it with no DR code.
