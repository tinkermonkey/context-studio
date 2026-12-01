/** Kinds of ontology entity that have their own page. */
export type EntityKind = "taxonomy" | "scheme" | "class" | "individual";

/** Kinds with a page of their own: the entities, and mappings between taxonomies. */
export type PageKind = EntityKind | "mapping";

const ENTITY_PAGE_PREFIX: Record<EntityKind, string> = {
  taxonomy: "/app/schema/taxonomies",
  scheme: "/app/schema/schemes",
  class: "/app/schema/classes",
  individual: "/app/data/individuals",
};

/** A mapping's page is MAPPING_PAGE_PREFIX/<id>; chat and MCP links don't reach mappings. */
const MAPPING_PAGE_PREFIX = "/app/schema/mappings";

/** The page path for one taxonomy, concept scheme, class, individual or mapping. */
export function entityPath(kind: PageKind, id: string): string {
  const prefix = kind === "mapping" ? MAPPING_PAGE_PREFIX : ENTITY_PAGE_PREFIX[kind];
  return `${prefix}/${encodeURIComponent(id)}`;
}

/** A change proposal's review page is PROPOSAL_PAGE_PREFIX/<id>. */
export const PROPOSAL_PAGE_PREFIX = "/app/proposals";

/** What chat answers can link to: an entity page or a proposal's review page. */
export type LinkKind = EntityKind | "proposal";

/** The page path for a chat link target. */
export function linkPath(kind: LinkKind, id: string): string {
  if (kind === "proposal") return `${PROPOSAL_PAGE_PREFIX}/${encodeURIComponent(id)}`;
  return entityPath(kind, id);
}
