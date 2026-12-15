/** Page sizes offered by the server-paginated list pages; the first is the default. */
export const LIST_PAGE_SIZES = [50, 100, 250] as const;

/**
 * Bounded fetch for the small, curated sets a view needs in full: taxonomies
 * and concept schemes (title maps, scheme filters, move targets) and the
 * classes of one scheme. Unbounded collections (all classes, individuals,
 * properties, relationships) are paged or searched server-side instead.
 */
export const SMALL_SET_LIMIT = 500;

/** Result count for a server-side "find any entity" picker search. */
export const ENTITY_SEARCH_LIMIT = 20;

/**
 * Heimdall RelationshipBuilder offers predicates as a fixed list with no
 * search, so relationship forms load a bounded, title-sorted set of them.
 */
export const PREDICATE_CHOICES_LIMIT = 500;

/**
 * The relationship types a page reads as the whole schema (the review page's
 * class overlays and predicate choices): the server's largest page.
 */
export const SCHEMA_PROPERTIES_LIMIT = 5000;

export const QUERY_KEYS = {
  // Admin
  health: ["health"] as const,
  metrics: ["metrics"] as const,
  config: ["config"] as const,
  mcpConnection: ["mcp-connection"] as const,
  backgroundTasks: ["background-tasks"] as const,
  statsTrends: (days?: number) => ["stats-trends", days] as const,
  demoDatasets: ["demo-datasets"] as const,
  // Ontology
  // Root prefixes for invalidation — a 1-element key partial-matches every
  // parameterized sub-key (e.g. ["schemes"] matches ["schemes", taxId] and ["schemes", id]).
  taxonomies: ["taxonomies"] as const,
  taxonomy: (id: string) => ["taxonomies", id] as const,
  schemesRoot: ["schemes"] as const,
  schemes: (taxonomyId?: string) => ["schemes", taxonomyId] as const,
  scheme: (id: string) => ["schemes", id] as const,
  classesRoot: ["classes"] as const,
  classes: (params?: object) => ["classes", params] as const,
  class: (id: string) => ["classes", id] as const,
  // Under the class key, so class mutations refresh it.
  classAttributeDefinitions: (id: string) => ["classes", id, "attribute-definitions"] as const,
  // Every class of one taxonomy, under the classes root so class mutations refresh it.
  taxonomyClasses: (taxonomyId: string) => ["classes", "by-taxonomy", taxonomyId] as const,
  // Under the classes root, so class and proposal mutations refresh it.
  attributeDefinition: (id: string) => ["classes", "attribute-definitions", id] as const,
  // Content counts live under the classes root: class, individual and
  // relationship mutations already invalidate it.
  contentCountsRoot: ["classes", "counts"] as const,
  schemeCounts: (taxonomyId: string, datasetId?: string) =>
    ["classes", "counts", "by-scheme", taxonomyId, datasetId ?? null] as const,
  classCounts: (schemeId: string, datasetId?: string) =>
    ["classes", "counts", "by-class", schemeId, datasetId ?? null] as const,
  individualsRoot: ["individuals"] as const,
  individuals: (params?: object) => ["individuals", params] as const,
  individual: (id: string, resource?: string) =>
    resource ? (["individuals", id, resource] as const) : (["individuals", id] as const),
  properties: ["properties"] as const,
  // Mappings between taxonomies: read-only here, changed by proposals (refreshed with them).
  mappingsRoot: ["mappings"] as const,
  mappings: (taxonomyId?: string) => ["mappings", "list", taxonomyId ?? null] as const,
  mapping: (id: string) => ["mappings", id] as const,
  mappingCheck: (id: string) => ["mappings", id, "check"] as const,
  mappingChoices: (id: string) => ["mappings", id, "choices"] as const,
  mappingRulesAtRisk: (id: string) => ["mappings", id, "at-risk"] as const,
  mappingUses: (entityIds: string[]) => ["mappings", "uses", entityIds] as const,
  // Litmus tests: changed by proposals (refreshed with them) and by measuring.
  litmusRoot: ["litmus-tests"] as const,
  litmusTestsOn: (entityId: string) => ["litmus-tests", "on", entityId] as const,
  litmusTest: (id: string) => ["litmus-tests", "by-id", id] as const,
  predicates: ["predicates"] as const,
  property: (id: string) => ["properties", id] as const,
  relationshipsRoot: ["relationships"] as const,
  relationships: (params?: object) => ["relationships", params] as const,
  // Under the relationships root, so relationship and proposal mutations refresh it.
  relationship: (id: string) => ["relationships", "by-id", id] as const,
  // Provenance: under each entity's root, so proposal applies and reverts refresh it.
  individualSources: (id: string) => ["individuals", id, "sources"] as const,
  relationshipSources: (id: string) => ["relationships", "by-id", id, "sources"] as const,
  classSources: (id: string) => ["classes", id, "sources"] as const,
  // Sources (/api/sources): files, web pages and text extracted from.
  sourcesRoot: ["sources"] as const,
  // A taxonomy's list (Data › Sources); "list" keeps it apart from a source's id.
  sources: (params?: object) => ["sources", "list", params] as const,
  source: (id: string) => ["sources", id] as const,
  sourceText: (id: string, page?: number | null) => ["sources", id, "text", page ?? null] as const,
  // Datasets: named bodies of data over one taxonomy's schema.
  datasetsRoot: ["datasets"] as const,
  datasets: (taxonomyId?: string) => ["datasets", taxonomyId ?? null] as const,
  // Graph
  graph: ["graph"] as const,
  graphMetrics: (datasetId?: string) => ["graph", "metrics", datasetId ?? null] as const,
  graphView: (datasetId?: string) => ["graph", "view", datasetId ?? null] as const,
  graphSchemaView: ["graph", "schema-view"] as const,
  graphPath: (sourceId: string, targetId: string, datasetId?: string) =>
    ["graph", "path", sourceId, targetId, datasetId ?? null] as const,
  // Extraction
  extraction: ["extraction"] as const,
  // Versioning
  changes: (params?: object) => ["changes", params] as const,
  /** One entity's recorded changes; under changesRoot, so any change to it refreshes the history. */
  entityChanges: (entityId: string) => ["changes", "entity", entityId] as const,
  syncStatus: ["sync-status"] as const,
  // Change proposals (/api/proposals)
  changesRoot: ["changes"] as const,
  changeProposalsRoot: ["change-proposals"] as const,
  changeProposals: (params?: object) => ["change-proposals", "list", params] as const,
  /** A proposal's advocate opinions; under changeProposalsRoot, so a proposal's changes refresh the stale marks. */
  proposalOpinions: (proposalId: string) => ["change-proposals", "opinions", proposalId] as const,
  /** Two proposals compared (/api/proposals/{a}/compare/{b}); under changeProposalsRoot. */
  proposalComparison: (a: string, b: string, sampleSize: number) =>
    ["change-proposals", "compare", a, b, sampleSize] as const,
  /** The review value per pipeline (/api/review-value); under changeProposalsRoot, so decisions refresh it. */
  reviewValue: (days: number | null) => ["change-proposals", "review-value", days] as const,
  changeProposal: (id: string) => ["change-proposals", id] as const,
  /** A proposal as it would be stored (POST /api/proposals?dry_run=true); under changeProposalsRoot. */
  changeProposalPreview: (request: object) => ["change-proposals", "preview", request] as const,
  // Under the proposal's key, so invalidating the proposals refreshes who decided what.
  changeProposalDecisions: (id: string) => ["change-proposals", id, "decisions"] as const,
  approvalPolicy: (taxonomyId: string) => ["approval-policy", taxonomyId] as const,
  // Claims (/api/taxonomies/{id}/claims, /api/claims/{id}): the root refreshes lists and claims.
  claimsRoot: ["claims"] as const,
  claims: (taxonomyId: string, params?: object) => ["claims", "list", taxonomyId, params] as const,
  claim: (id: string) => ["claims", "by-id", id] as const,
  claimCategories: (id: string) => ["claims", "categories", id] as const,
  // Reference
  referenceSearch: (q?: string) => ["reference-search", q] as const,
  referenceStatus: ["reference-status"] as const,
  groundingWorkflows: ["grounding-workflows"] as const,
  groundingWorkflow: (id: string) => ["grounding-workflows", id] as const,
  groundingWorkflowRuns: (id: string) => ["grounding-workflows", id, "runs"] as const,
  // Pipeline
  pipelineTypes: ["pipeline-types"] as const,
  pipelineImplementations: (type: string) => ["pipeline-types", type, "implementations"] as const,
  pipelineConfigurations: (type: string, implId: string) =>
    ["pipeline-types", type, "implementations", implId, "configurations"] as const,
  pipelineConfiguration: (configId: string) => ["pipeline-configurations", configId] as const,
  pipelineParameterBounds: ["pipeline-parameter-bounds"] as const,
  pipelineRuns: (params?: object) => ["pipeline-runs", params] as const,
  pipelineRun: (runId: string) => ["pipeline-runs", runId] as const,
  pipelineCandidates: (runId: string) => ["pipeline-runs", runId, "candidates"] as const,
  pipelineRunChangeEvents: (runId: string, options?: object) =>
    ["pipeline-runs", runId, "change-events", options] as const,
  pipelineBatches: ["pipeline-batches"] as const,
  pipelineBatch: (batchId: string) => ["pipeline-batches", batchId] as const,
  // Chat
  chatStatus: ["chat-status"] as const,
  // Advocates
  advocatesRoot: ["advocates"] as const,
  advocates: (includeRetired: boolean) => ["advocates", "list", includeRetired] as const,
  advocate: (id: string) => ["advocates", id] as const,
  panel: (taxonomyId: string) => ["advocates", "panel", taxonomyId] as const,
} as const;
