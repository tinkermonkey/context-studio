# Claims file format (`context-studio-claims`)

A claim is one atomic statement about a taxonomy, split from a reviewer's or a
maintainer's note: "the `name` attribute of `business_actor` should be
required". Context Studio stores claims per taxonomy, triages them with a
decision model, and keeps a person's verdict on a claim as benchmark gold. A
claim changes nothing in the taxonomy; changes come from proposals.

The claims file is how a client hands Context Studio its claims without
calling the API one request at a time, and without knowing the workspace's
internal ids. It carries what the claims API (`POST
/api/taxonomies/{id}/claims` and the verdict `PUT`) carries, with entities
named by identifier.

The idea of splitting review notes into atomic, separately judged claims
follows Documentation Robotics' spec enrichment triage, the first client to
use it; the format itself names nothing specific to that client.

## The file

JSONL, UTF-8: one JSON object per line. The file may be xz-compressed
(`.jsonl.xz`). The first line is a header, every other line is a claim.

### Header

```json
{"format": "context-studio-claims", "version": 1, "taxonomy": "house", "source": "house-review"}
```

| Field | Required | Meaning |
|---|---|---|
| `format` | yes | Always `context-studio-claims` |
| `version` | yes | `1` |
| `taxonomy` | yes | The identifier of the taxonomy the claims are about. It must already be in the workspace |
| `source` | no | Who wrote the file, for the reader |

### Claim

```json
{"key": "note-7#1", "note_ref": "note-7", "note_source": "reviewer",
 "text": "BusinessActor's name attribute should be required.",
 "subject": "business_actor", "affected": ["business_actor", "business_actor.name"],
 "category_hint": "attribute",
 "verdict": {"validity": "real_defect", "severity": 2, "fix_scope": 1,
             "rationale": "Every actor has a name.", "adjudicated_by": "house-review"}}
```

| Field | Required | Meaning |
|---|---|---|
| `key` | yes | Stable within the taxonomy, conventionally `<note_ref>#<n>`. Importing a claim with a key the taxonomy already has replaces it |
| `note_ref` | yes | The note the claim was split from, in the client's own ids |
| `note_source` | yes | `maintainer` or `reviewer` |
| `text` | yes | The claim, in a sentence or two |
| `note_text` | no | The whole note |
| `subject` | no | The entity the note was about, by name (below) |
| `affected` | no | The entities the claim names, by name |
| `category_hint` | no | The splitter's guess at a category, in the client's vocabulary |
| `proposed_change` | no | The change the note suggests, if it suggests one |
| `verdict` | no | A judgment of this claim (below) |

Unknown fields are refused, so a typo doesn't vanish silently.

### Naming entities

`subject` and each `affected` entry name an entity of the file's taxonomy:

- a taxonomy, concept scheme, class or relationship type by its identifier
  (`business_actor`, `actor_serves_role`);
- an attribute as `<class identifier>.<attribute identifier>`
  (`business_actor.name`).

These are the identifiers a Context Studio bundle export uses. A name that
matches nothing in the taxonomy is kept on the claim as an unresolved
reference, never dropped, so the claim still says what it was about. An
unresolved `subject` leaves the claim without a subject and leads its
unresolved references.

### Verdict

| Field | Required | Meaning |
|---|---|---|
| `validity` | yes | `real_defect`, `works_as_designed`, `judgment_call` or `out_of_scope` |
| `adjudicated_by` | yes | Who judged it: a person, or a named gold set |
| `category` | no | In the client's vocabulary |
| `severity` | no | 0 cosmetic, 1 minor, 2 significant, 3 blocking |
| `fix_scope` | no | 0 wording, 1 additive, 2 breaking, 3 roadmap |
| `rationale` | no | Why |

## Importing

```bash
cd local-server
python scripts/import_claims.py path/to/claims.jsonl
```

The script prints how many claims it stored, how many names matched no
entity (and which), and how many verdicts it recorded. Re-importing a file
replaces its claims by key. A replaced claim keeps its triage and verdict
only if its text is unchanged; if its text changed and it had been triaged or
judged, it stays as a superseded claim and the new text is a new claim under
the same key. A line's verdict is recorded on the claim, except over a verdict
someone else gave, such as a person's in the app. A note's text is stored once,
however many lines carry it.

## What a claim keeps

A claim reads one of six states: `open` (untriaged), `triaged`, `judged` (a
person's verdict: a real defect), `resolved` (an applied proposal operation
names it), `not_a_defect` (a person judged it works as designed, a judgment
call or out of scope) or `superseded` (a later split of its note no longer
produced it). Only `superseded` is stored. The claims list routes
(`GET /api/taxonomies/{id}/claims`) and the MCP `list_claims` tool show the
claims still needing attention (open, triaged and judged) unless `state`
asks for one state or `all`.

A claim never loses a judgment. Changing or clearing a verdict keeps the earlier
one in the claim's verdict history (who, when, what; a clearing is a line with
no validity). A forced re-split deletes only the claims it dropped that were
never triaged, judged or resolved; the others stay, superseded, pointing at the
run of the re-split. Triage keeps only its latest answer.

The claims API exports a taxonomy's claims as JSONL too
(`GET /api/taxonomies/{id}/claims/export`), one stored claim per line with
its ids, state, triage, verdict, verdict history and supersession. It carries
every claim, superseded ones included, unless `state` says otherwise, so a
taxonomy's claims travel and back up as one file. That export is a record of
the workspace, not a claims file. It submits back as it is
(`POST /api/taxonomies/{id}/claims` with `{"claims": [...]}`): a line with
`superseded_at` is restored as a superseded claim with its verdict and verdict
history, a claim new to the workspace keeps the history it carries, and a claim
already there is left as it is, so submitting an export again changes nothing.
Triage and resolution belong to the workspace and do not travel, and a line's
entity ids are the source workspace's: a subject id this taxonomy lacks is
refused, and an affected id it lacks moves to the claim's unresolved refs.

## Categories

Categories are the client's vocabulary, not part of the format. A triage
run (`claim_triage`) and a split run (`notes_to_claims`) use the
`categories` their configuration lists, as `category: when it applies`. The
default configurations carry a neutral set that suits any taxonomy:
`definition`, `attribute`, `missing_attribute`, `overlap`, `relationship`,
`missing_relationship` and `other`. A client with its own vocabulary creates
a pipeline configuration that lists it.

A person's verdict is gold for the triage, so it is given in the same
vocabulary. `GET /api/claims/{claim_id}/categories` returns the categories a
claim's verdict may take: those of the configuration its triage run used; for
a claim no run triaged (not yet triaged, or triaged by an import), those of the
run behind the taxonomy's most recently triaged claim; else the default set.
The claims page's verdict form offers them, with any category the claim
already carries.
