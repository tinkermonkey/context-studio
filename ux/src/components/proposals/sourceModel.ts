/**
 * Extraction proposals read beside their sources, worked out in the browser:
 * an operation's source passages (evidence that locates a quote in a source),
 * a passage placed in its surrounding text, an individual create's near
 * matches, and which ends of a relationship create are new in the proposal.
 */
import type { ProposedOperation } from "@/api/services/proposals";

// ==================== Source passages ====================

/** Evidence that locates a quote in a source: character offsets into its text, end exclusive. */
export interface SourcePassage {
  sourceId: string;
  page: number | null;
  start: number;
  end: number;
  quote?: string;
}

/**
 * What is known about a passage's source beyond the evidence: its title, the
 * section the passage is in, and some of its text around the passage
 * (`start` is the offset of `text` in the source's text).
 */
export interface PassageSource {
  title?: string;
  /** The source's taxonomy, for a link to its Sources page. */
  taxonomyId?: string;
  section?: string;
  text?: { text: string; start: number };
  /** The source was removed; its passages stay as provenance. */
  removed?: boolean;
}

function isOffset(value: unknown): value is number {
  return typeof value === "number" && Number.isInteger(value) && value >= 0;
}

function asPassage(item: Record<string, unknown>): SourcePassage | undefined {
  const { source_id: sourceId, page, start, end, quote } = item;
  if (typeof sourceId !== "string" || !sourceId || !isOffset(start) || !isOffset(end)) {
    return undefined;
  }
  return {
    sourceId,
    page: isOffset(page) ? page : null,
    start,
    end,
    quote: typeof quote === "string" && quote ? quote : undefined,
  };
}

/** An operation's evidence items that locate a passage in a source, in their order. */
export function sourcePassagesOf(operation: ProposedOperation): SourcePassage[] {
  return (operation.evidence ?? []).flatMap((item) => asPassage(item) ?? []);
}

/** An operation's other evidence: quotes, links and claims that name no source passage. */
export function plainEvidenceOf(operation: ProposedOperation): Record<string, unknown>[] {
  // Litmus advice (#1997) is shown in its own block
  return (operation.evidence ?? []).filter((item) => !asPassage(item) && !("litmus" in item));
}

/** "p. 5", or undefined when the source has no pages. Pages are stored from 1. */
export function pageLabel(page: number | null): string | undefined {
  return page === null ? undefined : `p. ${page}`;
}

/** "chars 8,412–8,447" */
export function charsLabel(passage: { start: number; end: number }): string {
  return `chars ${passage.start.toLocaleString("en-US")}–${passage.end.toLocaleString("en-US")}`;
}

/** "Also on pp. 1, 54" for further passages in the shown passage's own source. */
function sameSourceLabel(first: SourcePassage, rest: SourcePassage[]): string | undefined {
  if (rest.length === 0) return undefined;
  const more = `${rest.length} more passage${rest.length === 1 ? "" : "s"}`;
  if (rest.some((p) => p.page === null)) return `Also ${more}`;
  const pages = [...new Set(rest.map((p) => p.page as number))]
    .filter((page) => page !== first.page)
    .sort((a, b) => a - b);
  if (pages.length === 0) return `Also ${more} on this page`;
  return `Also on ${pages.length === 1 ? "p." : "pp."} ${pages.join(", ")}`;
}

/**
 * Where further passages are, beside the first (the one shown): the pages of
 * those in its source ("Also on p. 55", "Also on pp. 1, 54", or "Also 2 more
 * passages" when some have no page), then "Also in 2 other sources" for the
 * rest; undefined when there are none. The first passage's page is left out.
 */
export function alsoOnLabel(passages: SourcePassage[]): string | undefined {
  const [first, ...rest] = passages;
  if (!first) return undefined;
  const same = sameSourceLabel(
    first,
    rest.filter((p) => p.sourceId === first.sourceId),
  );
  const others = new Set(rest.filter((p) => p.sourceId !== first.sourceId).map((p) => p.sourceId))
    .size;
  const elsewhere =
    others > 0
      ? `${same ? "also" : "Also"} in ${others} other source${others === 1 ? "" : "s"}`
      : "";
  if (!same && !elsewhere) return undefined;
  return [same, elsewhere].filter(Boolean).join("; ");
}

/** The page (from 1) holding `offset`, given each page's start offset; null without pages. */
export function pageAt(offset: number, pageStarts: number[]): number | null {
  if (pageStarts.length === 0) return null;
  let page = 1;
  pageStarts.forEach((start, index) => {
    if (start <= offset) page = index + 1;
  });
  return page;
}

/** The title of the last heading at or before `offset`, if any. */
export function sectionAt(
  offset: number,
  headings: { start: number; title: string }[],
): string | undefined {
  let section: string | undefined;
  for (const heading of headings) if (heading.start <= offset) section = heading.title;
  return section;
}

/** How much text either side of a placed quote shows. */
const CONTEXT_CHARS = 240;

/** A passage as shown: the quote, and the text around it when it could be placed there. */
export interface PlacedPassage {
  before: string;
  quote: string;
  after: string;
  /** The quote was found at its offsets in the surrounding text: it is highlighted. */
  placed: boolean;
}

/** Cut `text` to its last `max` characters, starting at a word. */
function tail(text: string, max: number): string {
  if (text.length <= max) return text;
  const cut = text.slice(-max);
  const space = cut.indexOf(" ");
  return `…${space >= 0 ? cut.slice(space + 1) : cut}`;
}

/** Cut `text` to its first `max` characters, ending at a word. */
function head(text: string, max: number): string {
  if (text.length <= max) return text;
  const cut = text.slice(0, max);
  const space = cut.lastIndexOf(" ");
  return `${space >= 0 ? cut.slice(0, space) : cut}…`;
}

/**
 * A passage in its surrounding text: the quote highlighted between the text
 * before and after it, when the source's text around it is known and the
 * text at its offsets is the quote. Otherwise the quote alone, unhighlighted.
 */
export function placePassage(passage: SourcePassage, source?: PassageSource): PlacedPassage {
  const quote = passage.quote ?? "";
  const around = source?.text;
  if (around) {
    const from = passage.start - around.start;
    const to = passage.end - around.start;
    const inside = from >= 0 && to <= around.text.length && to > from;
    const found = inside ? around.text.slice(from, to) : undefined;
    if (found !== undefined && (!quote || found === quote)) {
      return {
        before: tail(around.text.slice(0, from), CONTEXT_CHARS),
        quote: found,
        after: head(around.text.slice(to), CONTEXT_CHARS),
        placed: true,
      };
    }
  }
  return { before: "", quote, after: "", placed: false };
}

// ==================== Near matches ====================

export type Alternative = NonNullable<ProposedOperation["alternatives"]>[number];

/** An individual in the dataset an awaiting create may duplicate, as the server finds it now. */
export type PossibleDuplicate = NonNullable<ProposedOperation["possible_duplicates"]>[number];

/**
 * A near match: an individual already in the dataset the create may be. `found`
 * says how the duplicate finder matched it and where it came from, when it
 * flagged it (always, for one that landed since the create was proposed).
 */
export type NearMatch = Alternative & { found?: PossibleDuplicate };

/**
 * An individual create's near matches (#2135, one workflow): the ones
 * extraction offered, most alike first, then the ones found since it was
 * proposed (its possible_duplicates not already offered: individuals that
 * landed since, often earlier in the same review, or the one a failed create
 * clashed with on its title).
 */
export function nearMatchesOf(operation: ProposedOperation): NearMatch[] {
  if (operation.op !== "create" || operation.kind !== "individual") return [];
  const flags = operation.possible_duplicates ?? [];
  const foundOf = new Map(flags.map((flag) => [flag.individual_id, flag]));
  const offered: NearMatch[] = (operation.alternatives ?? [])
    .filter((a) => a.kind === "existing")
    .sort((a, b) => (b.similarity ?? 0) - (a.similarity ?? 0))
    .map((a) => (foundOf.has(a.entity_id) ? { ...a, found: foundOf.get(a.entity_id) } : a));
  const ids = new Set(offered.map((a) => a.entity_id));
  const late: NearMatch[] = flags
    .filter((flag) => !ids.has(flag.individual_id))
    .map((flag) => ({
      kind: "existing",
      entity_id: flag.individual_id,
      title: flag.title,
      similarity: flag.similarity ?? null,
      found: flag,
    }));
  return [...offered, ...late];
}

/** How the duplicate finder matched an individual, in a reviewer's words. */
export function matchText(flag: PossibleDuplicate): string {
  const classes = flag.class_titles.join(", ");
  if (flag.matched_by === "title") {
    return flag.same_class
      ? `same title, in ${classes}`
      : `same title, but in ${classes}: another class`;
  }
  if (flag.matched_by === "key")
    return `same name once case, plurals and suffixes are ignored, in ${classes}`;
  return `similar title (similarity ${(flag.similarity ?? 0).toFixed(2)}), in ${classes}`;
}

/** A failed create's clash: the individual with its exact title in one of its classes. */
export function titleClashOf(operation: ProposedOperation): NearMatch | undefined {
  if (operation.status !== "failed") return undefined;
  return nearMatchesOf(operation).find(
    (match) => match.found?.matched_by === "title" && match.found.same_class,
  );
}

/** An individual create that may be an individual already in the dataset. */
export function isNearMatch(operation: ProposedOperation): boolean {
  return nearMatchesOf(operation).length > 0;
}

/** "similarity 0.93", or undefined when none was recorded. */
export function similarityLabel(alternative: Alternative): string | undefined {
  return typeof alternative.similarity === "number"
    ? `similarity ${alternative.similarity.toFixed(2)}`
    : undefined;
}

/**
 * Operations a bulk accept leaves for the reviewer: awaiting near matches
 * (accepting one unchosen would create a new individual) and the operations
 * that name one by "$ref", which can't apply until it is decided.
 */
export function nearMatchHeldIds(operations: ProposedOperation[]): Set<string> {
  return heldWithNamers(operations, isNearMatch);
}

/**
 * The fields the backend resolves "$ref" in: every id field (ID_FIELDS in
 * local-server/domain/versioning/proposal_service.py). Elsewhere, e.g. in a
 * title, "$x" is just text.
 */
const ID_FIELDS = [
  "taxonomy_id",
  "concept_scheme_id",
  "parent_class_id",
  "class_id",
  "class_ids",
  "domain_class_id",
  "range_class_id",
  "property_definition_id",
  "source_id",
  "target_id",
];

/** The "$ref"s an operation names: in its id fields (a value or a list) and its replacement. */
function refsNamed(operation: ProposedOperation): string[] {
  const distinguishFrom = operation.fields?.distinguish_from;
  const values: unknown[] = [
    ...ID_FIELDS.map((name) => operation.fields?.[name]),
    operation.proposed_replacement_id,
    // A class update may target a class the proposal creates (#1983)
    operation.target_id,
    ...(Array.isArray(distinguishFrom)
      ? distinguishFrom.map((entry: unknown) =>
          entry && typeof entry === "object"
            ? (entry as { class_id?: unknown }).class_id
            : undefined,
        )
      : []),
  ].flat();
  return values.filter((v): v is string => typeof v === "string" && v.startsWith("$"));
}

/**
 * The awaiting operations `holds` picks, and the operations that name a held
 * one by "$ref" (and what names those, in turn), which can't apply until it
 * is decided.
 */
function heldWithNamers(
  operations: ProposedOperation[],
  holds: (operation: ProposedOperation) => boolean,
): Set<string> {
  const open = operations.filter(
    (o) => (o.status === "pending" || o.status === "failed") && holds(o),
  );
  const held = new Set(open.map((o) => o.id));
  const refs = new Set(open.flatMap((o) => (o.ref ? [`$${o.ref}`] : [])));
  let grew = true;
  while (grew) {
    grew = false;
    for (const o of operations) {
      if (held.has(o.id) || !refsNamed(o).some((r) => refs.has(r))) continue;
      held.add(o.id);
      if (o.ref) refs.add(`$${o.ref}`);
      grew = true;
    }
  }
  return held;
}

/**
 * What a bulk accept left for the reviewer among `held` (see nearMatchHeldIds):
 * "2 near matches are left for you to decide, with 1 operation that names one."
 */
export function nearMatchHeldNote(held: ProposedOperation[]): string | undefined {
  if (held.length === 0) return undefined;
  const near = held.filter(isNearMatch).length;
  const waiting = held.length - near;
  const nearText =
    near > 0
      ? `${near} near match${near === 1 ? " is" : "es are"} left for you to decide`
      : "Operations that name a near match are left until you decide it";
  const waitingText =
    near > 0 && waiting > 0
      ? `, with ${waiting} operation${waiting === 1 ? "" : "s"} that name${waiting === 1 ? "s" : ""} one`
      : "";
  return `${nearText}${waitingText}.`;
}

// ==================== Operations without a passage ====================

/**
 * An extraction's operation that cites no passage in its source: the
 * extraction couldn't place its quote in the text (the server flags it).
 */
export function lacksPassage(operation: ProposedOperation): boolean {
  return operation.no_passage === true;
}

/**
 * Operations a bulk accept holds back because nothing shows where they came
 * from: awaiting operations without a passage, and the operations that name
 * one by "$ref". Each can still be accepted on its own.
 */
export function noPassageHeldIds(operations: ProposedOperation[]): Set<string> {
  return heldWithNamers(operations, lacksPassage);
}

/**
 * What a bulk accept held back among `held` (see noPassageHeldIds): "Held back
 * 3 operations without a passage, with 1 that names one: accept each on its own."
 */
export function noPassageHeldNote(held: ProposedOperation[]): string | undefined {
  if (held.length === 0) return undefined;
  const bare = held.filter(lacksPassage).length;
  const naming = held.length - bare;
  const operations = (n: number) => `${n} operation${n === 1 ? "" : "s"}`;
  const name = (n: number) => (n === 1 ? "names" : "name");
  if (bare === 0) {
    return `Held back ${operations(naming)} that ${name(naming)} an operation without a passage.`;
  }
  const namingText = naming > 0 ? `, with ${naming} that ${name(naming)} one` : "";
  const each = held.length === 1 ? "it" : "each";
  return `Held back ${operations(bare)} without a passage${namingText}: accept ${each} on its own.`;
}

/** The existing individual a matched create applied as, by its alternative. */
export function matchedAlternative(operation: ProposedOperation): Alternative | undefined {
  if (!operation.matched) return undefined;
  return nearMatchesOf(operation).find((a) => a.entity_id === operation.result_entity_id);
}

/** What the reviewer chose for a near match: an existing individual's id, or "new". */
export type NearMatchChoice = string;
export const CREATE_NEW: NearMatchChoice = "new";

/**
 * The choice a near match opens on: for a create that failed on a title clash,
 * the individual it clashed with; else the most alike individual that still
 * exists, among extraction's near matches and the ones found since in one of
 * the create's classes. A match found since only in another class is offered
 * but not chosen for the reviewer: it opens on Create new.
 */
export function defaultNearMatchChoice(operation: ProposedOperation): NearMatchChoice {
  const choosable = (match: NearMatch) =>
    !match.found || match.found.offered || match.found.same_class;
  return (
    titleClashOf(operation)?.entity_id ??
    nearMatchesOf(operation).find((a) => a.title && choosable(a))?.entity_id ??
    CREATE_NEW
  );
}

/** The `chosen_alternatives` entry a choice sends; none for creating a new individual. */
export function chosenAlternative(
  choice: NearMatchChoice,
): { kind: "existing"; entity_id: string } | undefined {
  return choice === CREATE_NEW ? undefined : { kind: "existing", entity_id: choice };
}

// ==================== Relationship ends ====================

export interface RelationshipEnd {
  role: "source" | "target";
  /** existing: already in the dataset; new: a create in this proposal; near: a create with near matches. */
  kind: "existing" | "new" | "near";
  /** For a "$ref" end: its create's seq and status. */
  seq?: number;
  status?: ProposedOperation["status"];
  /** For a create that applied as an existing individual: that individual's title. */
  matchedTitle?: string;
}

/** The ends of a relationship create, and whether each is new in its proposal. */
export function relationshipEnds(
  operation: ProposedOperation,
  operations: ProposedOperation[],
): RelationshipEnd[] {
  if (operation.kind !== "relationship" || operation.op !== "create") return [];
  const roles = [
    ["source", operation.fields?.source_id],
    ["target", operation.fields?.target_id],
  ] as const;
  return roles.map(([role, value]) => {
    const ref = typeof value === "string" && value.startsWith("$") ? value.slice(1) : undefined;
    const create = ref ? operations.find((o) => o.op === "create" && o.ref === ref) : undefined;
    if (!create) return { role, kind: "existing" as const };
    return {
      role,
      kind: isNearMatch(create) ? ("near" as const) : ("new" as const),
      seq: create.seq,
      status: create.status,
      matchedTitle: matchedAlternative(create)?.title ?? undefined,
    };
  });
}

function endText(end: RelationshipEnd): string {
  if (end.kind === "existing") return `${end.role} is already in the dataset`;
  const create = `#${end.seq}`;
  if (end.matchedTitle)
    return `${end.role} is ${create}, which used the existing ${end.matchedTitle}`;
  if (end.status === "rejected") return `${end.role} is ${create}, which was rejected`;
  if (end.status === "applied") return `${end.role} is ${create}, created by this proposal`;
  if (end.kind === "near") {
    return `${end.role} is ${create}, a near match: it follows the choice made there`;
  }
  return `${end.role} is new in this proposal (${create})`;
}

/**
 * Which ends of a relationship create are new in its proposal and which
 * follow a near-match choice, e.g. "Source is new in this proposal (#3);
 * target is #1, a near match: it follows the choice made there. Rejecting #3
 * or #1 leaves this relationship unable to apply."
 */
export function relationshipEndsNote(ends: RelationshipEnd[]): string | undefined {
  if (ends.length === 0) return undefined;
  const text = ends.map(endText).join("; ");
  const open = ends.filter((e) => e.status === "pending" || e.status === "failed");
  const rejected = ends.some((e) => e.status === "rejected");
  const after = rejected
    ? " This relationship can't apply."
    : open.length > 0
      ? ` Rejecting ${open.map((e) => `#${e.seq}`).join(" or ")} leaves this relationship unable to apply.`
      : "";
  return `${text.charAt(0).toUpperCase()}${text.slice(1)}.${after}`;
}
