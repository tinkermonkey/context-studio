"""
File-backed implementation of the DemoDatasetLoader port.

A demo dataset is data a person loads on request from the admin demo datasets;
nothing is loaded on first start. Two kinds ship under local-server/datafiles/:

- canon: a curated ontology slice read from a directory of JSON files and
  written through the ontology repository's save_* methods. No LLM calls, no
  network access: the demo is offline and deterministic.
    canon.json         master slice with taxonomies, concept_schemes,
                       class_hierarchy, property_definitions
    paper_<slug>.json  per-paper fixtures (optional) used here for
                       expected_external_refs attached to classes
- bundle: one or more Context Studio bundles, imported in order through the
  bundle importer, so loading one makes the same taxonomy an import would. The
  import's proposal is applied whole, breaking operations included: the
  taxonomy is new, so nothing depends on it yet.

Each dataset also names the panel of starter advocates (datafiles/
starter_advocates.json) for each taxonomy it loads; the Senior Ontologist joins
every one. Loading a dataset creates the starter advocates it names that the
workspace doesn't have (by name, retired ones included) and seats the panels of
the taxonomies the load created. A person can change any of them afterwards.

Idempotency: a taxonomy that already exists (matched by its identifier) is left
as it is, and so is an advocate that exists and any panel the load didn't
create. A load that would create nothing raises DemoDatasetAlreadyLoadedError,
so loading a dataset twice changes nothing and never undoes a person's edits.
With a transaction scope a canon load and the advocates each land whole or
not at all; the starter advocates are read before anything is written. A
bundle import is not held in one transaction (it would hold SQLite's write
lock for a minute): a bundle that doesn't apply whole stays as its proposal,
for a person to review.
"""

from __future__ import annotations

import json
import uuid
from collections import defaultdict
from contextlib import nullcontext
from pathlib import Path
from types import MappingProxyType
from typing import Any

from domain.admin.exceptions import (
    DemoDatasetAlreadyLoadedError,
    DemoDatasetMalformedError,
    DemoDatasetNotFoundError,
)
from domain.admin.value_objects import DemoDatasetAudience, DemoDatasetDescriptor, LoadResult
from domain.advocacy.services import AdvocateService
from domain.interchange.bundle import BundleError
from domain.ontology.entities import (
    Class,
    ConceptScheme,
    PropertyDefinition,
    Taxonomy,
)
from domain.ontology.ports import OntologyRepository
from domain.ontology.value_objects import (
    ExternalReference,
    LexicalSense,
    Status,
)
from domain.ports import TransactionScope
from domain.versioning.bundle_import import BundleImportService
from domain.versioning.exceptions import ProposalValidationError
from domain.versioning.proposals import OperationStatus
from utils.logger import get_logger

logger = get_logger(__name__)


# Hand-maintained registry of demo datasets. Explicit beats clever: adding a
# dataset requires an entry here AND its files (a directory under canon_root, or
# bundle files under bundle_root). `audience` says who it is for: the app's
# first run offers the datasets for users; the picker lists every one.
# `panels` names the starter advocates seated on each taxonomy the dataset
# loads, by taxonomy identifier, beside EVERY_PANEL.
_DATASETS: dict[str, dict[str, Any]] = {
    "software-architecture": {
        "kind": "canon",
        "directory": "software_architecture",
        "audience": DemoDatasetAudience.USERS,
        "title": "Software Architecture",
        "description": (
            "A curated taxonomy of software-architecture concepts drawn from "
            "canonical sources (Fielding's REST dissertation, Lamport's clocks "
            "and Paxos, Brewer's CAP keynote, Shapiro's CRDT survey, Fowler's "
            "microservices and CQRS, Evans' DDD, Hohpe & Woolf's EIP, and the "
            "Bass/Clements/Kazman quality-attributes work). Spans architectural "
            "styles, constraints, consistency models, consensus protocols, "
            "replication strategies, integration patterns, and quality attributes."
        ),
        "panels": {},
    },
    "dr-spec": {
        "kind": "bundle",
        # In load order: the dr_spec bundle's mapping reads it as c4
        "bundles": ["c4.bundle.json", "dr_spec.bundle.json"],
        "audience": DemoDatasetAudience.DEVELOPERS,
        "title": "Documentation Robotics spec",
        "description": (
            "The Documentation Robotics specification's taxonomy: the element and "
            "relationship types of its layers (motivation, business, security, "
            "application, technology, API, data, UX, navigation, APM, testing), "
            "with the C4 taxonomy its mapping reads it as. Its panel has the five "
            "starter advocates. Refresh it with scripts/export_bundle.py (see "
            "local-server/datafiles/README.md)."
        ),
        "panels": {
            "dr_spec": [
                "Senior Software Architect",
                "Senior Product Manager",
                "Senior Software Engineer",
                "Senior Quality Assurance Engineer",
            ],
        },
    },
}

# Starter advocates seated on the panel of every taxonomy a demo dataset loads
EVERY_PANEL = ("Senior Ontologist",)

# The LoadResult counts a dataset's entities add up to
_COUNT_FIELDS = (
    "taxonomies",
    "concept_schemes",
    "classes",
    "property_definitions",
    "individuals",
    "relationships",
    "external_references",
)
# A bundle plan's kinds, as LoadResult counts (attributes and predicates aren't counted)
_BUNDLE_KIND_COUNTS = {
    "taxonomy": "taxonomies",
    "scheme": "concept_schemes",
    "class": "classes",
    "property": "property_definitions",
    "individual": "individuals",
    "relationship": "relationships",
}


class CanonDemoDatasetLoader:
    """
    Loads a demo dataset (canon or bundles) and its starter advocates.

    Attributes:
        canon_root: Filesystem directory containing one subdirectory per canon dataset.
        ontology_repo: Repository used to persist taxonomies, schemes, classes,
            property definitions, individuals, and relationships.
    """

    def __init__(
        self,
        canon_root: Path,
        ontology_repo: OntologyRepository,
        *,
        bundle_root: Path | None = None,
        bundle_importer: BundleImportService | None = None,
        advocates: AdvocateService | None = None,
        advocates_file: Path | None = None,
        transaction_scope: TransactionScope | None = None,
    ) -> None:
        """
        Initialize the loader.

        Args:
            canon_root: Path to the canon directory containing per-dataset folders.
            ontology_repo: Repository used to persist ontology entities.
            bundle_root: Directory holding the bundle files of bundle datasets;
                without it (or a bundle_importer) bundle datasets are not offered
            bundle_importer: Imports a bundle dataset's bundles
            advocates: Creates the starter advocates and seats panels; without
                it (or advocates_file) a load seats no advocates
            advocates_file: The starter advocates (datafiles/starter_advocates.json)
            transaction_scope: Makes a load one write
        """
        self._canon_root = Path(canon_root)
        self._repo = ontology_repo
        self._bundle_root = Path(bundle_root) if bundle_root is not None else None
        self._bundles = bundle_importer
        self._advocates = advocates
        self._advocates_file = Path(advocates_file) if advocates_file is not None else None
        self._scope = transaction_scope

    # ------------------------------------------------------------------ #
    # Port surface                                                        #
    # ------------------------------------------------------------------ #

    def list_available(self) -> tuple[DemoDatasetDescriptor, ...]:
        """
        List demo datasets registered in the hand-maintained registry.

        Returns:
            Tuple of DemoDatasetDescriptor for each dataset whose files exist.
        """
        descriptors: list[DemoDatasetDescriptor] = []
        for name, meta in _DATASETS.items():
            descriptor = (
                self._canon_descriptor(name, meta)
                if meta["kind"] == "canon"
                else self._bundle_descriptor(name, meta)
            )
            if descriptor is not None:
                descriptors.append(descriptor)
        return tuple(descriptors)

    def load(self, name: str, run_id: str) -> LoadResult:
        """
        Materialize the named dataset and seat its starter advocates.

        Args:
            name: Stable dataset identifier.
            run_id: Provenance id stamped on every persisted canon entity.

        Returns:
            LoadResult with counts of each persisted entity type.

        Raises:
            DemoDatasetNotFoundError: if `name` is not registered.
            DemoDatasetAlreadyLoadedError: if the load would create nothing:
                every taxonomy and starter advocate of the dataset exists.
            DemoDatasetMalformedError: if the dataset's files have structural
                defects (dangling parent references, cyclic hierarchy, scheme
                pointing at an unknown taxonomy, a bundle that doesn't import
                whole, etc.).
        """
        if name not in _DATASETS:
            raise DemoDatasetNotFoundError(name)

        try:
            result = self._perform_load(name, run_id)
        except (DemoDatasetNotFoundError, DemoDatasetAlreadyLoadedError):
            # Preserve typed domain failures verbatim.
            raise
        except (ValueError, KeyError, BundleError, ProposalValidationError) as exc:
            # Convert integrity errors into a typed domain exception so
            # the route layer maps them to 422 rather than an opaque 500.
            raise DemoDatasetMalformedError(name=name, reason=str(exc)) from exc
        logger.info(
            "Demo dataset '%s' loaded: %d taxonomies, %d classes, %d advocates created",
            name,
            result.taxonomies,
            result.classes,
            result.advocates,
        )
        return result

    def _perform_load(self, name: str, run_id: str) -> LoadResult:
        """
        Inner load body. Raises domain exceptions; load() wraps integrity errors.

        A canon load and the advocates are each one write (with a transaction
        scope). A bundle import is not held in one: applying a large taxonomy
        computes an embedding per entity, and holding SQLite's write lock that
        long would make every other write in the app time out. Each bundle is
        its own proposal, applied an operation at a time as any import is, and
        the starter advocates are read before anything is written.
        """
        meta = _DATASETS[name]
        personas = self._read_starter_advocates(meta)
        if meta["kind"] == "canon":
            with self._atomic():
                counts, created = self._load_canon(meta, run_id)
                advocates_created = self._seat_advocates(meta, created, personas)
        else:
            counts, created = self._load_bundles(meta)
            with self._atomic():
                advocates_created = self._seat_advocates(meta, created, personas)
        if not created and not advocates_created:
            raise DemoDatasetAlreadyLoadedError(name)
        counts["taxonomies"] = len(created)
        return LoadResult(
            dataset_name=name, source_run_id=run_id, advocates=advocates_created, **counts
        )

    def _atomic(self) -> Any:
        return self._scope.atomic() if self._scope is not None else nullcontext()

    # ------------------------------------------------------------------ #
    # Descriptors                                                         #
    # ------------------------------------------------------------------ #

    def _canon_descriptor(self, name: str, meta: dict[str, Any]) -> DemoDatasetDescriptor | None:
        dataset_dir = self._canon_root / meta["directory"]
        if not (dataset_dir / "canon.json").is_file():
            logger.warning(
                "Demo dataset '%s' is registered but canon.json is missing in %s",
                name,
                dataset_dir,
            )
            return None
        canon = self._read_canon(dataset_dir)
        return DemoDatasetDescriptor(
            name=name,
            title=meta["title"],
            description=meta["description"],
            paper_count=len(list(dataset_dir.glob("paper_*.json"))),
            taxonomy_count=len(canon.get("taxonomies", [])),
            class_count=len(canon.get("class_hierarchy", [])),
            audience=meta["audience"],
        )

    def _bundle_descriptor(self, name: str, meta: dict[str, Any]) -> DemoDatasetDescriptor | None:
        if self._bundle_root is None or self._bundles is None:
            return None
        paths = [self._bundle_root / file for file in meta["bundles"]]
        missing = [str(path) for path in paths if not path.is_file()]
        if missing:
            logger.warning(
                "Demo dataset '%s' is registered but its bundles are missing: %s",
                name,
                ", ".join(missing),
            )
            return None
        try:
            bundles = [self._read_bundle(path) for path in paths]
        except BundleError as exc:
            logger.warning("Demo dataset '%s' is not offered: %s", name, exc)
            return None
        return DemoDatasetDescriptor(
            name=name,
            title=meta["title"],
            description=meta["description"],
            paper_count=0,
            taxonomy_count=len(bundles),
            class_count=sum(len(bundle.get("classes", [])) for bundle in bundles),
            audience=meta["audience"],
        )

    # ------------------------------------------------------------------ #
    # Bundles                                                             #
    # ------------------------------------------------------------------ #

    def _load_bundles(self, meta: dict[str, Any]) -> tuple[dict[str, int], dict[str, str]]:
        """
        Import each bundle whose taxonomy doesn't exist yet, applying its
        proposal whole.

        Returns:
            The LoadResult counts, and the created taxonomies' ids by identifier
        """
        if self._bundle_root is None or self._bundles is None:
            raise DemoDatasetNotFoundError("bundle datasets are not available")
        totals = dict.fromkeys(_COUNT_FIELDS, 0)
        created: dict[str, str] = {}
        for file in meta["bundles"]:
            bundle = self._read_bundle(self._bundle_root / file)
            identifier = str(bundle["taxonomy"]["identifier"])
            if self._repo.get_by_identifier(identifier) is not None:
                logger.info("Demo bundle %s: taxonomy '%s' exists; left as it is", file, identifier)
                continue
            result = self._bundles.import_bundle(
                bundle, apply=True, apply_breaking=True, file_name=file
            )
            proposal = result.proposal
            if proposal is not None:
                unapplied = [
                    o for o in proposal.operations if o.status is not OperationStatus.APPLIED
                ]
                if unapplied:
                    first = unapplied[0]
                    raise ValueError(
                        f"{len(unapplied)} operations of bundle {file} did not apply "
                        f"(first: seq {first.seq}, {first.status.value}: {first.reason}); "
                        f"review proposal {proposal.id}"
                    )
            assert result.plan.taxonomy_id is not None
            created[identifier] = result.plan.taxonomy_id
            for kind, counts in result.plan.counts.items():
                field_name = _BUNDLE_KIND_COUNTS.get(kind)
                if field_name is not None:
                    totals[field_name] += counts.created
        return totals, created

    @staticmethod
    def _read_bundle(path: Path) -> dict[str, Any]:
        try:
            bundle = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise BundleError(f"Malformed JSON in {path.name}: {exc}") from exc
        taxonomy = bundle.get("taxonomy") if isinstance(bundle, dict) else None
        if not isinstance(taxonomy, dict) or not taxonomy.get("identifier"):
            raise BundleError(f"{path.name} is not a bundle: it names no taxonomy identifier")
        return bundle

    # ------------------------------------------------------------------ #
    # Starter advocates                                                   #
    # ------------------------------------------------------------------ #

    def _wanted_advocates(self, meta: dict[str, Any]) -> list[str]:
        """The starter advocates a dataset seats, by name, in order."""
        named = (n for names in meta["panels"].values() for n in names)
        return list(dict.fromkeys([*EVERY_PANEL, *named]))

    def _seat_advocates(
        self,
        meta: dict[str, Any],
        created: dict[str, str],
        personas: dict[str, dict[str, str]],
    ) -> int:
        """
        Create the starter advocates the dataset names that don't exist yet, and
        seat the panel of each taxonomy the load created.

        Returns:
            How many advocates were created
        """
        if self._advocates is None or not personas:
            return 0
        existing = {a.name: a for a in self._advocates.list_advocates(include_retired=True)}
        made = 0
        for advocate_name in self._wanted_advocates(meta):
            if advocate_name in existing:
                continue
            persona = personas[advocate_name]
            existing[advocate_name] = self._advocates.create(
                name=advocate_name,
                constituent=persona["constituent"],
                perspective=persona["perspective"],
                stated_bar=persona.get("stated_bar"),
            )
            made += 1
        for identifier, taxonomy_id in created.items():
            names = [*EVERY_PANEL, *meta["panels"].get(identifier, [])]
            # A retired advocate is one a person took out of service: not seated
            seated = [existing[n].id for n in names if not existing[n].retired]
            self._advocates.set_panel(taxonomy_id, seated)
        return made

    def _read_starter_advocates(self, meta: dict[str, Any]) -> dict[str, dict[str, str]]:
        """
        The personas of the starter advocates the dataset seats, by name; empty
        when the loader seats no advocates.

        Raises:
            ValueError: if the file lacks one of them, or one is incomplete or
                has a stated_bar that isn't text
        """
        if self._advocates is None or self._advocates_file is None:
            return {}
        data = json.loads(self._advocates_file.read_text(encoding="utf-8"))
        personas: dict[str, dict[str, str]] = {}
        for entry in data.get("advocates", []):
            fields = ("name", "constituent", "perspective")
            if not all(isinstance(entry.get(k), str) and entry[k].strip() for k in fields):
                raise ValueError(
                    f"A starter advocate needs a name, constituent and perspective: {entry}"
                )
            bar = entry.get("stated_bar")
            if bar is not None and not isinstance(bar, str):
                raise ValueError(f"A starter advocate's stated_bar must be text: {entry}")
            personas[entry["name"]] = entry
        missing = [n for n in self._wanted_advocates(meta) if n not in personas]
        if missing:
            raise ValueError(f"No starter advocate named {', '.join(missing)}")
        return personas

    # ------------------------------------------------------------------ #
    # Canon                                                               #
    # ------------------------------------------------------------------ #

    def _load_canon(
        self, meta: dict[str, Any], run_id: str
    ) -> tuple[dict[str, int], dict[str, str]]:
        """
        Write the canon, unless one of its taxonomies already exists (then
        nothing of it is written).

        Returns:
            The LoadResult counts, and the created taxonomies' ids by identifier
        """
        dataset_dir = self._canon_root / meta["directory"]
        canon = self._read_canon(dataset_dir)
        papers = self._read_papers(dataset_dir)

        # ---- Pre-flight: idempotency check ---------------------------------- #
        for tax in canon.get("taxonomies", []):
            if self._repo.get_by_identifier(tax["identifier"]) is not None:
                return dict.fromkeys(_COUNT_FIELDS, 0), {}
        # ---- Step 1: Taxonomies -------------------------------------------- #
        taxonomy_slug_to_id: dict[str, str] = {}
        for tax in canon.get("taxonomies", []):
            domain_tax = Taxonomy(
                id=str(uuid.uuid4()),
                identifier=tax["identifier"],
                title=tax["title"],
                description=tax.get("description"),
                color=tax.get("color"),
                status=self._coerce_status(tax.get("status")),
            )
            saved = self._repo.save_taxonomy(domain_tax)
            assert saved.identifier is not None
            taxonomy_slug_to_id[saved.identifier] = saved.id

        # ---- Step 2: Concept schemes --------------------------------------- #
        scheme_slug_to_id: dict[str, str] = {}
        scheme_slug_to_taxonomy_id: dict[str, str] = {}
        for scheme in canon.get("concept_schemes", []):
            tax_slug = scheme["taxonomy_identifier"]
            tax_id = taxonomy_slug_to_id.get(tax_slug)
            if tax_id is None:
                raise ValueError(
                    f"Concept scheme '{scheme['identifier']}' references unknown "
                    f"taxonomy '{tax_slug}'"
                )
            domain_scheme = ConceptScheme(
                id=str(uuid.uuid4()),
                taxonomy_id=tax_id,
                identifier=scheme["identifier"],
                title=scheme["title"],
                description=scheme.get("description"),
                color=scheme.get("color"),
                status=self._coerce_status(scheme.get("status")),
            )
            saved_scheme = self._repo.save_concept_scheme(domain_scheme)
            assert saved_scheme.identifier is not None
            scheme_slug_to_id[saved_scheme.identifier] = saved_scheme.id
            scheme_slug_to_taxonomy_id[saved_scheme.identifier] = tax_id

        # ---- Step 3: Property definitions ---------------------------------- #
        property_defs_count = 0
        for prop in canon.get("property_definitions", []):
            domain_prop = PropertyDefinition(
                id=str(uuid.uuid4()),
                identifier=prop["identifier"],
                title=prop["title"],
                description=prop.get("description"),
                lexical_senses=self._coerce_lexical_senses(prop.get("lexical_senses")),
                status=Status.PUBLISHED,
                source_run_id=run_id,
            )
            self._repo.save_property_definition(domain_prop)
            property_defs_count += 1

        # ---- Step 4: Classes (topologically sorted by parent_class_identifier) #
        external_refs_by_class_slug = self._collect_external_refs(papers)

        sorted_classes = self._topological_sort_classes(canon.get("class_hierarchy", []))
        class_slug_to_id: dict[str, str] = {}
        external_refs_attached = 0
        for cls_data in sorted_classes:
            scheme_slug = cls_data["concept_scheme_identifier"]
            scheme_id = scheme_slug_to_id.get(scheme_slug)
            if scheme_id is None:
                raise ValueError(
                    f"Class '{cls_data['identifier']}' references unknown "
                    f"concept scheme '{scheme_slug}'"
                )
            tax_id = scheme_slug_to_taxonomy_id[scheme_slug]

            parent_slug = cls_data.get("parent_class_identifier")
            parent_id: str | None = None
            if parent_slug:
                parent_id = class_slug_to_id.get(parent_slug)
                if parent_id is None:
                    raise ValueError(
                        f"Class '{cls_data['identifier']}' references unknown "
                        f"parent class '{parent_slug}'"
                    )

            ext_refs = external_refs_by_class_slug.get(cls_data["identifier"], [])
            external_refs_attached += len(ext_refs)

            domain_cls = Class(
                id=str(uuid.uuid4()),
                concept_scheme_id=scheme_id,
                taxonomy_id=tax_id,
                identifier=cls_data["identifier"],
                title=cls_data["title"],
                description=cls_data.get("description"),
                color=cls_data.get("color"),
                parent_class_id=parent_id,
                external_references=ext_refs,
                lexical_senses=self._coerce_lexical_senses(cls_data.get("lexical_senses")),
                status=Status.PUBLISHED,
                source_run_id=run_id,
            )
            saved_cls = self._repo.save_class(domain_cls)
            assert saved_cls.identifier is not None
            class_slug_to_id[saved_cls.identifier] = saved_cls.id

        counts = {
            "taxonomies": len(taxonomy_slug_to_id),
            "concept_schemes": len(scheme_slug_to_id),
            "classes": len(class_slug_to_id),
            "property_definitions": property_defs_count,
            "individuals": 0,
            "relationships": 0,
            "external_references": external_refs_attached,
        }
        return counts, taxonomy_slug_to_id

    # ------------------------------------------------------------------ #
    # Helpers                                                             #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _coerce_status(value: Any) -> Status:
        """Coerce a string status from canon JSON to the Status enum."""
        if isinstance(value, str):
            try:
                return Status(value)
            except ValueError:
                return Status.PUBLISHED
        return Status.PUBLISHED

    @staticmethod
    def _coerce_lexical_senses(value: Any) -> list[LexicalSense]:
        """Coerce a list of lexical-sense dicts into LexicalSense value objects."""
        if not value:
            return []
        result: list[LexicalSense] = []
        for entry in value:
            if isinstance(entry, dict) and {"label", "language_code", "sense_type"} <= entry.keys():
                result.append(
                    LexicalSense(
                        label=entry["label"],
                        language_code=entry["language_code"],
                        sense_type=entry["sense_type"],
                    )
                )
        return result

    @staticmethod
    def _read_canon(dataset_dir: Path) -> dict[str, Any]:
        """Read and parse the canon.json master file for a dataset."""
        canon_path = dataset_dir / "canon.json"
        if not canon_path.is_file():
            raise FileNotFoundError(f"canon.json not found in {dataset_dir}")
        return json.loads(canon_path.read_text(encoding="utf-8"))

    @staticmethod
    def _read_papers(dataset_dir: Path) -> dict[str, dict[str, Any]]:
        """Read all paper_*.json fixtures and return them keyed by 'name'."""
        papers: dict[str, dict[str, Any]] = {}
        for path in sorted(dataset_dir.glob("paper_*.json")):
            try:
                paper = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                logger.warning("Skipping malformed paper fixture %s: %s", path, exc)
                continue
            key = paper.get("name") or path.stem.replace("paper_", "")
            papers[key] = paper
        return papers

    @staticmethod
    def _collect_external_refs(
        papers: dict[str, dict[str, Any]],
    ) -> dict[str, list[ExternalReference]]:
        """
        Build a class-slug -> list[ExternalReference] map from all paper fixtures.

        Deduplicates by (source, identifier) so the same external reference
        mentioned in multiple papers is attached once.
        """
        accumulator: dict[str, dict[tuple[str, str], ExternalReference]] = defaultdict(dict)
        for paper in papers.values():
            for ref in paper.get("expected_external_refs", []):
                class_slug = ref.get("class_identifier") or ref.get("class_title")
                source = ref.get("source")
                identifier = ref.get("identifier")
                if not (class_slug and source and identifier):
                    continue
                key = (source, identifier)
                metadata = ref.get("metadata")
                external_ref = ExternalReference(
                    source=source,
                    identifier=identifier,
                    uri=ref.get("uri"),
                    metadata=(
                        MappingProxyType(dict(metadata)) if isinstance(metadata, dict) else None
                    ),
                )
                accumulator[class_slug][key] = external_ref
        return {slug: list(refs.values()) for slug, refs in accumulator.items()}

    @staticmethod
    def _topological_sort_classes(
        classes: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """
        Topologically sort canon classes so each class is preceded by its parent.

        Classes with no parent (parent_class_identifier is None) come first.
        Raises ValueError if a cycle is detected.
        """
        remaining = {c["identifier"]: c for c in classes}
        ordered: list[dict[str, Any]] = []
        placed: set[str] = set()

        # Iterate until everything is placed; bail on cycles.
        max_iterations = len(remaining) + 1
        while remaining and max_iterations > 0:
            progress = False
            for slug, cls in list(remaining.items()):
                parent = cls.get("parent_class_identifier")
                if parent is None or parent in placed:
                    ordered.append(cls)
                    placed.add(slug)
                    del remaining[slug]
                    progress = True
            if not progress:
                raise ValueError(
                    "Cycle or dangling parent reference detected in canon "
                    f"class_hierarchy among: {list(remaining.keys())}"
                )
            max_iterations -= 1

        return ordered
