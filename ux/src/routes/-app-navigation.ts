/**
 * Navigation wiring for the /app shell: breadcrumb labels, sidebar ids and
 * command-palette navigation actions. Kept out of app.tsx so the route file
 * only exports its Route (the "-" prefix excludes it from route generation).
 */

export const ROUTE_LABELS: Record<string, string[]> = {
  "/app": ["Dashboard"],
  "/app/proposals": ["Proposals"],
  "/app/claims": ["Claims"],
  "/app/advocates": ["Advocates"],
  "/app/schema/taxonomies": ["Schema", "Taxonomies"],
  "/app/schema/schemes": ["Schema", "Concept Schemes"],
  "/app/schema/classes": ["Schema", "Classes"],
  "/app/schema/properties": ["Schema", "Properties"],
  "/app/schema/relationships": ["Schema", "Relationships"],
  "/app/data/individuals": ["Data", "Individuals"],
  "/app/data/datasets": ["Data", "Datasets"],
  "/app/data/sources": ["Data", "Sources"],
  "/app/graph": ["Graph", "Data graph"],
  "/app/graph/schema": ["Graph", "Schema graph"],
  "/app/reference/sources": ["External Reference", "Sources"],
  "/app/reference/workflows": ["External Reference", "Grounding Workflows"],
  "/app/pipelines": ["Pipelines", "Pipeline Types"],
  "/app/pipelines/runs": ["Pipelines", "Runs"],
  "/app/pipelines/gold": ["Pipelines", "Benchmark gold"],
  "/app/pipelines/review-value": ["Pipelines", "Review value"],
  "/app/versioning": ["Versioning"],
  "/app/settings": ["Settings"],
  "/app/contact-sheet": ["Developer", "Contact Sheet"],
};

export const ROUTE_TO_SIDEBAR_ID: Array<{ prefix: string; id: string }> = [
  { prefix: "/app/proposals", id: "proposals" },
  { prefix: "/app/claims", id: "claims" },
  { prefix: "/app/advocates", id: "advocates" },
  { prefix: "/app/schema/taxonomies", id: "schema-taxonomies" },
  { prefix: "/app/schema/schemes", id: "schema-schemes" },
  { prefix: "/app/schema/classes", id: "schema-classes" },
  { prefix: "/app/schema/properties", id: "schema-properties" },
  { prefix: "/app/schema/relationships", id: "schema-relationships" },
  { prefix: "/app/schema", id: "schema" },
  { prefix: "/app/data/individuals", id: "data-individuals" },
  { prefix: "/app/data/datasets", id: "data-datasets" },
  { prefix: "/app/data/sources", id: "data-sources" },
  { prefix: "/app/data", id: "data" },
  { prefix: "/app/reference", id: "external-reference" },
  { prefix: "/app/pipelines/runs", id: "pipelines-runs" },
  { prefix: "/app/pipelines/batches", id: "pipelines-runs" },
  { prefix: "/app/pipelines/gold", id: "pipelines-gold" },
  { prefix: "/app/pipelines/review-value", id: "pipelines-review-value" },
  { prefix: "/app/pipelines", id: "pipelines-types" },
  { prefix: "/app/graph/schema", id: "graph-schema" },
  { prefix: "/app/graph", id: "graph-data" },
  { prefix: "/app/settings", id: "settings" },
  { prefix: "/app", id: "dashboard" },
];

export const NAV_ACTIONS = [
  { id: "nav-dashboard", label: "Dashboard", description: "Go to dashboard", to: "/app" },
  {
    id: "nav-proposals",
    label: "Proposals",
    description: "Review proposed changes",
    to: "/app/proposals",
  },
  {
    id: "nav-claims",
    label: "Claims",
    description: "Triage notes' claims and record verdicts",
    to: "/app/claims",
  },
  {
    id: "nav-advocates",
    label: "Advocates",
    description: "Define advocates and the panels that review proposals",
    to: "/app/advocates",
  },
  {
    id: "nav-taxonomies",
    label: "Taxonomies",
    description: "Schema → Taxonomies",
    to: "/app/schema/taxonomies",
  },
  {
    id: "nav-schemes",
    label: "Concept Schemes",
    description: "Schema → Concept Schemes",
    to: "/app/schema/schemes",
  },
  {
    id: "nav-classes",
    label: "Classes",
    description: "Schema → Classes",
    to: "/app/schema/classes",
  },
  {
    id: "nav-properties",
    label: "Properties",
    description: "Schema → Properties",
    to: "/app/schema/properties",
  },
  {
    id: "nav-relationships",
    label: "Relationships",
    description: "Schema → Relationships",
    to: "/app/schema/relationships",
  },
  {
    id: "nav-individuals",
    label: "Individuals",
    description: "Data → Individuals",
    to: "/app/data/individuals",
  },
  {
    id: "nav-datasets",
    label: "Datasets",
    description: "Data → Datasets",
    to: "/app/data/datasets",
  },
  {
    id: "nav-sources",
    label: "Sources",
    description: "Data → Sources: files, web pages and text to extract from",
    to: "/app/data/sources",
  },
  {
    id: "nav-reference-sources",
    label: "Reference Sources",
    description: "External Reference → Sources",
    to: "/app/reference/sources",
  },
  {
    id: "nav-pipelines",
    label: "Pipeline Types",
    description: "Pipelines → Pipeline Types",
    to: "/app/pipelines",
  },
  {
    id: "nav-pipeline-runs",
    label: "Pipeline Runs",
    description: "Pipelines → Runs",
    to: "/app/pipelines/runs",
  },
  {
    id: "nav-benchmark-gold",
    label: "Benchmark gold",
    description:
      "Pipelines → Benchmark gold: check the gold files every pipeline is scored against",
    to: "/app/pipelines/gold",
  },
  {
    id: "nav-review-value",
    label: "Review value",
    description:
      "Pipelines → Review value: what each extraction pipeline saves the person reviewing it",
    to: "/app/pipelines/review-value",
  },
  {
    id: "nav-data-graph",
    label: "Data graph",
    description: "Individuals and their relationships as a graph",
    to: "/app/graph",
  },
  {
    id: "nav-schema-graph",
    label: "Schema graph",
    description: "The ontology's classes and property definitions as a graph",
    to: "/app/graph/schema",
  },
  {
    id: "nav-settings",
    label: "Configuration",
    description: "Go to settings",
    to: "/app/settings",
  },
] as const;

export const SIDEBAR_PATH_MAP: Record<string, string> = {
  dashboard: "/app",
  proposals: "/app/proposals",
  claims: "/app/claims",
  advocates: "/app/advocates",
  schema: "/app/schema/taxonomies",
  "schema-taxonomies": "/app/schema/taxonomies",
  "schema-schemes": "/app/schema/schemes",
  "schema-classes": "/app/schema/classes",
  "schema-properties": "/app/schema/properties",
  "schema-relationships": "/app/schema/relationships",
  data: "/app/data/individuals",
  "data-individuals": "/app/data/individuals",
  "data-datasets": "/app/data/datasets",
  "data-sources": "/app/data/sources",
  "external-reference": "/app/reference/sources",
  pipelines: "/app/pipelines",
  "pipelines-types": "/app/pipelines",
  "pipelines-runs": "/app/pipelines/runs",
  "pipelines-gold": "/app/pipelines/gold",
  "pipelines-review-value": "/app/pipelines/review-value",
  graph: "/app/graph",
  "graph-data": "/app/graph",
  "graph-schema": "/app/graph/schema",
  settings: "/app/settings",
};

/** Breadcrumb root for pages browsed in the Navigator's Data mode. */
export const DATA_AREA_CRUMB = { label: "Data", to: "/app/data/individuals" };

/** Taxonomy, concept scheme and class pages: shown in both Navigator modes. */
const SHARED_ENTITY_PAGE = /^\/app\/schema\/(taxonomies|schemes|classes)\/[^/]+$/;

/** True on a page that belongs to whichever area (Schema or Data) the Navigator is in. */
export function isSharedEntityPage(pathname: string): boolean {
  return SHARED_ENTITY_PAGE.test(pathname);
}

/** Pages that fill the window and scroll their own regions (the graph pages). */
const FILL_PAGE = /^\/app\/graph(\/|$)/;
export function isFillPage(pathname: string): boolean {
  return FILL_PAGE.test(pathname);
}

/**
 * The sidebar item to highlight. Taxonomy, scheme and class pages follow the
 * Navigator's mode, so browsing them in Data mode keeps Data selected.
 */
export function getActiveItemId(pathname: string, navigatorMode?: "schema" | "data"): string {
  if (navigatorMode === "data" && isSharedEntityPage(pathname)) return "data";
  for (const { prefix, id } of ROUTE_TO_SIDEBAR_ID) {
    if (pathname === prefix || pathname.startsWith(prefix + "/")) {
      return id;
    }
  }
  return "dashboard";
}

function decodeSegment(segment: string): string {
  try {
    return decodeURIComponent(segment);
  } catch {
    return segment;
  }
}

/** Breadcrumb labels for routes with dynamic segments, checked in order. */
const DYNAMIC_ROUTE_LABELS: Array<{
  pattern: RegExp;
  labels: (match: RegExpMatchArray) => string[];
}> = [
  {
    pattern: /^\/app\/pipelines\/types\/([^/]+)\/run$/,
    labels: (m) => ["Pipelines", "Pipeline Types", decodeSegment(m[1]), "Run"],
  },
  {
    pattern: /^\/app\/pipelines\/batches\/([^/]+)$/,
    labels: (m) => ["Pipelines", "Runs", `Batch ${decodeSegment(m[1])}`],
  },
  { pattern: /^\/app\/proposals\/[^/]+$/, labels: () => ["Proposals", "Proposal"] },
  // Entity pages replace these with their place in the hierarchy once loaded.
  { pattern: /^\/app\/schema\/taxonomies\/[^/]+$/, labels: () => ["Schema", "Taxonomy"] },
  { pattern: /^\/app\/schema\/schemes\/[^/]+$/, labels: () => ["Schema", "Concept scheme"] },
  { pattern: /^\/app\/schema\/classes\/[^/]+$/, labels: () => ["Schema", "Class"] },
  { pattern: /^\/app\/data\/individuals\/[^/]+$/, labels: () => ["Data", "Individual"] },
  {
    pattern: /^\/app\/data\/sources\/[^/]+\/extract$/,
    labels: () => ["Data", "Sources", "Extract"],
  },
];

export function getBreadcrumbLabels(pathname: string): string[] {
  const staticLabels = ROUTE_LABELS[pathname];
  if (staticLabels) return staticLabels;
  for (const { pattern, labels } of DYNAMIC_ROUTE_LABELS) {
    const match = pathname.match(pattern);
    if (match) return labels(match);
  }
  return [pathname];
}
