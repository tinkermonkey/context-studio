# Individual-extraction benchmark

> **Current state of the extraction pipelines:** [`documentation/extraction/README.md`](../../../../../../documentation/extraction/README.md). Experiments and results: [`documentation/extraction/experiments/`](../../../../../../documentation/extraction/experiments/README.md).

Extractions of ten prose documents against the Documentation Robotics (DR) schema, drafted and
checked by models (see "How they were made"). Every one was then checked by a person on the
Review page's gold mode: `edit_check` on 2026-11-18, `gitlab_architecture` and `wikimedia_enterprise`
on 2026-12-04, and the seven added on 2026-12-05 (#1968) between 2026-12-05 and 2026-12-13. The
spurious items the recorded runs proposed for `gitlab_architecture` and `wikimedia_enterprise` were
checked too (2026-12-13, see "Checking the spurious items").
They are the baseline the individual-extraction pipelines are scored against: each `gold.json`
holds every individual a careful modeller finds in its `source.md`, typed against DR, with the
passages that evidence it.

The existing quality corpus (`../individual_extraction/`) is short passages written for the test,
scored as triples. This benchmark is the opposite end: real documents (most of them 2,000 to
9,000 words; one is a short page of about 400) that describe software from different points of view, run through the same path a user's source
takes (chunking, boilerplate skipping, merging, proposing), and scored on the individuals that
reach the review queue.

## The documents

| id | split | perspective | source | licence | individuals (core) | relationships |
|---|---|---|---|---|---|---|
| `gitlab_architecture` | dev | engineering | [GitLab architecture overview](https://docs.gitlab.com/development/architecture/) | CC BY-SA 4.0 | 147 (63) | 83 |
| `edit_check` | dev | product | [Edit check](https://www.mediawiki.org/wiki/Edit_check), MediaWiki.org | CC BY-SA 4.0 | 73 (39) | 45 |
| `wikimedia_enterprise` | dev | platform | [Wikimedia Enterprise](https://meta.wikimedia.org/wiki/Wikimedia_Enterprise), Meta-Wiki | CC BY-SA 4.0 | 115 (38) | 55 |
| `software_design_pattern` | dev | patterns | [Software design pattern](https://en.wikipedia.org/wiki/Software_design_pattern), Wikipedia | CC BY-SA 4.0 | 20 (12) | 8 |
| `software_architecture` | dev | patterns | [Software architecture](https://en.wikipedia.org/wiki/Software_architecture), Wikipedia | CC BY-SA 4.0 | 86 (40) | 43 |
| `aosa_llvm` | dev | patterns applied | [LLVM](https://aosabook.org/en/v1/llvm.html), Chris Lattner, *The Architecture of Open Source Applications* | CC BY 3.0 | 89 (26) | 43 |
| `mastodon_overview` | dev | engineering | [Mastodon: Technical overview](https://docs.joinmastodon.org/dev/overview/) | CC BY-SA 4.0 | 20 (13) | 8 |
| `mastodon_scaling` | dev | operations | [Mastodon: Scaling up your server](https://docs.joinmastodon.org/admin/scaling/) | CC BY-SA 4.0 | 78 (34) | 39 |
| `microservices` | holdout | pattern trade-offs | [Microservices](https://en.wikipedia.org/wiki/Microservices), Wikipedia | CC BY-SA 4.0 | 73 (40) | 33 |
| `activitypub` | holdout | protocol specification | [ActivityPub](https://www.w3.org/TR/2018/REC-activitypub-20180123/), W3C Recommendation | W3C Software and Document License (2015) | 135 (71) | 38 |

`wikimedia_enterprise` was the holdout until 2026-12-05; it moved to dev because it had been used
in prompt work. The holdout documents' gold is drafted and checked like the rest, but their
item-level misses are never read during prompt work: only their scores.

Each `gold.json` records the source URL, the revision, the retrieval date, the licence and the
attribution under `document`; `activitypub/NOTICE.md` carries the notice its licence requires. The
`source.md` files are adaptations. GitLab's and the two Mastodon pages are the upstream markdown with
link targets (and, for Mastodon, front matter and site shortcodes) removed. The wiki pages and the
LLVM chapter were converted from their rendered HTML, keeping headings, lists, tables and code, and
dropping navigation, infoboxes, figures, footnote and citation markers and the See also, References
and External links sections (for Wikimedia Enterprise also the press-clippings list; the Edit check
staff list was left out). ActivityPub lost its editors and authors list, table of contents,
acknowledgements and references. Under the share-alike licences, the adapted texts and the
extractions made from them carry the same licence. The Mastodon documentation site states CC BY-SA
4.0; its repository's LICENSE file is the GFDL 1.3.

Wikipedia's *Architectural pattern* article, the one first picked, has been a redirect to
*Software architecture* since June 2026, so the benchmark uses that article.

The documents cover four kinds of writing: patterns in the abstract (design patterns, software
architecture), patterns applied to one project (LLVM), the merits of one pattern against another
(microservices), and one system in detail as a related pair (Mastodon's documentation and the
ActivityPub protocol it implements). Together they use 68 of DR's 193 classes (836 individuals, 376 of them core, and 395
relationships), most in the
motivation, application, technology and business layers, with smaller amounts of api, security,
ux, apm, data-model, data-store and product. Navigation has no coverage and testing almost none;
DR extracts those from code.

**DR has no class for a pattern or style.** The pattern documents show it most: their catalogued
patterns (Singleton, Observer, Circuit Breaker, Layered), named methods (ATAM, C4) and the patterns
Mastodon applies (MVC) are in `excluded[]` with the reason "no DR class fits". A concept a document
defines at length (a design pattern, an architecture style, microservices) is typed
`motivation.meaning`, with `motivation.principle` acceptable where a team could adopt it. Named
configuration settings (Mastodon's environment variables) are excluded the same way.

## The schema they were made against

`dr_spec.bundle.json.xz` is the DR taxonomy as it stood in the workspace when the extractions
were made (DR spec 0.11.0, commit a06f0564), exported as a schema-only Context Studio bundle:
layers, classes with their definitions and attributes, predicates and the valid relationship
types. Gold files are validated against it, and the offline replay builds its ontology from it,
so a pipeline is prompted with the same definitions the extractions were judged by. Refresh it
with `GET /api/v1/interchange/bundles/<taxonomy id>?schema_only=true`.
When the DR spec moves, re-check the gold types against the new definitions before trusting
scores (a renamed or split class changes what "correct" means).

## What a gold file holds

- `individuals[]`
  - `key`: stable id within the file
  - `title`, `aliases`: the names a run may give it
  - `class`: the DR type a careful modeller would choose
  - `acceptable_classes`: other types that are defensible where DR leaves a judgment call. A run
    that picks one is typed correctly.
  - `tier`: `core` when the document names the element and says what it is or does, or lists it in
    its main inventory (GitLab's component table, Edit check's outcome tables); `supporting` when
    it is named only in a diagram, a table cell, an example or in passing, or when the title had to
    be written from a statement. Where two items sit in the same list, the one the document treats
    at more length is core.
  - `description`: one sentence, in our words
  - `data`: values for the class's attributes, only where the text states them, in words or by
    an unmistakable marker (see "Attribute values")
  - `data_evidence`: for each value in `data`, the passage that states it (`quote`, `start`,
    `end`) and, once a person has confirmed it in an attribute check, `checked`
  - `evidence[]`: verbatim passages, with character offsets into `source.md`
  - `checked`: `{"by", "at", "proposal"}` once a person has confirmed it in a gold check (see
    "Checking the gold" below; `proposal` is the check's proposal); absent while only models
    have looked at it. Scoring ignores it.
- `relationships[]`: `source`, `predicate`, `target` (keys), `tier`, `evidence[]`, and `checked`
  as for individuals. Only
  relationships the text states, each a valid type in the schema. They are the plainly stated
  ones, not every relationship a run could correctly derive (GitLab's diagrams alone have about a
  hundred edges), so relationships are scored on recall only.
- `excluded[]`: things the text names that were left out on purpose, with the reason. A run that
  extracts one is counted separately from a run that invents something.

### Rules the extractions follow

1. An individual is a named fact about the system the document describes, or its immediate
   context: its users, the organisations and the external systems it works with. Prior art, press,
   named people, link lists and navigation are out.
2. One individual per thing, typed by its main sense in this document. Where the same name is
   used for two things (GitLab Pages the component and the feature), the other reading goes in
   `acceptable_classes`.
3. Third-party software the team runs but did not write is `technology.systemsoftware` (Puma,
   Sidekiq, PostgreSQL); software the team wrote is an application component.
4. Goals, requirements, principles, drivers, findings and outcomes are individuals when the text
   states them as such. Their title is a short paraphrase; the statement is the evidence. What a
   component does, taken from its one-line description, is not a separate individual.
5. A product measure with a name and a definition (revert rate, edit completion rate) is an
   `apm.metricinstrument`; DR links it to what it measures with `measures-outcome`.
6. Named policies an organisation adopts are `motivation.constraint`, not `security.securitypolicy`
   (which is a set of access rules).
7. A risk stated in general ("risk of PHI escape", "LLVM may grow less nimble") is a
   `motivation.driver`; a specific problem, weakness or gap that puts something at risk ("one Redis
   instance can take the whole server down") is a `motivation.assessment`, linked `associated-with`
   to the driver it threatens where the text names one (the reviewer's rule, 2026-12-13).

### Attribute values

`data` holds a value for a class attribute only where the document states it, in words or by
an unmistakable marker (a status table, a heading such as "Risks", a Mermaid label), judged over
the whole document (#2084). A value is never guessed from the individual's title or from what is
usual, an enum value is one of the attribute's allowed values exactly, and an attribute two
values fit equally is left out. Object and list attributes and prose ones (`documentation`,
`description`, `summary`, `examples`, `example`) are not recorded: they are not scored.
The values were drafted twice by models, one pass seeing the earlier, looser values and one not;
where the passes differed a third pass decided, and a person then checked each value in the app
(see "Checking the attribute values").

## How they were made

Three passes per document, in November 2026 for the first three and on 2026-12-05 for the other
seven: a first extraction by Claude (Fable 5.2) working from
the DR definitions; an independent pass in which a second reviewer extracted blind from the source
and the definitions and then compared; and an adjudication of every difference against the
definitions. The second pass removed duplicates (personas the text never separates), items that
were prior art or link text, and relationships that were inferred rather than stated, and added
what the first pass missed. No pipeline output was used to decide what is an individual or how it
is typed. For the seven added in December the first pass was Claude Fable 5.2, the blind pass and
the adjudication Claude Opus 5.5, and a last pass made the three pattern documents type defined
concepts the same way. After the first baseline run, seven aliases were added to `gitlab_architecture` for names
the document itself uses and the run had picked ("Community Edition (CE)", "GitLab self-monitoring:
Grafana"), so that a run is not marked wrong for using the document's wording.

For the first three, a person then checked every element of each file in the Review page's gold mode and the verdicts
were written back (see "Checking the gold"): `edit_check` on 2026-11-18, the other two on 2026-12-04.
The person changed little. In `gitlab_architecture` one individual got another class; in
`wikimedia_enterprise` three individuals were excluded, one item was split in two and a relationship
went with the excluded ones. Every individual and relationship now carries a `checked` mark.

The seven added on 2026-12-05 were checked the same way:

- `aosa_llvm`: five individuals got another class. The three graphics and media products LLVM is
  built into (Apple's OpenGL stack, Adobe After Effects, OpenCL) became
  `technology.systemsoftware`, the linker became `application.applicationcomponent`, and the risk
  that LLVM grows less nimble became `motivation.driver`. Two relationships the new classes no
  longer allow were rejected (the risk influences reconsidering decisions; the linker accesses
  bitcode), though the reviewer judged both links real: the schema has no way to say them.
- `activitypub`: five endpoint and key properties of an actor (`proxyUrl`, the OAuth authorization
  and token endpoints, `provideClientKey`, `signClientKey`) became
  `data-model.schemaproperty`, and "Client to server protocol" was excluded: it still describes
  ActivityPub, not a separate thing.
- `mastodon_overview`: the development, production and test environments became
  `technology.node` rather than configuration artifacts.
- `mastodon_scaling`: accepted as drafted.
- `software_architecture`: "Last responsible moment" became `motivation.driver`, two items were
  retitled (the old titles kept as aliases), and the two links from delaying decisions to the
  principles that answer it were rejected.
- `software_design_pattern`: the ten pattern categories typed `motivation.meaning` (creational,
  structural, behavioral, concurrency patterns and the like) were excluded as a schema gap, and the
  reviewer added two `motivation.meaning` individuals for what a design pattern is. 20 individuals
  remain, from 28.
- `microservices` (holdout): six individuals edited, the counts unchanged.

On 2026-12-13 the spurious items of `gitlab_architecture` and `wikimedia_enterprise` were checked
(see "Checking the spurious items"). Of 45 and 46 candidates, 14 and 15 were another name for a
gold element and became its aliases, 29 and 26 became new supporting individuals, and 2 and 5 were
excluded. The new individuals are mostly the small things a careful first reading skips (log files,
init scripts, Rake tasks, the policy lines of the Wikimedia page). A few of them read as near
duplicates of each other (two requirements for S3-compatible object storage; three constraints
that the business model must not conflict with Wikimedia's values), or of a label gold excludes.
On 2026-12-14 the person folded each such set into one individual, the other titles becoming its
aliases (#2155; see "Folding near duplicates"): 5 of 6 sets in `gitlab_architecture` and all 11 in
`wikimedia_enterprise`, which leaves 147 and 115 individuals. Six excluded labels became aliases.
The two Rake tasks (`gitlab:check`, `gitlab:env:info`) stay separate from "Maintenance Rake tasks".

They are a careful reading, not a ruling: where a run's "spurious" prediction turns out to be
something the document does say, fix the gold file (and note it in the commit) rather than tune a
pipeline toward the omission.

## Using them

From `local-server/`, with the server running:

```bash
python scripts/extraction_benchmark.py validate
python scripts/extraction_benchmark.py load                      # datasets bench-* in the DR taxonomy
python scripts/extraction_benchmark.py run --document edit_check --spend   # calls the LLM
python scripts/extraction_benchmark.py score --document edit_check --proposal <proposal id>
```

`load` puts a gold extraction into the workspace as a dataset (`bench-<id>` with dashes, such as
`bench-gitlab-architecture`): the source document, then one applied proposal
whose operations carry the passages, so every individual shows where it came from. `run` extracts
the document into a fresh `bench-run-*` dataset with a pipeline configuration and scores the
proposal it produces; the proposal stays pending in the review queue.

Scoring is in `tests/integration/pipelines/_harness/benchmark.py`: recall (all and core),
precision, type accuracy, typed F1, relationship recall, a breakdown by layer, and the lists
behind them (missed, mistyped, spurious, duplicates, known distractors). The rules:

- A prediction finds a gold individual by its title or an alias; a prediction typed as a
  statement that names no gold individual can also find a gold statement by its passage, and
  those pair so that as many statements as possible are found. The scores do not depend on the
  order of the predictions.
- A found individual is typed correctly when every class the run gave it, under any of its
  names, is the gold class or an acceptable one. The right class with a wrong one beside it is
  mistyped, on one prediction or split over two that name the same individual: it would be
  created in both. `type_accuracy_any` reports how many had an accepted class among those given,
  to tell hedged typing from wrong typing.
- When two predictions name the same gold individual ("GitLab Runner" and "Runner"), the one
  under its title finds it and the other is a duplicate. Duplicates are listed, and left out of
  precision: gold sometimes joins what a run may defensibly extract apart ("Link check and
  Reference reliability"). Their classes still count toward the typing rule above.
- A relationship's ends are resolved by any name of an individual the run found, so a
  relationship stated under an alias counts. A title the run gave to two found statements names
  neither.
- Attribute values (#2084) are compared on found individuals only, using the prediction that
  found each one; of several predictions that name one individual, only that one's values are
  read. Any text value, an enum or date included, matches ignoring case and runs of whitespace;
  a boolean or number matches exactly (a boolean is never a number). For an enum that is the same
  as exact: gold's value must be one of the allowed values (`validate`), and the fill stage leaves
  out any value that is not one. Object, list and prose attributes are not scored. `attribute_precision` is the correct values over the values the run set on found
  individuals, so a value gold lacks counts against it; `attribute_recall` is the correct values
  over gold's values on found individuals, so a value left unset counts against it;
  `attribute_recall_all` is over every gold value, found or not. Values on spurious predictions
  are counted (`predicted_values_unmatched`), not scored. `attribute_errors` lists each wrong,
  missing or extra value. Over several documents the attribute measures are pooled (their counts
  summed, then divided), not averaged, so a document with no values to score adds no zero.

Offline, `scripts/benchmark_replay.py` scores one target on these documents from recorded LLM
responses: an implementation of individual extraction with one of its configurations
(`--implementation`, `--configuration`, each defaulting through the pipeline registry). Three
targets are recorded: `default` with `extraction-openrouter-default` (Gemini 3 Flash,
`cassettes/extraction_benchmark/`), `find_then_type` with `extraction-find-then-type` (Claude
Haiku 5.5, `cassettes/extraction_benchmark_find_then_type/`) and `single_call`, the type's default
implementation, with `extraction-single-call` (Claude Opus 5.5,
`cassettes/extraction_benchmark_single_call/`); `--all` replays all three. The variant
tournament ends with the same pass for the target it is given, and
`tests/integration/pipelines/test_extraction_benchmark_replay.py` replays every set in CI, so a
change that makes one stale fails until it is recorded again. See `experiments/README.md`.

## Checking the gold

A person checks a gold file on its proposal page in the app (gold mode), and the verdicts are written back to it:

```bash
python scripts/extraction_benchmark.py check --document edit_check
# review the proposal it prints at /app/proposals/<id>
python scripts/extraction_benchmark.py write-gold --document edit_check --proposal <id>
python scripts/extraction_benchmark.py validate --document edit_check
python scripts/benchmark_replay.py --all          # re-score the recorded runs, free
python scripts/benchmark_external.py replay       # re-score the head-to-head's saved takes
```

`check` loads the gold file as one unapplied proposal in a new dataset `gold-check-<document>`
(it refuses if that dataset exists), with `source.md` as its source: an individual create per
individual (named by its gold key) and a relationship create per relationship, each with its
passages. Every operation must come back pending; if the taxonomy's approval policy applied
some, `check` stops and says so (revert that proposal, delete the dataset, change the policy).
In review:

- **Accept** an element that is right: `write-gold` marks it `checked`.
- **Accept with a different class** when another is better: `class` is replaced; the old class
  goes to `acceptable_classes` only if it is marked also defensible, and `data` values the new
  class has no attribute for are dropped (each is reported). Gold gives an element one class: a
  second class is reported and not written. A corrected title replaces `title` and the old one
  becomes an alias.
- **Tier** and **also defensible** classes, noted on any decision, set `tier` and join
  `acceptable_classes`.
- **Reject** what is not an element: it moves to `excluded` with the note (or the reason code),
  and the relationships that use it go too. To merge two elements, reject one as a duplicate
  with a note.
- **Split** an element that names several: each part is added as a new individual and the
  element is excluded as split. When a part keeps the element's title (or an alias), the element
  stays as that part instead (it was right, only incomplete): it takes the part's class and title,
  is marked checked, and is not excluded; only the other parts are added. Its relationships take
  the verdict on the copy carried to that part; one carried only to other parts is removed, and
  write-gold notes it so you can add it to them by hand.
- **Add** what the text says and gold lacks: a new individual with the selected passage as its
  evidence and the tier noted (supporting when none is), marked checked.
- Relationships: accepted ones are marked checked (and take a tier noted on them), rejected ones
  removed.

Only a person's decision is a verdict: anything left undecided stays as it was, so a check can be
written back in parts, and running `write-gold` again writes nothing twice. A reverted check is
refused (its revert rejects what was undecided, which is no verdict). If `gold.json` changed since
`check` loaded it, `write-gold` warns and writes onto the file as it is. `write-gold`
rewrites `gold.json` in place, keeping its formatting and key order, then validates it; if the
result is invalid (a new class with no relationship type for a relationship that uses it, say)
it leaves the file as it was and lists the problems, each with the operation behind it to reject
or change. Re-score after writing: the recorded runs'
scores move with the gold, not with any new LLM call.

### Checking the spurious items

The recorded runs propose things that match nothing in gold, and some of them may be things gold
missed. Once a document's gold check is written back, they are checked the same way, in the app:

```bash
python scripts/extraction_benchmark.py check --document gitlab_architecture --spurious
# review the proposal it prints at /app/proposals/<id>
python scripts/extraction_benchmark.py write-gold --document gitlab_architecture --proposal <id>
```

`check --spurious` scores every recorded run of the document (the committed recordings, replayed,
and the head-to-head's saved takes: arm A takes 2 and 3, B, B-haiku, B-sonnet and R1; see
`scripts/benchmark_spurious.py`), takes each prediction the scorer counts as spurious, and
deduplicates them by name. It proposes the ones at least two runs agree on (`--min-runs 1` adds
the ones a single run proposed) into the document's `gold-check-<document>` dataset, beside the
checked gold elements already there: each with the title and class the runs gave it most often,
the earliest passage they cited, and a note of which runs proposed it. Gold elements whose name
shares most of its words, or whose passage it shares, are offered as near matches. It refuses
while a gold check or candidates proposal in that dataset is still open, or reviewed but not
written back. On the Gold page the proposal is marked
"spurious candidates". In review:

- **Accept** one gold lacks: a new individual with its passage as evidence and the tier noted
  (supporting when none is), marked checked. Accept it with another class to change its class.
- **Accept it as a near match** when it is another name for that gold element: its title
  becomes an alias of the element, so the runs that use it find the element.
- **Reject** what is not an element: it moves to `excluded` with the note (or the reason code).
  A title with " / " in it is not written (an excluded label reads " / " as two names), and
  `write-gold` says so: add it by hand.

Accepted or rejected, a candidate is no longer spurious, so running `check --spurious` again
after `write-gold` proposes only the ones still undecided.

### Folding near duplicates

Gold can hold two individuals that say nearly the same thing, or an individual and an excluded
label that name the same thing. A run that finds one of them is then scored as missing the other
(or as a distractor). Each such set is proposed with one individual to keep, and a person decides
it in the app:

```bash
python scripts/extraction_benchmark.py check --document gitlab_architecture --duplicates sets.json
# review the proposal it prints at /app/proposals/<id>
python scripts/extraction_benchmark.py write-gold --document gitlab_architecture --proposal <id>
```

`sets.json` is `{"sets": [{"keep": key, "merge": [key, ...], "excluded": [label, ...], "why":
text}]}`. `check --duplicates` puts each kept individual in the document's `gold-check-<document>`
dataset (an applied proposal of its own that write-gold never reads), then proposes each
individual to fold in as its gold element, and each excluded label as a candidate, with the kept
individual as its one near match and the reason in its note. In review:

- **Use existing** on an individual folds it into the kept one: its title and aliases become
  aliases, and its relationships move. A class noted as also defensible joins the kept
  individual's `acceptable_classes`.
- **Use existing** on an excluded label makes it an alias of the kept individual, and the label
  is no longer excluded. A label's " / " separates names, so each name in it is a candidate of
  its own, and only the names folded in stop being excluded.
- A tier noted on a name folded in is not written (the kept individual keeps its own); write-gold
  says so in a note.
- **Accept as new** keeps an individual apart (marked checked); **reject** excludes it, or
  leaves an excluded label as it was.

### Checking the attribute values

Each value in `data` is checked against the passage gold records for it (`data_evidence`):

```bash
python scripts/extraction_benchmark.py check --document edit_check --attributes
# review the proposal it prints at /app/proposals/<id>
python scripts/extraction_benchmark.py write-gold --document edit_check --proposal <id>
```

`check --attributes` works in a dataset of its own, `gold-attributes-<document>`. On first use
it is made with the source and the gold individuals (titles and classes, no values), applied.
It then proposes one update per individual with unchecked values, setting them, with the
passage for each (a proposal changes an individual's values once). In review:

- **Accept** an update whose values the passages state: each value is marked `checked`.
- **Reject** an update with a wrong value, noting the right value and any to keep: write-gold
  removes its values and prints the note, and the corrections are written into `data` by hand
  (with a `checked` naming the proposal). The review page offers no edit of a value on an update;
  an edit made through the API (`applied_fields.data_properties`) is written, checked.

Running `check --attributes` again proposes only the values still unchecked.

