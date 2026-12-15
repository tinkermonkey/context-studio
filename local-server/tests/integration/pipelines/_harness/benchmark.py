"""
Scoring an individual-extraction run against a hand-made benchmark extraction.

A benchmark document (tests/integration/fixtures/pipelines/extraction_benchmark/
<doc>/) is a prose source plus `gold.json`: every individual a careful modeller
finds in it, typed against the Documentation Robotics schema, with the passages
that evidence each one. See that directory's README for how the gold files were
made and what their fields mean.

Scoring answers four questions about a run:

- Did it find the individuals? (recall over the gold set, and over its `core`
  tier: the ones the document names and describes)
- Is what it found real? (precision; a prediction that matches nothing in gold
  is spurious, one that matches a gold `excluded` entry is a known distractor)
- Did it type them correctly? (the gold type, or one of the types gold lists as
  acceptable where the schema leaves a judgment call)
- Did it state the relationships? (recall over the gold relationships, and
  over those whose two ends it found; precision is a lower bound, because gold
  relationships are the plainly stated ones, not all the correct ones)
- Did it set the attribute values the text states? (precision and recall of
  the values on the gold individuals it found, #2084)

A predicted individual matches a gold individual by name (title or alias,
ignoring case, markdown and a plural ending; deliberately not the pipeline's
own merge key, which is part of what is being measured). A gold individual that states
something (a goal, requirement, finding: the motivation layer) has no name in
the text, so it also matches a motivation-layer prediction whose passage
overlaps its evidence, or whose title is drawn from that evidence.
"""

from __future__ import annotations

import json
import lzma
import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

GOLD_FORMAT = "extraction-benchmark/1"
BENCHMARK_DIR = (
    Path(__file__).resolve().parents[2] / "fixtures" / "pipelines" / "extraction_benchmark"
)
# The DR taxonomy the gold files were made against, as a schema-only Context Studio bundle.
SCHEMA_BUNDLE = "dr_spec.bundle.json.xz"

TIERS = ("core", "supporting")
# A gold item's record that a review found the schema needs to change for it
# (#2131), as write-gold writes it from the decision: what needs to change, the
# claim that keeps it in the workspace, and how it would be typed once it has.
SCHEMA_CHANGE_KEY = "schema_change"
SCHEMA_CHANGE_FIELDS = frozenset({"text", "claim_key", "intended_class"})
# Which documents a refinement loop optimises on, and which only vetoes (never selects).
# wikimedia_enterprise was the holdout until 2026-12-05 (#1968); it had been used in prompt work.
DEV_DOCUMENTS = (
    "aosa_llvm",
    "edit_check",
    "gitlab_architecture",
    "mastodon_overview",
    "mastodon_scaling",
    "software_architecture",
    "software_design_pattern",
    "wikimedia_enterprise",
)
HOLDOUT_DOCUMENTS = ("activitypub", "microservices")
# The layer whose individuals are statements rather than named things.
STATEMENT_LAYER = "motivation"
# Share of the shorter passage two passages must have in common to be the same passage.
MIN_PASSAGE_OVERLAP = 0.5
# Share of a predicted title's words that must come from a gold passage, and the fewest words.
MIN_TITLE_COVERAGE = 0.7
MIN_TITLE_WORDS = 3

# Attributes whose values are prose (a description in other words), never
# scored; object- and array-valued attributes are not scored either (#2084).
UNSCORED_ATTRIBUTES = frozenset({"documentation", "description", "summary", "examples", "example"})

_PUNCTUATION = re.compile(r"[`*_\"“”()\[\]{}<>]")
_APOSTROPHES = re.compile(r"['‘’ʼ´]")
_TRAILING = ".,;:"
_WORD = re.compile(r"[a-z0-9]+")
_STOPWORDS = frozenset(
    (
        "a an and are as at be by for from in is it its of on or that the their this to will with"
    ).split()
)


def layer_of(class_ref: str) -> str:
    """The layer of a DR class reference ("application.applicationcomponent" -> "application")."""
    return class_ref.split(".", 1)[0]


def name_key(label: str | None) -> str:
    """
    A label's match key: lowercased, without markdown, brackets or apostrophes,
    whitespace collapsed, and the last word singular ("`Runners`" -> "runner").
    """
    text = _APOSTROPHES.sub("", _PUNCTUATION.sub(" ", str(label or ""))).lower()
    tokens = [t for t in (token.strip(_TRAILING) for token in text.split()) if t]
    if tokens:
        tokens[-1] = _singular(tokens[-1])
    return " ".join(tokens)


def _singular(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def _words(text: str) -> list[str]:
    return [w for w in _WORD.findall(text.lower()) if w not in _STOPWORDS]


@dataclass(frozen=True)
class Passage:
    """A passage of the source: character offsets (end exclusive) and its text."""

    start: int
    end: int
    quote: str = ""

    def overlap(self, other: "Passage") -> float:
        """The share of the shorter passage the two have in common (0 when either is empty)."""
        shorter = min(self.end - self.start, other.end - other.start)
        if shorter <= 0:
            return 0.0
        common = min(self.end, other.end) - max(self.start, other.start)
        return max(0, common) / shorter


@dataclass(frozen=True)
class GoldIndividual:
    """One individual of a gold extraction."""

    key: str
    title: str
    class_ref: str
    tier: str
    acceptable: frozenset[str] = frozenset()
    aliases: tuple[str, ...] = ()
    evidence: tuple[Passage, ...] = ()
    # A review found the schema needs to change for it (#2131): it is typed by
    # today's schema, which may not fit it
    schema_dependent: bool = False
    # The attribute values the text states (gold.json `data`), #2084
    data: Mapping[str, Any] = field(default_factory=dict)

    @property
    def layer(self) -> str:
        return layer_of(self.class_ref)

    @property
    def is_statement(self) -> bool:
        return self.layer == STATEMENT_LAYER

    @property
    def names(self) -> frozenset[str]:
        return frozenset(k for k in (name_key(n) for n in (self.title, *self.aliases)) if k)

    def accepts(self, class_ref: str) -> bool:
        return class_ref == self.class_ref or class_ref in self.acceptable


@dataclass(frozen=True)
class GoldRelationship:
    """One relationship of a gold extraction, between two gold individuals' keys."""

    source: str
    predicate: str
    target: str
    tier: str = "core"
    schema_dependent: bool = False


@dataclass(frozen=True)
class Gold:
    """A document's gold extraction."""

    document_id: str
    individuals: tuple[GoldIndividual, ...]
    relationships: tuple[GoldRelationship, ...]
    excluded: frozenset[str]
    source_text: str = ""
    document: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Predicted:
    """An individual a run extracted."""

    title: str
    class_refs: tuple[str, ...]
    evidence: tuple[Passage, ...] = ()
    # The attribute values the run set (its create's data_properties)
    data: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PredictedRelationship:
    """A relationship a run extracted, between two predicted titles."""

    source: str
    predicate: str
    target: str


def benchmark_documents(directory: Path = BENCHMARK_DIR) -> list[str]:
    """The ids of the benchmark documents on disk, sorted."""
    return sorted(p.parent.name for p in directory.glob("*/gold.json"))


def load_gold(document_id: str, directory: Path = BENCHMARK_DIR) -> Gold:
    """Read a document's gold extraction and its source text."""
    folder = directory / document_id
    data = json.loads((folder / "gold.json").read_text(encoding="utf-8"))
    if data.get("format") != GOLD_FORMAT:
        raise ValueError(f"{folder / 'gold.json'}: expected format {GOLD_FORMAT!r}")
    return Gold(
        document_id=document_id,
        individuals=tuple(
            GoldIndividual(
                key=item["key"],
                title=item["title"],
                class_ref=item["class"],
                tier=item["tier"],
                acceptable=frozenset(item.get("acceptable_classes", ())),
                aliases=tuple(item.get("aliases", ())),
                evidence=tuple(_passage(e) for e in item.get("evidence", ())),
                schema_dependent=SCHEMA_CHANGE_KEY in item,
                data=item.get("data") or {},
            )
            for item in data["individuals"]
        ),
        relationships=tuple(
            GoldRelationship(
                r["source"],
                r["predicate"],
                r["target"],
                r.get("tier", "core"),
                schema_dependent=SCHEMA_CHANGE_KEY in r,
            )
            for r in data["relationships"]
        ),
        excluded=frozenset(
            key
            for entry in data.get("excluded", ())
            for key in (name_key(part) for part in str(entry["label"]).split(" / "))
            if key
        ),
        source_text=(folder / "source.md").read_text(encoding="utf-8"),
        document=data.get("document", {}),
    )


def _passage(item: Mapping[str, Any]) -> Passage:
    return Passage(int(item["start"]), int(item["end"]), str(item.get("quote", "")))


def load_schema_bundle(directory: Path = BENCHMARK_DIR) -> dict[str, Any]:
    """The schema bundle the gold files were made against."""
    return json.loads(lzma.decompress((directory / SCHEMA_BUNDLE).read_bytes()))


def class_reference(cls: Mapping[str, Any]) -> str:
    """A bundle class's DR reference ("application.applicationcomponent"), else its identifier."""
    references = cls.get("external_references") or []
    return str(references[0]["identifier"] if references else cls["identifier"])


@dataclass(frozen=True)
class SchemaSnapshot:
    """What validation needs of the schema: each class's attributes, and the relationship types."""

    attributes: Mapping[str, Mapping[str, Mapping[str, Any]]]
    relationship_types: frozenset[tuple[str, str, str]]
    spec_version: str | None = None

    @classmethod
    def load(cls, directory: Path = BENCHMARK_DIR) -> "SchemaSnapshot":
        bundle = load_schema_bundle(directory)
        refs = {c["identifier"]: class_reference(c) for c in bundle["classes"]}
        return cls(
            attributes={
                refs[c["identifier"]]: {a["identifier"]: a for a in c.get("attributes", ())}
                for c in bundle["classes"]
            },
            relationship_types=frozenset(
                (refs[p["domain"]], p["predicate"], refs[p["range"]])
                for p in bundle["properties"]
                if p.get("domain") in refs and p.get("range") in refs
            ),
        )


def validate_gold(document_id: str, directory: Path = BENCHMARK_DIR) -> list[str]:
    """
    Problems with a document's gold file, empty when it is sound: every quote
    is where it says in the source, every class and relationship type exists
    in the schema snapshot, keys and titles are unique, relationship ends exist.
    """
    folder = directory / document_id
    data = json.loads((folder / "gold.json").read_text(encoding="utf-8"))
    source = (folder / "source.md").read_text(encoding="utf-8")
    schema = SchemaSnapshot.load(directory)
    classes, types = schema.attributes, schema.relationship_types
    problems: list[str] = []

    def check_evidence(owner: str, evidence: Sequence[Mapping[str, Any]]) -> None:
        if not evidence:
            problems.append(f"{owner}: no evidence")
        for item in evidence:
            start, end, quote = item.get("start"), item.get("end"), item.get("quote")
            if not isinstance(start, int) or not isinstance(end, int) or not quote:
                problems.append(f"{owner}: evidence needs quote, start and end")
            elif source[start:end] != quote:
                problems.append(f"{owner}: quote is not at {start}..{end}")

    def check_checked(owner: str, item: Mapping[str, Any]) -> None:
        """A person's check, when there is one: {by, at}."""
        if "checked" not in item:
            return
        checked = item["checked"]
        if (
            not isinstance(checked, Mapping)
            or not isinstance(checked.get("by"), str)
            or not isinstance(checked.get("at"), str)
            or not checked["by"]
            or not checked["at"]
        ):
            problems.append(f"{owner}: checked needs by and at")

    def check_schema_change(owner: str, item: Mapping[str, Any]) -> None:
        """A review's finding that the schema needs to change, when there is one: {text, ...}."""
        if SCHEMA_CHANGE_KEY not in item:
            return
        change = item[SCHEMA_CHANGE_KEY]
        if not isinstance(change, Mapping) or not isinstance(change.get("text"), str):
            problems.append(f"{owner}: schema_change needs text")
        elif set(change) - SCHEMA_CHANGE_FIELDS:
            problems.append(
                f"{owner}: schema_change has keys it doesn't take: "
                f"{sorted(set(change) - SCHEMA_CHANGE_FIELDS)}"
            )

    class_of: dict[str, str] = {}
    for item in data["individuals"]:
        key = item["key"]
        if key in class_of:
            problems.append(f"{key}: duplicate key")
        class_of[key] = item["class"]
        for ref in (item["class"], *item.get("acceptable_classes", ())):
            if ref not in classes:
                problems.append(f"{key}: unknown class {ref}")
        if item["tier"] not in TIERS:
            problems.append(f"{key}: unknown tier {item['tier']}")
        attributes = classes.get(item["class"], {})
        for name, value in (item.get("data") or {}).items():
            allowed = attributes.get(name, {}).get("allowed_values")
            if name not in attributes:
                problems.append(f"{key}: {item['class']} has no attribute {name}")
            elif allowed and value not in allowed:
                problems.append(f"{key}: {name}={value!r} is not one of {allowed}")
        # The passage that states each value, and a person's check of it (#2084)
        data_evidence = item.get("data_evidence") or {}
        for name in sorted(set(data_evidence) - set(item.get("data") or {})):
            problems.append(f"{key}: data_evidence for {name}, which has no value")
        for name, passage in data_evidence.items():
            check_evidence(f"{key} {name}", [passage])
            check_checked(f"{key} {name}", passage)
        check_evidence(key, item.get("evidence", ()))
        check_checked(key, item)
        check_schema_change(key, item)
    titles = Counter(name_key(item["title"]) for item in data["individuals"])
    problems += [f"duplicate title {title!r}" for title, count in titles.items() if count > 1]
    # A name two individuals share can only ever find the first of them
    owner_of: dict[str, str] = {}
    for item in data["individuals"]:
        for name in dict.fromkeys(name_key(n) for n in (item["title"], *item.get("aliases", ()))):
            other = owner_of.setdefault(name, item["key"])
            if other != item["key"] and titles[name] < 2:
                problems.append(f"{item['key']}: name {name!r} is also a name of {other}")
    names = set(owner_of)
    for entry in data.get("excluded", ()):
        check_schema_change(f"excluded {entry['label']!r}", entry)
        for part in str(entry["label"]).split(" / "):
            if name_key(part) in names:
                problems.append(f"excluded label {part!r} is also the name of an individual")
    seen: set[tuple[str, str, str]] = set()
    for rel in data["relationships"]:
        triple = (rel["source"], rel["predicate"], rel["target"])
        label = " ".join(triple)
        if triple in seen:
            problems.append(f"{label}: duplicate relationship")
        seen.add(triple)
        if rel["source"] not in class_of or rel["target"] not in class_of:
            problems.append(f"{label}: unknown individual")
        elif (class_of[rel["source"]], rel["predicate"], class_of[rel["target"]]) not in types:
            problems.append(f"{label}: not a relationship type of the schema")
        check_evidence(label, rel.get("evidence", ()))
        check_checked(label, rel)
        check_schema_change(label, rel)
    return problems


# ---------------------------------------------------------------- predictions


def predictions_from_triples(
    triples: Iterable[Mapping[str, Any]], class_refs: Mapping[str, str] | None = None
) -> tuple[list[Predicted], list[PredictedRelationship]]:
    """
    A run's triples as predicted individuals and relationships.

    A typing triple (predicate "is_a", object a class) gives an individual its
    class; every other triple between two individuals is a relationship.
    Individuals sharing a merge key are one prediction with all their classes
    and passages.

    Args:
        triples: The run's triples (subject, predicate, object, provenance or passages)
        class_refs: Class id, identifier or title (lowercased) -> DR class
            reference, for runs whose typing objects aren't DR references
    """
    refs = {str(k).lower(): v for k, v in (class_refs or {}).items()}
    order: list[str] = []
    titles: dict[str, str] = {}
    classes: dict[str, list[str]] = {}
    passages: dict[str, list[Passage]] = {}
    relationships: list[PredictedRelationship] = []
    for triple in triples:
        subject, obj = triple.get("subject") or {}, triple.get("object") or {}
        predicate = str((triple.get("predicate") or {}).get("label") or "").strip()
        title = str(subject.get("label") or "").strip()
        if not title or not predicate:
            continue
        if predicate.lower() in ("is_a", "is a", "rdf:type") or obj.get("kind") == "class":
            key = name_key(title)
            if key not in titles:
                order.append(key)
                titles[key] = title
            for form in (obj.get("label"), obj.get("id")):
                ref = _class_ref(form, refs)
                if ref and ref not in classes.setdefault(key, []):
                    classes[key].append(ref)
            passages.setdefault(key, []).extend(_triple_passages(triple))
        elif str(obj.get("label") or "").strip():
            relationships.append(
                PredictedRelationship(title, predicate.lower(), str(obj["label"]).strip())
            )
    individuals = [
        Predicted(titles[key], tuple(classes.get(key, ())), tuple(passages.get(key, ())))
        for key in order
    ]
    return individuals, relationships


def _class_ref(form: Any, refs: Mapping[str, str]) -> str | None:
    text = str(form or "").strip()
    if not text:
        return None
    return refs.get(text.lower()) or (text.lower() if "." in text else None)


def _triple_passages(triple: Mapping[str, Any]) -> list[Passage]:
    spans = list(triple.get("passages") or [])
    provenance = triple.get("provenance")
    if isinstance(provenance, Mapping):
        spans.append(
            {
                "start": provenance.get("text_offset_start"),
                "end": provenance.get("text_offset_end"),
                "quote": provenance.get("raw"),
            }
        )
    found = []
    for span in spans:
        start, end = span.get("start"), span.get("end")
        if isinstance(start, int) and isinstance(end, int) and 0 <= start < end:
            found.append(Passage(start, end, str(span.get("quote") or "")))
    return found


# ---------------------------------------------------------------- scoring


@dataclass
class BenchmarkScore:
    """How one run did on one document. Ratios are 0..1; `counts` holds what they came from."""

    document_id: str
    metrics: dict[str, float]
    counts: dict[str, int]
    by_layer: dict[str, dict[str, float]]
    missed: list[dict[str, Any]]
    mistyped: list[dict[str, Any]]
    spurious: list[dict[str, Any]]
    duplicates: list[str]
    excluded_hits: list[str]
    missed_relationships: list[str]
    # Attribute values on found individuals that differ from gold: a value gold
    # has that the run did not set (or set otherwise), or one the run set that
    # gold lacks
    attribute_errors: list[dict[str, Any]] = field(default_factory=list)

    def to_json(self) -> dict[str, Any]:
        return {
            "document_id": self.document_id,
            "metrics": self.metrics,
            "counts": self.counts,
            "by_layer": self.by_layer,
            "missed": self.missed,
            "mistyped": self.mistyped,
            "spurious": self.spurious,
            "duplicates": self.duplicates,
            "excluded_hits": self.excluded_hits,
            "missed_relationships": self.missed_relationships,
            "attribute_errors": self.attribute_errors,
        }


def match_individuals(gold: Gold, predicted: Sequence[Predicted]) -> dict[int, GoldIndividual]:
    """
    Pair predictions with gold individuals, one to one: index of the
    prediction -> the gold individual it found. Names are matched first; what
    is left is matched to gold statements by passage.

    How many gold individuals are found, and how many of them are typed
    correctly, does not depend on the order of the predictions. When several
    predictions name one gold individual ("GitLab Runner" and "Runner"), the
    one under its title finds it and the others are duplicates
    (`named_groups`). A prediction that names a gold individual never pairs
    with a different one by passage; the rest pair with statements so that as
    many statements as possible are found (`_pair_statements`).
    """
    groups = named_groups(gold, predicted)
    gold_by_key = {g.key: g for g in gold.individuals}
    matches: dict[int, GoldIndividual] = {}
    for key, indexes in groups.items():
        individual = gold_by_key[key]
        title = name_key(individual.title)
        matches[min(indexes, key=lambda i: (name_key(predicted[i].title) != title, i))] = individual
    named = {index for indexes in groups.values() for index in indexes}
    statements = [g for g in gold.individuals if g.is_statement and g.key not in groups]
    candidates = {
        index: prediction
        for index, prediction in enumerate(predicted)
        if index not in named and _may_be_statement(prediction)
    }
    matches.update(_pair_statements(statements, candidates))
    return matches


def _pair_statements(
    statements: Sequence[GoldIndividual], candidates: Mapping[int, Predicted]
) -> dict[int, GoldIndividual]:
    """
    Pair predictions with the gold statements they could be, one to one, so
    that as many statements as possible are found (a maximum matching: when
    one prediction could be either of two statements and another only the
    first, both are found). Each prediction tries its strongest statement
    first, a correctly typed one before another of the same affinity, and the
    predictions are taken in an order of their own (strongest first, then by
    title, classes and passages), never the order they were given in.
    """
    options: dict[int, list[int]] = {}
    strength: dict[int, tuple[float, bool]] = {}
    for index, prediction in candidates.items():
        ranked = sorted(
            (-affinity, not typed_correctly(g, [prediction]), position)
            for position, g in enumerate(statements)
            if (affinity := _statement_affinity(g, prediction)) > 0
        )
        if ranked:
            options[index] = [position for _, _, position in ranked]
            strength[index] = ranked[0][:2]

    def own_order(index: int) -> tuple[Any, ...]:
        prediction = candidates[index]
        passages = tuple((p.start, p.end) for p in prediction.evidence)
        return (*strength[index], name_key(prediction.title), prediction.class_refs, passages)

    holder: dict[int, int] = {}

    def place(index: int, tried: set[int]) -> bool:
        for position in options[index]:
            if position in tried:
                continue
            tried.add(position)
            if position not in holder or place(holder[position], tried):
                holder[position] = index
                return True
        return False

    for index in sorted(options, key=own_order):
        place(index, set())
    return {index: statements[position] for position, index in holder.items()}


def named_groups(gold: Gold, predicted: Sequence[Predicted]) -> dict[str, list[int]]:
    """Gold key -> the indexes of every prediction that names that individual, in order."""
    by_name = _gold_by_name(gold)
    groups: dict[str, list[int]] = {}
    for index, prediction in enumerate(predicted):
        found = by_name.get(name_key(prediction.title))
        if found is not None:
            groups.setdefault(found.key, []).append(index)
    return groups


def typed_correctly(gold: GoldIndividual, predictions: Sequence[Predicted]) -> bool:
    """
    Whether a run's typing of a gold individual is one a careful modeller would
    accept: it gave it a class, and every class it gave it, under any of its
    names, is the gold class or an acceptable one. The right class with a
    wrong one beside it is mistyped, whether both are on one prediction or on
    two that name the same individual: it would be created in both.
    """
    refs = [ref for prediction in predictions for ref in prediction.class_refs]
    return bool(refs) and all(gold.accepts(ref) for ref in refs)


def _gold_by_name(gold: Gold) -> dict[str, GoldIndividual]:
    """Each gold name -> its individual (the first, should two share a name)."""
    by_name: dict[str, GoldIndividual] = {}
    for individual in gold.individuals:
        for name in individual.names:
            by_name.setdefault(name, individual)
    return by_name


def _may_be_statement(prediction: Predicted) -> bool:
    """A prediction typed as a statement; one with no class cannot be matched by passage."""
    return any(layer_of(ref) == STATEMENT_LAYER for ref in prediction.class_refs)


def _statement_affinity(gold: GoldIndividual, prediction: Predicted) -> float:
    """How strongly a prediction is the same statement as a gold individual (0: it isn't)."""
    overlap = max(
        (p.overlap(g) for p in prediction.evidence for g in gold.evidence),
        default=0.0,
    )
    if overlap >= MIN_PASSAGE_OVERLAP:
        return 1.0 + overlap
    words = _words(prediction.title)
    if len(words) < MIN_TITLE_WORDS:
        return 0.0
    gold_words = set(_words(" ".join([gold.title, *(g.quote for g in gold.evidence)])))
    coverage = sum(1 for w in words if w in gold_words) / len(words)
    return coverage if coverage >= MIN_TITLE_COVERAGE else 0.0


def score(
    gold: Gold,
    predicted: Sequence[Predicted],
    relationships: Sequence[PredictedRelationship] = (),
) -> BenchmarkScore:
    """Score a run's individuals and relationships against a document's gold extraction."""
    matches = match_individuals(gold, predicted)
    found = {g.key: index for index, g in matches.items()}
    # Every prediction that stands for a found individual: all that name it, or
    # the one paired with it by passage.
    groups = named_groups(gold, predicted)
    standing = {
        index: [predicted[i] for i in groups.get(g.key, [index])] for index, g in matches.items()
    }
    typed = {index for index, g in matches.items() if typed_correctly(g, standing[index])}
    # Diagnostics, read like `typed` from every prediction standing for the
    # individual: an accepted class is among those given (the gap to `typed` is
    # typing with several classes), the gold class itself is, one of its layer is.
    given = {index: [ref for p in standing[index] for ref in p.class_refs] for index in matches}
    any_accepted = {i for i, g in matches.items() if any(g.accepts(ref) for ref in given[i])}
    exact = {i for i, g in matches.items() if g.class_ref in given[i]}
    same_layer = {i for i, g in matches.items() if any(layer_of(r) == g.layer for r in given[i])}
    grounded = {
        index
        for index, g in matches.items()
        if any(
            p.overlap(e) >= MIN_PASSAGE_OVERLAP
            for prediction in standing[index]
            for p in prediction.evidence
            for e in g.evidence
        )
    }
    # A prediction under another name of an individual already found (gold merges
    # "Link check and Reference reliability"; a run may extract the two apart) is
    # neither a find nor an error: it is left out of precision.
    gold_names = {name for g in gold.individuals for name in g.names}
    unmatched = [i for i in range(len(predicted)) if i not in matches]
    duplicates = [i for i in unmatched if name_key(predicted[i].title) in gold_names]
    rest = [i for i in unmatched if i not in duplicates]
    excluded_hits = [
        predicted[i].title for i in rest if name_key(predicted[i].title) in gold.excluded
    ]
    spurious = [i for i in rest if name_key(predicted[i].title) not in gold.excluded]
    counted = len(predicted) - len(duplicates)

    core = [g for g in gold.individuals if g.tier == "core"]
    typed_keys = {matches[i].key for i in typed}
    schema_dependent = [g for g in gold.individuals if g.schema_dependent]
    metrics = {
        "recall": _ratio(len(found), len(gold.individuals)),
        "recall_core": _ratio(sum(1 for g in core if g.key in found), len(core)),
        "precision": _ratio(len(matches), counted),
        "typed_recall": _ratio(len(typed), len(gold.individuals)),
        "typed_recall_core": _ratio(sum(1 for g in core if g.key in typed_keys), len(core)),
        "typed_precision": _ratio(len(typed), counted),
        "type_accuracy": _ratio(len(typed), len(matches)),
        "type_accuracy_any": _ratio(len(any_accepted), len(matches)),
        "type_accuracy_exact": _ratio(len(exact), len(matches)),
        "layer_accuracy": _ratio(len(same_layer), len(matches)),
        "evidence_agreement": _ratio(len(grounded), len(matches)),
    }
    metrics["f1"] = _f1(metrics["precision"], metrics["recall"])
    metrics["typed_f1"] = _f1(metrics["typed_precision"], metrics["typed_recall"])

    gold_by_key = {g.key: g for g in gold.individuals}
    # A relationship's end is the found individual its name finds: any of that
    # individual's names (a run may state "Runner uses Gitaly" and title the
    # individual "GitLab Runner"), or the statement a prediction was paired with.
    # A title two found individuals share (two statements a run titled alike)
    # names neither.
    ends: dict[str, set[str]] = {}
    for name, g in _gold_by_name(gold).items():
        if g.key in found:
            ends.setdefault(name, set()).add(g.key)
    for i, g in matches.items():
        ends.setdefault(name_key(predicted[i].title), set()).add(g.key)
    end_key = {name: next(iter(keys)) for name, keys in ends.items() if len(keys) == 1}
    stated = {
        (end_key[name_key(r.source)], r.predicate, end_key[name_key(r.target)])
        for r in relationships
        if name_key(r.source) in end_key and name_key(r.target) in end_key
    }
    gold_triples = {(r.source, r.predicate, r.target) for r in gold.relationships}
    reachable = {t for t in gold_triples if t[0] in found and t[2] in found}
    metrics["relationship_recall"] = _ratio(len(stated & gold_triples), len(gold_triples))
    metrics["relationship_recall_reachable"] = _ratio(len(stated & reachable), len(reachable))
    # Relationship precision is a lower bound: gold holds the relationships the
    # text states most plainly, not every one a run could correctly derive (see
    # the fixtures' README), so a correct relationship gold lacks counts against
    # it. Over the run's distinct relationships: those whose two ends are found
    # gold individuals are one per gold triple they resolve to (one relationship
    # stated under two names of an individual counts once, as for individual
    # precision), the rest one per end names and predicate. `_resolved` is over
    # the first kind only, so it is not lowered by relationships between
    # spurious individuals.
    named = {(name_key(r.source), r.predicate, name_key(r.target)) for r in relationships}
    resolved = {(end_key[s], p, end_key[o]) for s, p, o in named if s in end_key and o in end_key}
    unresolved = {(s, p, o) for s, p, o in named if s not in end_key or o not in end_key}
    distinct = len(resolved) + len(unresolved)
    correct = len(resolved & gold_triples)
    metrics["relationship_precision"] = _ratio(correct, distinct)
    metrics["relationship_precision_resolved"] = _ratio(correct, len(resolved))

    attributes = score_attributes(gold, predicted, matches)
    metrics.update(attributes.metrics)

    by_layer: dict[str, dict[str, float]] = {}
    for layer in sorted({g.layer for g in gold.individuals}):
        members = [g for g in gold.individuals if g.layer == layer]
        by_layer[layer] = {
            "gold": len(members),
            "recall": _ratio(sum(1 for g in members if g.key in found), len(members)),
            "typed_recall": _ratio(sum(1 for g in members if g.key in typed_keys), len(members)),
        }
    return BenchmarkScore(
        document_id=gold.document_id,
        metrics={name: round(value, 4) for name, value in metrics.items()},
        counts={
            "gold": len(gold.individuals),
            "gold_core": len(core),
            "predicted": len(predicted),
            "matched": len(matches),
            "typed": len(typed),
            "spurious": len(spurious),
            "duplicates": len(duplicates),
            "excluded_hits": len(excluded_hits),
            "gold_relationships": len(gold_triples),
            "predicted_relationships": len(relationships),
            "matched_relationships": len(stated & gold_triples),
            "distinct_relationships": distinct,
            "resolved_relationships": len(resolved),
            "correct_relationships": correct,
            # Gold typed by today's schema where a review found it needs to change
            # (#2131), counted apart so a mistype there reads as the schema's gap
            "schema_dependent": len(schema_dependent),
            "schema_dependent_found": sum(1 for g in schema_dependent if g.key in found),
            "schema_dependent_typed": sum(1 for g in schema_dependent if g.key in typed_keys),
            "schema_dependent_relationships": sum(
                1 for r in gold.relationships if r.schema_dependent
            ),
            **attributes.counts,
        },
        by_layer=by_layer,
        missed=[
            {
                "key": g.key,
                "title": g.title,
                "class": g.class_ref,
                "tier": g.tier,
                **({"schema_dependent": True} if g.schema_dependent else {}),
            }
            for g in gold.individuals
            if g.key not in found
        ],
        mistyped=[
            {
                "key": g.key,
                "title": predicted[i].title,
                "gold": g.class_ref,
                "predicted": list(dict.fromkeys(ref for p in standing[i] for ref in p.class_refs)),
                **({"schema_dependent": True} if g.schema_dependent else {}),
            }
            for i, g in matches.items()
            if i not in typed
        ],
        spurious=[
            {"title": predicted[i].title, "predicted": list(predicted[i].class_refs)}
            for i in spurious
        ],
        duplicates=[predicted[i].title for i in duplicates],
        excluded_hits=excluded_hits,
        missed_relationships=[
            f"{gold_by_key[s].title} {p} {gold_by_key[o].title}"
            for s, p, o in sorted(gold_triples - stated)
        ],
        attribute_errors=attributes.errors,
    )


@dataclass
class AttributeScore:
    """How a run's attribute values compare with gold's, on one document."""

    metrics: dict[str, float]
    counts: dict[str, int]
    errors: list[dict[str, Any]]


def scored_values(data: Mapping[str, Any]) -> dict[str, Any]:
    """The values of `data` that are scored: not prose, not objects or arrays."""
    return {
        name: value
        for name, value in data.items()
        if name not in UNSCORED_ATTRIBUTES
        and value is not None
        and not isinstance(value, (dict, list, tuple))
    }


def value_key(value: Any) -> tuple[str, Any]:
    """
    A value as it is compared: a string ignoring case and runs of whitespace,
    anything else as it is, with its kind, so true never equals 1.
    """
    if isinstance(value, str):
        return ("text", " ".join(value.split()).casefold())
    if isinstance(value, bool):
        return ("boolean", value)
    if isinstance(value, (int, float)):
        return ("number", float(value))
    return ("other", repr(value))


# The counts the attribute measures come from (score_attributes)
ATTRIBUTE_COUNTS = ("gold_values", "gold_values_found", "predicted_values", "correct_values")


def score_attributes(
    gold: Gold, predicted: Sequence[Predicted], matches: Mapping[int, GoldIndividual]
) -> AttributeScore:
    """
    Score the attribute values a run set on the gold individuals it found,
    against the values gold records (#2084). Each found individual is read from
    the prediction that found it. A value is correct when gold has the same
    value for the attribute. Precision is over the values the run set on found
    individuals (one for an attribute gold has no value for is wrong); recall
    is over gold's values on found individuals, so a value left unset counts
    against it, and `attribute_recall_all` is over every gold value. Values on
    predictions that found nothing are counted, not scored.
    """
    gold_found = predicted_found = correct = 0
    errors: list[dict[str, Any]] = []
    for index, individual in sorted(matches.items(), key=lambda m: m[1].key):
        expected = scored_values(individual.data)
        given = scored_values(predicted[index].data)
        gold_found += len(expected)
        predicted_found += len(given)
        for name in sorted(set(expected) | set(given)):
            if name in expected and name in given:
                if value_key(expected[name]) == value_key(given[name]):
                    correct += 1
                    continue
            errors.append(
                {
                    "key": individual.key,
                    "attribute": name,
                    "gold": expected.get(name),
                    "predicted": given.get(name),
                }
            )
    gold_values = sum(len(scored_values(g.data)) for g in gold.individuals)
    elsewhere = sum(len(scored_values(p.data)) for i, p in enumerate(predicted) if i not in matches)
    counts = {
        "gold_values": gold_values,
        "gold_values_found": gold_found,
        "predicted_values": predicted_found,
        "correct_values": correct,
        "predicted_values_unmatched": elsewhere,
    }
    return AttributeScore(metrics=attribute_metrics(counts), counts=counts, errors=errors)


def attribute_metrics(counts: Mapping[str, int]) -> dict[str, float]:
    """Attribute precision, recall, F1 and recall over every gold value, from their counts."""
    correct = counts["correct_values"]
    precision = _ratio(correct, counts["predicted_values"])
    recall = _ratio(correct, counts["gold_values_found"])
    return {
        "attribute_precision": precision,
        "attribute_recall": recall,
        "attribute_f1": _f1(precision, recall),
        "attribute_recall_all": _ratio(correct, counts["gold_values"]),
    }


def mean_metrics(scores: Sequence[BenchmarkScore]) -> dict[str, float]:
    """
    The mean of each metric over several documents' scores ({} for none). The
    attribute measures are pooled instead: their counts are summed over the
    documents, so a document with no values to score (none in gold, or none
    set) adds nothing rather than a zero.
    """
    if not scores:
        return {}
    names = scores[0].metrics.keys()
    means = {name: sum(s.metrics[name] for s in scores) / len(scores) for name in names}
    if "correct_values" in scores[0].counts:
        pooled = {name: sum(s.counts[name] for s in scores) for name in ATTRIBUTE_COUNTS}
        means.update(attribute_metrics(pooled))
    return {name: round(value, 4) for name, value in means.items()}


def failure_counts(scores: Sequence[BenchmarkScore]) -> dict[str, int]:
    """
    What went wrong across documents, by kind, for choosing what to work on
    next: gold individuals missed (by tier), found but mistyped, predictions
    that match nothing, known distractors extracted, relationships missed.
    """
    counts: Counter[str] = Counter()
    for item in scores:
        for missed in item.missed:
            counts[f"missed_{missed['tier']}"] += 1
        counts["mistyped"] += len(item.mistyped)
        counts["spurious"] += len(item.spurious)
        counts["excluded_extracted"] += len(item.excluded_hits)
        counts["relationship_missed"] += len(item.missed_relationships)
    return dict(counts)


def _ratio(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def _f1(precision: float, recall: float) -> float:
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0
