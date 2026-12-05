# Context Studio Back-End Architecture Design

## Hexagonal Architecture with Domain-Driven Design

**Date:** 2026-03-13
**Status:** Active — greenfield build
**Scope:** Back-end (`/local-server`) re-architecture

---

## 1. Motivation

Context Studio has grown organically into a capable knowledge graph platform, but the current codebase suffers from three structural problems that limit velocity and flexibility:

1. **Inconsistent terminology.** The domain layer uses ad-hoc names (`StructureNode`, `node_type=layer|domain|term`, `StructureNodeLink`) rather than industry-standard ontology terms. This creates a translation burden for anyone familiar with OWL/RDF/SKOS and makes integration with external tooling harder than it should be.

2. **Blurred boundaries.** Business logic, persistence concerns, and external API calls are intermixed. Services like `NodeService` directly import SQLAlchemy models and issue queries, while API route handlers sometimes contain business rules. This makes it difficult to test domain logic in isolation or swap infrastructure components.

3. **Monolithic service factory.** The `ServiceFactory` has become a god-object that knows about every service in the system. Adding a new capability requires touching multiple unrelated files, and the flat `services/` directory makes it hard to reason about module boundaries.

The re-architecture addresses all three by adopting a **hexagonal (ports & adapters) architecture** organized around **bounded contexts** with **standardized ontology terminology**.

---

## 2. Terminology Alignment

The single most impactful change is adopting standard knowledge representation terminology throughout the codebase. This table maps current names to their replacements:

| Current Term | New Term | Standard Basis | Notes |
|---|---|---|---|
| `StructureNode` (node_type=layer) | `Taxonomy` | Organizational grouping | Top-level container for a classification hierarchy |
| `StructureNode` (node_type=domain) | `ConceptScheme` | SKOS:ConceptScheme | A coherent group of concepts within a taxonomy |
| `StructureNode` (node_type=term) | `Class` | OWL:Class / rdfs:Class | A concept in the ontology that can be instantiated |
| (not yet implemented) | `Individual` | OWL:NamedIndividual | A concrete instance of a Class |
| `StructureNodeLink` | `Relationship` | — | A directed, typed edge between two nodes |
| `predicate` (on links) | `ObjectProperty` | OWL:ObjectProperty | The type/label of a relationship between entities |
| `Predicate` (table) | `PropertyDefinition` | OWL:ObjectProperty | The registry of defined object properties. Named `PropertyDefinition` (not `ObjectProperty`) because it's a *definition record*, not the property itself. Corresponds to OWL's `ObjectProperty` concept. |
| `attributes` (JSON on node) | `DataPropertyValue` | OWL:DatatypeProperty | Literal-valued attributes on a class or individual (already stored as JSON; formalized as value object) |
| `ChangeEvent` | `ChangeEvent` | (no change) | Already clear |
| `PipelineFlavor` | `PipelineConfiguration` | — | Clearer name; "flavor" is informal |
| `reference_links` (JSON) | `ExternalReference` | — | Links to external knowledge sources |
| `word_senses` (JSON) | `LexicalSense` | — | WordNet/lexical disambiguation data |

### Hierarchy Relationships

| Current Pattern | New Term | Standard |
|---|---|---|
| Layer → Domain (parent_node_id) | Taxonomy → ConceptScheme containment | Organizational |
| Domain → Term (parent_node_id) | ConceptScheme → Class membership | SKOS:inScheme-like |
| Term → Term (parent_node_id) | Class → Class subclass hierarchy | rdfs:subClassOf |
| (future) Class → Individual | Instantiation | rdf:type |

---

## 3. Hexagonal Architecture Overview

```
                    ┌─────────────────────────────────────┐
                    │          Driving Adapters            │
                    │  (FastAPI routes, CLI, WebSocket)    │
                    └──────────────┬──────────────────────┘
                                   │
                          ╔════════╧═════════╗
                          ║   Driving Ports   ║
                          ║   (Use Cases /    ║
                          ║    Commands /     ║
                          ║    Queries)       ║
                          ╚════════╤═════════╝
                                   │
                    ┌──────────────┴──────────────────────┐
                    │                                      │
                    │          DOMAIN CORE                 │
                    │                                      │
                    │   ┌────────────────────────────┐    │
                    │   │     Domain Entities         │    │
                    │   │  (Class, Individual,        │    │
                    │   │   ObjectProperty, etc.)     │    │
                    │   └────────────────────────────┘    │
                    │                                      │
                    │   ┌────────────────────────────┐    │
                    │   │     Domain Services         │    │
                    │   │  (OntologyService,          │    │
                    │   │   GraphAnalysisService,     │    │
                    │   │   VersioningService)        │    │
                    │   └────────────────────────────┘    │
                    │                                      │
                    │   ┌────────────────────────────┐    │
                    │   │     Domain Events           │    │
                    │   │  (ClassCreated,             │    │
                    │   │   RelationshipChanged, ...) │    │
                    │   └────────────────────────────┘    │
                    │                                      │
                    └──────────────┬──────────────────────┘
                                   │
                          ╔════════╧═════════╗
                          ║  Driven Ports     ║
                          ║  (Repository,     ║
                          ║   Embedding,      ║
                          ║   LLM, Reference  ║
                          ║   interfaces)     ║
                          ╚════════╤═════════╝
                                   │
                    ┌──────────────┴──────────────────────┐
                    │          Driven Adapters             │
                    │  (SQLite repos, SentenceTransformer, │
                    │   OpenAI/Anthropic clients,          │
                    │   ConceptNet/DBpedia/Wikidata)       │
                    └─────────────────────────────────────┘
```

### Key Principle: Dependency Rule

All dependencies point inward. The domain core has **zero imports** from infrastructure, framework, or adapter code. It depends only on Python standard library and its own port interfaces (defined as abstract base classes or Protocols).

---

## 4. Bounded Contexts

The system decomposes into the bounded contexts below. Each context owns its domain entities, ports, and use cases. A context may depend on another context's ports (reading its repository ports included), entities, value objects, exceptions, public functions and its application service's public methods; the service is injected at the composition root, never constructed. It never touches another context's repository implementations, adapters or private members, and never shares state through ambient globals. The rule, the dependency graph and its one known exception are in `domain_model_design.md` §11, and `scripts/check_domain_imports.py` checks it.

### 4.1 Ontology Management (Core)

**Responsibility:** CRUD and validation for the knowledge graph schema—taxonomies, concept schemes, classes, individuals, property definitions, and relationships.

**Domain Entities:**
- `Taxonomy` — top-level organizational container
- `ConceptScheme` — a coherent grouping of classes
- `Class` — an ontology concept (the "term" replacement)
- `Individual` — a concrete instance of a class (future)
- `PropertyDefinition` — a defined relationship type (object property)
- `DataPropertyDefinition` — a defined attribute type (data property, future)
- `Relationship` — a typed, directed edge between two entities
- `ExternalReference` — a link to an external knowledge source
- `LexicalSense` — word sense disambiguation data

**Driving Ports (Use Cases):**
- `CreateClass`, `UpdateClass`, `DeleteClass`, `GetClass`, `SearchClasses`
- `CreateRelationship`, `UpdateRelationship`, `DeleteRelationship`
- `ManagePropertyDefinitions` (CRUD for object properties)
- `ManageTaxonomies`, `ManageConceptSchemes`
- `LinkExternalReference`, `ResolveLexicalSense`

**Driven Ports:**
- `OntologyRepository` — persistence of all ontology entities
- `EmbeddingService` — generate vector embeddings for search
- `EventPublisher` — emit domain events

### 4.2 Graph Analysis

**Responsibility:** In-memory graph construction, traversal, metrics, SPARQL queries, and network analysis.

**Domain Entities:**
- `KnowledgeGraph` — the in-memory graph representation
- `GraphMetrics` — centrality, density, community results
- `PathResult`, `SubgraphResult`

**Driving Ports:**
- `BuildGraph`, `QueryGraph`, `AnalyzeNetwork`, `ExecuteSPARQL`

**Driven Ports:**
- `OntologyRepository` — read ontology data to build the graph
- `GraphEngine` — abstraction over NetworkX
- `SemanticQueryEngine` — abstraction over RDFLib

### 4.3 Knowledge Extraction (RAG + NLP)

**Responsibility:** Extract entities from text using the RAG pipeline, NLP processing, and external knowledge enrichment.

**Domain Entities:**
- `ExtractionResult` — entities extracted from text
- `ExtractionLayer` — one stage of the pipeline
- `ProcessingMetrics`

**Driving Ports:**
- `ExtractEntities`, `AnalyzeText`, `EnrichFromReferences`

**Driven Ports:**
- `LLMProvider` — abstraction over OpenAI/Anthropic/etc.
- `NLPProcessor` — abstraction over spaCy pipeline
- `ReferenceSource` — abstraction over ConceptNet/DBpedia/Wikidata
- `OntologyRepository` — read existing KG for context

### 4.4 LLM Pipeline Management

**Responsibility:** Configuration and execution of LLM-powered processing pipelines.

**Domain Entities:**
- `PipelineConfiguration` — replaces `PipelineFlavor`
- `Execution` — a traced LLM call with inputs/outputs/metrics

**Driving Ports:**
- `ManagePipelines` (CRUD)
- `ExecutePipeline`, `TraceExecution`

**Driven Ports:**
- `PipelineRepository` — persistence for configurations and execution logs
- `LLMProvider` — the actual LLM call interface

### 4.5 Version Control & Collaboration

**Responsibility:** Change tracking, change proposals (review and apply), revert, and sync.

> **Retired (#1369):** the versioning `Changeset` / `Proposal` / conflict resolution (and the `EntityVersion` snapshots its merge wrote) were removed in favour of `ChangeProposal` (`domain/versioning/proposals.py`, `proposal_service.py`, `/api/proposals`). The context now covers change events, change proposals, revert and sync.

**Domain Entities:**
- `ChangeEvent` — an atomic change record
- `ChangeProposal`, `ProposedOperation`

**Driving Ports:**
- `TrackChanges`
- `ProposeChanges`, `ApplyProposal`, `RevertRun`
- `SyncWorkspace`

**Driven Ports:**
- `ChangeRepository` — persistence for change events
- `ChangeProposalRepository` — persistence for change proposals and their operations
- `SyncTarget` — abstraction over S3/DuckDB sync
- `OntologyRepository` — read current state for diff computation

### 4.6 System Administration

**Responsibility:** Health monitoring, configuration management, background tasks, database management.

**Domain Entities:**
- `SystemHealth`, `ServiceMetrics`
- `BackgroundTask`
- `AppConfiguration`

**Driving Ports:**
- `CheckHealth`, `GetMetrics`
- `ManageBackgroundTasks`
- `ManageConfiguration`

**Driven Ports:**
- `ConfigurationStore` — persistence for config
- `MetricsCollector` — system metrics gathering

### 4.7 Mappings

**Responsibility:** Mappings between taxonomies (#1733): a directional, ordered set of typed rules that reads a model in a source taxonomy as a model in a target taxonomy, such as the DR spec as C4. Context Studio stores, reviews and checks mappings; a client such as DR's engine runs them. A mapping belongs to its source taxonomy, so its changes are proposed there, as `mapping` and `mapping_rule` operations.

**Domain Entities:**
- `Mapping` — source and target taxonomy, identifier, settings
- `MappingRule` — one of six kinds (element, identity, containment, fold, relationship, derived), its params, position and SSSOM-style `Curation`
- `RuleReference` — each entity a rule or a mapping's settings names, with its side and role

**Driving Ports:**
- `MappingService` — the write path (each write publishes a `Mapping*` or `MappingRule*` event the change recorder stores) and the reads

**Driven Ports:**
- `MappingRepository` — mappings, rules and their references

### 4.8 Advocacy

**Responsibility:** Advocates (#1776): reusable personas that each speak for one constituent of a taxonomy, defined once in the workspace and seated on taxonomies' panels, one panel per taxonomy. Their opinions on a change proposal are advice only; people decide. An advocate's version goes up with every edit to its persona, and its digest is computed from the persona, so an opinion can name the persona it was given under. Each version of the persona is kept once (`advocate_versions`), so that persona can always be shown.

An opinion records the state of what it was given on: its operation's `amended_at`, or for an opinion on the whole proposal a digest of every operation it still proposes. Staleness is worked out on read, never stored (#1778): an opinion is stale once its operation is amended or withdrawn, the proposal's operations change, or its advocate is edited. Stale opinions are kept. Recording an opinion writes no decision and changes no operation.

Opinions come from the `advocate_review` pipeline (#1779, `domain/pipelines/advocate_review/`). It builds one briefing per run without an LLM: the taxonomy summary, the proposal, and per operation its change, an evidence pack and the schema neighbourhood. It then asks each advocate on the panel (or those named), with the persona as the system prompt and the model from the advocate's `configuration_ref` or the run's configuration. Before answering, an advocate may look the taxonomy up (#1782): read-only search, get entity, relationships and neighbours, limited to the proposal's taxonomy (`adapters/chat/taxonomy_tools.py`) and read before the proposal is applied, run through the chat model's tool loop (`domain/chat/tool_loop.py`, shared with the chat assistant) for at most `lookup_rounds` rounds (default 4). Each lookup is recorded on the opinions it led to (`tool_calls`). With `lookup_rounds: 0`, or no chat provider for the model, the advocate is asked in one JSON call with no tools. A malformed answer is dropped with a warning. A failed call records nothing and is named in the run's output. Opinions carry the run id and the advocate's version. `advise()` is a plain function other pipelines can call.

Over REST (#1780, `adapters/web/advocate_routes.py`): `/api/advocates` (DELETE retires), `/api/taxonomies/{id}/advocates` (the panel), `POST /api/proposals/{id}/opinions/runs` (starts an `advocate_review` run in the background, refused up front when there is nobody to ask) and `GET /api/proposals/{id}/opinions` (by operation, stale ones marked with why).

**Domain Entities:**
- `Advocate` — name (unique), constituent, perspective (markdown), optional `stated_bar` (markdown: when it opposes and when a doubt is only a concern; in the digest only when set, and in the `advocate_review` prompt only when set), optional `configuration_ref`, version, digest (computed), `retired_at`
- `AdvocateVersion` — one kept version of an advocate's persona, with its digest
- `AdvocateOpinion` — proposal, operation id and seq (both null for the whole proposal), advocate id, version and digest, run id, stance (support, oppose, concern, no view), rationale, cited ids, an optional suggested change, the taxonomy lookups made for it (`tool_calls`), `operation_state`

**Driving Ports:**
- `AdvocateService` — create, edit and retire advocates (retiring takes one off every panel), set and read a taxonomy's panel, and say which advocates a review asks (those named, or the panel; refused when there is nobody to ask)
- `OpinionService` — record an advocate's opinion on an operation or a whole proposal, and read a proposal's or an operation's opinions, each with why it is stale

**Driven Ports:**
- `AdvocateRepository` — advocates, their kept persona versions (`advocate_versions`) and the `taxonomy_advocates` panel rows
- `AdvocateOpinionRepository` — the `advocate_opinions` rows, by proposal and by operation

### 4.9 Litmus

**Responsibility:** Litmus tests (#1993, design in #1333): yes/no questions a taxonomy keeps to tell apart classes extraction confuses, such as "does the text name something that could go wrong?" between a risk and an assessment. A test sits on the classes, predicates, individuals or relationships of its taxonomy that it tells apart, each with a polarity (a yes points toward it, or away), and carries examples: a snippet, the expected answer, a one-line reason and where it came from (gold, reviewer or draft). Tests are created and changed only through proposals on their taxonomy, as `litmus_test`, `litmus_attachment` and `litmus_example` operations. A test is a draft until measuring it against its examples (#1994) makes it kept; no proposal can. In v1 tests only advise: nothing retypes anything because of one. A reviewer's why on an extracted individual (#1995: what it should have been, and one line on why) becomes such a proposal through `ReviewWhyService` in Versioning: an example of origin reviewer on each test between the two classes, or a draft test that tells them apart, held for review. An attachment whose entity is later deleted stays and reads as not found; deleting a taxonomy deletes its tests.

**Domain Entities:**
- `LitmusTest` — taxonomy, identifier (unique in it), question, state (draft, kept, retired), measured agreement and example count
- `LitmusAttachment` — test, entity kind and id, polarity
- `LitmusExample` — test, snippet, expected answer, reason, origin

**Driving Ports:**
- `LitmusService` — the write path (each write publishes a `LitmusEntity*` event the change recorder stores, so a proposal reverts), the reads, and the check that an entity is in a taxonomy
- `LitmusMeasurement` — measures a test (#1994): asks its question of each example with a decision model (the configured `litmus.decision_model`, else the default), records the agreement and count on the test as a change, and applies the keep rule (`litmus.keep_agreement` on at least `litmus.keep_min_examples` examples: kept, else draft; retired stays retired)
- `LitmusAdvisor` — asks kept tests when `single_call` extraction types individuals (#1997): for each typed individual, the kept tests on its class or a sibling (same scheme and parent) are asked in one decision-model call, its passage as the state. A yes points the way of each attachment's polarity, a no the other way; the class with the clearly highest score, if not the typed one, is suggested. The answers and suggestion go on the individual's create operation as one evidence item (`{"label": "Litmus tests", "litmus": "<advice JSON>"}`), the review page shows them and offers the suggestion first under Or a better class, and the run's metadata records the calls, failures and cost under `litmus`. Advice never changes the class, and a failed call leaves that individual without advice

**Driven Ports:**
- `LitmusRepository` — tests, attachments and examples
- `DecisionModels` (Decision context) — the decision model that answers a test against its examples, and that answers kept tests about extracted individuals

Tests are drafted by the `litmus_drafting` pipeline (#1996, `domain/pipelines/litmus_drafting/`). It finds confusable class pairs of a taxonomy: those people retyped one into the other in gold, on the Review or the Compare page (most first), then siblings (same scheme and parent) whose embeddings are at least `min_similarity` alike (closest first). A pair a live test already sits on, or a test an open proposal would create, is skipped, and so is one with too little gold to measure. Per pair one LLM call reads both classes (definition, the taxonomy's notes on when to use the other, evidence signals) and a few gold passages of each, and writes one yes/no question and which class a yes means. `LitmusMeasurement.measure_draft` measures it on other gold passages of both classes, recording nothing. The drafts the keep rule would keep go into one review-only proposal: per test its create, an attachment toward the class a yes means and one away from the other, and the measured passages as gold examples. Applied, a test is a draft until it is measured in the library. The input `exclude_dataset_ids` keeps a holdout's gold out.

---

## 5. Target Directory Structure

```
local-server/
├── app.py                          # FastAPI app setup, lifespan, adapter wiring (composition root)
├── config.py                       # Configuration loading from config.json
│
├── domain/                         # THE CORE — zero infrastructure imports
│   ├── __init__.py
│   │
│   ├── ontology/                   # Bounded context: Ontology Management
│   │   ├── __init__.py
│   │   ├── entities.py             # Class, Taxonomy, ConceptScheme, Individual, etc.
│   │   ├── value_objects.py        # ExternalReference, LexicalSense, NodeType enum
│   │   ├── services.py             # OntologyService (business rules, validation)
│   │   ├── events.py               # ClassCreated, RelationshipChanged, etc.
│   │   └── ports.py                # OntologyRepository, EmbeddingService, EventPublisher
│   │
│   ├── graph/                      # Bounded context: Graph Analysis
│   │   ├── __init__.py
│   │   ├── entities.py             # KnowledgeGraph, GraphMetrics
│   │   ├── services.py             # GraphAnalysisService
│   │   └── ports.py                # GraphEngine, SemanticQueryEngine
│   │
│   ├── extraction/                 # Bounded context: Knowledge Extraction
│   │   ├── __init__.py
│   │   ├── entities.py             # ExtractionResult, ExtractionLayer
│   │   ├── services.py             # ExtractionService
│   │   └── ports.py                # LLMProvider, NLPProcessor, ReferenceSource
│   │
│   ├── pipeline/                   # Bounded context: LLM Pipeline Management
│   │   ├── __init__.py
│   │   ├── entities.py             # PipelineConfiguration, Execution
│   │   ├── services.py             # PipelineService
│   │   └── ports.py                # PipelineRepository, LLMProvider
│   │
│   ├── versioning/                 # Bounded context: Version Control & Collaboration
│   │   ├── __init__.py
│   │   ├── entities.py             # ChangeEvent
│   │   ├── proposals.py            # ChangeProposal, ProposedOperation
│   │   ├── proposal_service.py     # ProposalService (validate, apply, reject)
│   │   ├── revert_service.py       # RevertService (undo a batch run)
│   │   ├── approval_policy.py      # ApprovalPolicy, ApprovalPolicyService
│   │   ├── bundle_import.py        # BundleImportService
│   │   ├── in_use.py               # InUseInspector, DeleteBlockers
│   │   ├── events.py               # SyncCompleted
│   │   ├── exceptions.py           # Versioning domain errors
│   │   ├── value_objects.py        # ChangeOperation, SyncStatus, SyncResult
│   │   ├── services.py             # VersioningService (history, sync)
│   │   └── ports.py                # ChangeRepository, ChangeProposalRepository, SyncTarget
│   │
│   ├── mapping/                    # Bounded context: Mappings between taxonomies
│   │   ├── entities.py             # Mapping, MappingRule
│   │   ├── rules.py                # Per-kind params checks (check_params, check_settings)
│   │   ├── value_objects.py        # RuleKind, Side, EntityKind, RuleReference, Curation
│   │   ├── events.py               # Mapping*, MappingRule* events
│   │   ├── services.py             # MappingService
│   │   └── ports.py                # MappingRepository
│   │
│   ├── litmus/                     # Bounded context: Litmus tests that tell confusable classes apart
│   │   ├── entities.py             # LitmusTest, LitmusAttachment, LitmusExample
│   │   ├── value_objects.py        # LitmusState, AttachedKind, Polarity, ExampleOrigin
│   │   ├── events.py               # LitmusEntityCreated, LitmusEntityUpdated, LitmusEntityDeleted
│   │   ├── services.py             # LitmusService
│   │   ├── measurement.py          # LitmusMeasurement, KeepRule, DraftMeasurement
│   │   ├── drafting.py             # Naming and passages shared by what drafts tests
│   │   ├── advice.py               # LitmusAdvisor, LitmusAdvice: kept tests asked about typed individuals
│   │   └── ports.py                # LitmusRepository
│   │
│   ├── advocacy/                   # Bounded context: Advocates, taxonomy panels and opinions
│   │   ├── entities.py             # Advocate, AdvocateVersion
│   │   ├── exceptions.py           # Advocacy errors
│   │   ├── opinions.py             # AdvocateOpinion, staleness, OpinionService
│   │   ├── services.py             # AdvocateService
│   │   └── ports.py                # AdvocateRepository, AdvocateOpinionRepository
│   │
│   └── admin/                      # Bounded context: System Administration
│       ├── __init__.py
│       ├── entities.py             # SystemHealth, BackgroundTask
│       ├── services.py             # AdminService
│       └── ports.py                # ConfigurationStore, MetricsCollector
│
├── adapters/                       # Infrastructure implementations
│   ├── __init__.py
│   │
│   ├── persistence/                # Driven: Database adapters
│   │   ├── __init__.py
│   │   └── sqlite/
│   │       ├── __init__.py
│   │       ├── models.py           # SQLAlchemy ORM models (source of truth for schema)
│   │       ├── ontology_repo.py    # Implements OntologyRepository
│   │       ├── change_repo.py      # Implements ChangeRepository
│   │       ├── pipeline_repo.py    # Implements PipelineRepository
│   │       ├── connection.py       # Connection management, engine factory
│   │       ├── alembic.ini         # Alembic configuration
│   │       ├── env.py              # Alembic env (points to models.py metadata)
│   │       └── versions/           # Auto-generated Alembic migration scripts
│   │
│   ├── embedding/                  # Driven: Embedding generation
│   │   ├── __init__.py
│   │   └── sentence_transformer.py # Implements EmbeddingService
│   │
│   ├── llm/                        # Driven: LLM providers
│   │   ├── __init__.py
│   │   ├── openai_provider.py      # Implements LLMProvider for OpenAI
│   │   ├── anthropic_provider.py   # Implements LLMProvider for Anthropic
│   │   └── provider_router.py      # Routes to correct provider based on config
│   │
│   ├── nlp/                        # Driven: NLP processing
│   │   ├── __init__.py
│   │   └── spacy_processor.py      # Implements NLPProcessor
│   │
│   ├── reference/                  # Driven: External knowledge sources
│   │   ├── __init__.py
│   │   ├── conceptnet.py           # Implements ReferenceSource
│   │   ├── dbpedia.py
│   │   ├── wikidata.py
│   │   ├── schema_org.py
│   │   └── cache.py                # SQLite caching adapter for reference API responses
│   │
│   ├── sync/                       # Driven: Synchronization
│   │   ├── __init__.py
│   │   ├── s3_sync.py              # Implements SyncTarget for S3
│   │   └── duckdb_sync.py          # DuckDB/Parquet sync
│   │
│   └── web/                        # Driving: HTTP API adapters
│       ├── __init__.py
│       ├── ontology_routes.py
│       ├── graph_routes.py
│       ├── extraction_routes.py
│       ├── pipeline_routes.py
│       ├── versioning_routes.py
│       ├── admin_routes.py
│       ├── schemas/                # Pydantic request/response models (per context)
│       └── dependencies.py         # FastAPI dependency injection wiring
│
├── tests/
│   ├── unit/                       # Pure domain logic tests (no DB, no network)
│   │   └── domain/
│   │       ├── test_ontology_service.py
│   │       ├── test_graph_service.py
│   │       └── ...
│   ├── integration/                # Tests with real SQLite adapters
│   │   ├── test_ontology_api.py
│   │   └── ...
│   ├── e2e/                        # Full-stack tests with real external services
│   │   └── ...
│   └── performance/
│       └── ...
│
├── documentation/
│   ├── claudes_thoughts/
│   └── openapi.json
│
├── scripts/
│   ├── check_domain_imports.py     # Verify domain/ has no infrastructure imports
│   └── update_api_specs.py
│
└── utils/
    └── logger.py
```

---

## 6. Port Interface Definitions

Ports are defined as Python `Protocol` classes (or ABCs) in each bounded context's `ports.py`. They define **what** the domain needs without saying **how** it's provided.

### 6.1 Core Ports

```python
# domain/ontology/ports.py

from typing import Protocol, Optional, Sequence
from domain.ontology.entities import Class, Taxonomy, ConceptScheme, Relationship, PropertyDefinition
from domain.ontology.value_objects import NodeType, SearchCriteria

class OntologyRepository(Protocol):
    """Port for persisting and retrieving ontology entities."""

    def get_class(self, class_id: str) -> Optional[Class]: ...
    def list_classes(self, scheme_id: Optional[str] = None,
                     parent_id: Optional[str] = None) -> Sequence[Class]: ...
    def save_class(self, cls: Class) -> Class: ...
    def delete_class(self, class_id: str) -> bool: ...
    def search_classes(self, criteria: SearchCriteria) -> Sequence[Class]: ...

    def get_taxonomy(self, taxonomy_id: str) -> Optional[Taxonomy]: ...
    def list_taxonomies(self) -> Sequence[Taxonomy]: ...
    def save_taxonomy(self, taxonomy: Taxonomy) -> Taxonomy: ...
    def delete_taxonomy(self, taxonomy_id: str) -> bool: ...

    def get_concept_scheme(self, scheme_id: str) -> Optional[ConceptScheme]: ...
    def list_concept_schemes(self, taxonomy_id: Optional[str] = None) -> Sequence[ConceptScheme]: ...
    def save_concept_scheme(self, scheme: ConceptScheme) -> ConceptScheme: ...
    def delete_concept_scheme(self, scheme_id: str) -> bool: ...

    def get_relationship(self, rel_id: str) -> Optional[Relationship]: ...
    def list_relationships(self, source_id: Optional[str] = None,
                           target_id: Optional[str] = None) -> Sequence[Relationship]: ...
    def save_relationship(self, rel: Relationship) -> Relationship: ...
    def delete_relationship(self, rel_id: str) -> bool: ...

    def get_property_definition(self, prop_id: str) -> Optional[PropertyDefinition]: ...
    def list_property_definitions(self) -> Sequence[PropertyDefinition]: ...
    def save_property_definition(self, prop: PropertyDefinition) -> PropertyDefinition: ...
    def delete_property_definition(self, prop_id: str) -> bool: ...


class EmbeddingService(Protocol):
    """Port for generating vector embeddings."""

    def embed_text(self, text: str) -> list[float]: ...
    def embed_batch(self, texts: list[str]) -> list[list[float]]: ...


class EventPublisher(Protocol):
    """Port for publishing domain events."""

    def publish(self, event: "DomainEvent") -> None: ...
```

```python
# domain/extraction/ports.py

from typing import Protocol, Sequence, Optional
from domain.extraction.entities import ExtractionResult

class LLMProvider(Protocol):
    """Port for LLM inference."""

    def complete(self, system_prompt: str, user_prompt: str,
                 model: str, temperature: float = 0.0,
                 max_tokens: Optional[int] = None) -> str: ...

    def is_available(self, model: str) -> bool: ...


class NLPProcessor(Protocol):
    """Port for NLP text processing."""

    def process(self, text: str) -> "NLPResult": ...
    def extract_entities(self, text: str) -> Sequence["Entity"]: ...


class ReferenceSource(Protocol):
    """Port for querying external knowledge sources."""

    def query(self, term: str, limit: int = 10) -> Sequence["ReferenceResult"]: ...
    def get_relations(self, uri: str) -> Sequence["Relation"]: ...
```

```python
# domain/graph/ports.py

from typing import Protocol, Sequence, Optional, Any

class GraphEngine(Protocol):
    """Port for graph computation (abstracts NetworkX)."""

    def build_from_nodes_and_edges(self, nodes: Sequence, edges: Sequence) -> None: ...
    def shortest_path(self, source: str, target: str) -> Sequence[str]: ...
    def centrality(self, algorithm: str = "betweenness") -> dict[str, float]: ...
    def communities(self) -> Sequence[set[str]]: ...
    def subgraph(self, node_ids: Sequence[str]) -> Any: ...


class SemanticQueryEngine(Protocol):
    """Port for semantic/SPARQL queries (abstracts RDFLib)."""

    def load_ontology(self, nodes: Sequence, edges: Sequence) -> None: ...
    def execute_sparql(self, query: str) -> Sequence[dict]: ...
```

### 6.2 Cross-Cutting Ports

```python
# domain/versioning/ports.py

class ChangeRepository(Protocol):
    """Port for persisting change events."""

    def record_change(self, event: "ChangeEvent") -> "ChangeEvent": ...
    def get_changes(self, entity_id: str) -> Sequence["ChangeEvent"]: ...


class SyncTarget(Protocol):
    """Port for remote synchronization."""

    def push_changes(self, changes: Sequence["ChangeEvent"]) -> "SyncResult": ...
    def pull_changes(self, since: "datetime") -> Sequence["ChangeEvent"]: ...
```

---

## 7. Adapter Wiring

The `app.py` lifespan function becomes the **composition root** where adapters are instantiated and injected into domain services:

```python
# Conceptual wiring in app.py

from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.embedding.sentence_transformer import SentenceTransformerEmbedding
from adapters.llm.provider_router import LLMProviderRouter
from domain.ontology.services import OntologyService
from domain.graph.services import GraphAnalysisService

async def lifespan(app: FastAPI):
    # Create driven adapters
    db_engine = create_engine(config.database_url)
    ontology_repo = SQLiteOntologyRepository(db_engine)
    embedding_svc = SentenceTransformerEmbedding()
    event_publisher = InProcessEventPublisher()
    llm_provider = LLMProviderRouter(config.llm)

    # Create domain services (injected with ports, not concrete adapters)
    ontology_service = OntologyService(
        repository=ontology_repo,
        embedding=embedding_svc,
        events=event_publisher,
    )
    graph_service = GraphAnalysisService(
        repository=ontology_repo,
        graph_engine=NetworkXGraphEngine(),
        query_engine=RDFLibQueryEngine(),
    )

    # Store on app.state for dependency injection into routes
    app.state.ontology_service = ontology_service
    app.state.graph_service = graph_service
    # ...

    yield

    # Cleanup
    db_engine.dispose()
```

---

## 8. Domain Entity Design

Domain entities are plain Python dataclasses or Pydantic models with **no SQLAlchemy dependency**. They carry identity, enforce invariants, and define behavior.

```python
# domain/ontology/entities.py (conceptual)

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Sequence
from domain.ontology.value_objects import NodeType

@dataclass
class Class:
    """An ontology class representing a concept that can be instantiated."""
    id: str
    title: str
    definition: Optional[str] = None
    node_type: NodeType = NodeType.CLASS
    parent_id: Optional[str] = None           # subClassOf relationship
    concept_scheme_id: Optional[str] = None   # which scheme this belongs to
    property_definition_id: Optional[str] = None  # structural property
    external_references: list["ExternalReference"] = field(default_factory=list)
    lexical_senses: list["LexicalSense"] = field(default_factory=list)
    data_properties: dict[str, Any] = field(default_factory=dict)
    version: int = 1
    created_at: Optional[datetime] = None
    last_modified: Optional[datetime] = None

    def rename(self, new_title: str) -> "ClassRenamed":
        """Rename the class and return a domain event."""
        old_title = self.title
        self.title = new_title
        return ClassRenamed(class_id=self.id, old_title=old_title, new_title=new_title)

    def add_subclass_of(self, parent_id: str) -> None:
        """Set the parent class (subClassOf relationship)."""
        if parent_id == self.id:
            raise ValueError("A class cannot be its own parent")
        self.parent_id = parent_id
```

---

## 9. Testing Strategy

The hexagonal architecture enables three distinct testing tiers:

### Tier 1: Domain Unit Tests (fast, no I/O)
Test domain services with mock/fake port implementations. These run in milliseconds and validate business rules.

```python
def test_class_cannot_be_its_own_parent():
    cls = Class(id="1", title="Database")
    with pytest.raises(ValueError):
        cls.add_subclass_of("1")
```

### Tier 2: Adapter Integration Tests (moderate, real I/O)
Test that adapters correctly implement ports against real infrastructure (SQLite in-memory, etc.).

```python
def test_sqlite_repo_saves_and_retrieves_class():
    repo = SQLiteOntologyRepository(in_memory_engine)
    cls = Class(id="1", title="Database")
    repo.save_class(cls)
    retrieved = repo.get_class("1")
    assert retrieved.title == "Database"
```

### Tier 3: End-to-End Tests (slow, full stack)
Test through the FastAPI routes with real adapters wired together.

---

## 10. Enterprise Extensibility

The adapter pattern directly enables future enterprise deployments:

| Concern | Desktop (Current) | Enterprise (Future) |
|---|---|---|
| Persistence | `SQLiteOntologyRepository` | `PostgresOntologyRepository` |
| Sync | `S3SyncAdapter` | `KafkaEventSync` |
| Auth | None (local) | `OIDCAuthAdapter` |
| Embedding | `SentenceTransformerEmbedding` | `OpenAIEmbeddingAdapter` |
| Config | `JSONFileConfigStore` | `VaultConfigStore` |

Swapping implementations requires only writing a new adapter that satisfies the port interface and changing the wiring in `app.py`. Zero domain code changes.

---

## 11. Persistence & Schema Management

### Alembic for Migrations

Schema management was the primary pain point in the legacy server. 19 hand-written migration scripts accumulated, each requiring careful SQL for both forward and rollback paths, and schema changes regularly caused test failures and integration issues.

The new server uses **Alembic** with SQLAlchemy autogenerate:

1. Edit the ORM model in `adapters/persistence/sqlite/models.py`
2. Run `alembic revision --autogenerate -m "add xyz column"` — Alembic compares the model to the current schema and writes the migration
3. Run `alembic upgrade head` to apply
4. Run `alembic downgrade -1` to roll back

The SQLAlchemy ORM model is the **single source of truth** for the schema. There is no separate schema definition or manual DDL.

### Database Layout

| Database | Alembic env | Contents |
|---|---|---|
| `local.db` | `adapters/persistence/sqlite/` | Ontology entities, relationships, change events |
| `operations.db` | `adapters/persistence/sqlite/operations/` | Pipeline configs, execution logs, background tasks |
| `reference_api_cache.db` | (managed directly, no migrations) | Reference API response cache |
| `reference.db` | (managed directly, no migrations) | Imported reference data (ConceptNet, schema.org) |

`local.db` and `operations.db` are migration-managed. The cache and reference databases are simple key-value or read-only stores that can be dropped and rebuilt without consequence.

### No Backwards Compatibility

There is no migration path from the legacy database. The new server starts with a clean schema. Any user data from the legacy server would require a manual export/import if needed, which is out of scope for the initial build.

---

## 12. Design Decisions

### Why Protocols over ABCs?
Python `Protocol` (structural subtyping) is preferred because it doesn't require adapters to explicitly inherit from a base class. This reduces coupling and makes testing with simple fakes easier.

### Why dataclasses over Pydantic for domain entities?
Domain entities should be minimal and framework-free. Pydantic is excellent for API schemas (request/response validation) and lives in the adapter layer. Domain entities use `dataclass` to stay lightweight. If validation at the domain boundary is needed, it lives in domain service methods.

### Why bounded contexts, not just layers?
A pure layered architecture (API → Service → Repository) still allows lateral coupling between features. Bounded contexts enforce vertical slices that can evolve independently and eventually be extracted into separate deployable units if needed.

### Composition root in app.py
There is no `ServiceFactory`. The `app.py` lifespan function is the composition root — it creates all adapters and injects them into domain services directly. This keeps wiring explicit and testable.
