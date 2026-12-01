/** Kinds of ontology entity that have their own page. */
export type EntityKind = "taxonomy" | "scheme" | "class" | "individual";

/** Kinds with a page of their own: the entities, and mappings between taxonomies. */
export type PageKind = EntityKind | "mapping";

const ENTITY_PAGE_PREFIX: Record<PageKind, string> = {
  taxonomy: "/app/schema/taxonomies",
  scheme: "/app/schema/schemes",
  class: "/app/schema/classes",
  individual: "/app/data/individuals",
  mapping: "/app/schema/mappings",
};

/** The page path for one taxonomy, concept scheme, class, individual or mapping. */
export function entityPath(kind: PageKind, id: string): string {
  return `${ENTITY_PAGE_PREFIX[kind]}/${encodeURIComponent(id)}`;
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
