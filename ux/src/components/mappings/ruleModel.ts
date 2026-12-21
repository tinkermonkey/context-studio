/**
 * A mapping rule's params, read as source-to-target chips.
 *
 * The params' shapes are the server's (local-server/domain/mapping/rules.py):
 * every id names an entity of the mapping's source or target taxonomy. A rule
 * reads as a line: what it matches (source), what it becomes (target) and notes
 * (a guard, setters, a direction), each a run of segments: an entity, to show as
 * a chip, or plain text.
 */

export const RULE_KINDS = [
  "element",
  "identity",
  "containment",
  "placement",
  "fold",
  "relationship",
  "derived",
] as const;
export type RuleKind = (typeof RULE_KINDS)[number];

export const RULE_KIND_TITLES: Record<RuleKind, string> = {
  element: "Element rules",
  identity: "Identity rules",
  containment: "Containment rules",
  placement: "Placement rules",
  fold: "Fold rules",
  relationship: "Relationship rules",
  derived: "Derived rules",
};

export const RULE_KIND_HINTS: Record<RuleKind, string> = {
  element:
    "A source class, optionally guarded by an attribute value, becomes a target class. The first match wins.",
  identity: "Two source elements joined by this relationship are one target element.",
  containment: "A source relationship type means parent and child in the target.",
  placement:
    "A source relationship type puts one instance element in the target on each host: an element on three hosts is three instances, each with its host as parent.",
  fold: "A source element with no target class attaches to the element at the other end.",
  relationship: "A source relationship becomes a target relation.",
  derived: "A target relation stands for a two-link path through an intermediate element.",
};

/** What an id in a rule names: a taxonomy's class, predicate, relationship type or attribute. */
export type EntityRole = "class" | "predicate" | "property" | "attribute";

export type Segment = { entity: EntityRole; id: string; role: string } | { text: string };

export interface RuleLine {
  /** What the rule matches in the source taxonomy. */
  source: Segment[];
  /** What it becomes in the target taxonomy. */
  target: Segment[];
  /** A guard, setters, a direction and the like, one line each. */
  notes: Segment[][];
}

type Params = Record<string, unknown>;

function obj(value: unknown): Params {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Params)
    : {};
}

function str(value: unknown): string | undefined {
  return typeof value === "string" && value.length > 0 ? value : undefined;
}

function list(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

const text = (value: string): Segment => ({ text: value });

function entity(entityRole: EntityRole, value: unknown, role: string): Segment[] {
  const id = str(value);
  return id ? [{ entity: entityRole, id, role }] : [];
}

function entities(entityRole: EntityRole, value: unknown, role: string): Segment[] {
  return list(value).flatMap((id) => entity(entityRole, id, role));
}

/** A rule's kind from its params, for an update whose base holds only what it touches. */
export function inferRuleKind(params: unknown): RuleKind | undefined {
  const p = obj(params);
  if ("via_classes" in p) return "derived";
  if ("relationship_type" in p) return "host" in p ? "placement" : "containment";
  if ("host" in p) return "placement";
  if ("folded" in p) return "fold";
  if ("target_relation" in p) return "relationship";
  if ("source_class" in p) return "element";
  if ("predicate" in p && "target_class" in p) return "identity";
  return undefined;
}

export function isRuleKind(value: unknown): value is RuleKind {
  return RULE_KINDS.includes(value as RuleKind);
}

function setters(value: unknown): Segment[][] {
  return list(value).map((item, index) => {
    const s = obj(item);
    const role = `set[${index}]`;
    const from = str(s.from)
      ? [text("from"), ...entity("attribute", s.from, `${role}.from`)]
      : s.from_name === true
        ? [text("from its name")]
        : [text(`to "${String(s.value ?? "")}"`)];
    const suffix = str(s.suffix) ? [text(`+ "${s.suffix}"`)] : [];
    return [
      text("sets"),
      ...entity("attribute", s.attribute, `${role}.attribute`),
      ...from,
      ...suffix,
    ];
  });
}

function leg(label: string, value: unknown, role: string): Segment[] {
  const l = obj(value);
  const classes = entities("class", l.target_classes, `${role}.target_classes`);
  return [
    text(label),
    ...entity("predicate", l.predicate, `${role}.predicate`),
    text(`via its ${str(l.via_end) ?? "?"} end`),
    ...(classes.length > 0 ? [text("to"), ...classes] : []),
  ];
}

/** A rule's params as a line. Missing or malformed parts are left out, never thrown on. */
export function ruleLine(kind: RuleKind | undefined, params: unknown): RuleLine {
  const p = obj(params);
  switch (kind) {
    case "element": {
      const guard = obj(p.when);
      const values = list(guard.in ?? guard.not_in).map(String);
      const notes: Segment[][] = [];
      if (str(guard.attribute)) {
        notes.push([
          text("only when"),
          ...entity("attribute", guard.attribute, "when.attribute"),
          text(guard.in ? "is" : "is not"),
          text(values.join(" or ")),
        ]);
      }
      notes.push(...setters(p.set));
      if (str(p.match)) notes.push([text(`SKOS match: ${p.match}`)]);
      return {
        source: entity("class", p.source_class, "source_class"),
        target: entity("class", p.target_class, "target_class"),
        notes,
      };
    }
    case "identity":
      return {
        source: [text("elements joined by"), ...entity("predicate", p.predicate, "predicate")],
        target: entity("class", p.target_class, "target_class"),
        notes: [],
      };
    case "containment":
      return {
        source: entity("property", p.relationship_type, "relationship_type"),
        target: [
          text(`parent is the ${str(p.parent) ?? "?"} end`),
          text(`(${str(p.mode) ?? "?"})`),
        ],
        notes: [],
      };
    case "placement":
      return {
        source: entity("property", p.relationship_type, "relationship_type"),
        target: [
          ...entity("class", p.target_class, "target_class"),
          text(`one per host (the ${str(p.host) ?? "?"} end hosts)`),
        ],
        notes: [],
      };
    case "fold": {
      const classes = entities("class", p.classes, "classes");
      const notes: Segment[][] = [];
      if (classes.length > 0) notes.push([text("only for"), ...classes]);
      notes.push(...setters(p.set));
      return {
        source: [text("element at"), ...entity("predicate", p.predicate, "predicate")],
        target: [text(`folds into the other end (the ${str(p.folded) ?? "?"} end is folded)`)],
        notes,
      };
    }
    case "relationship":
      return {
        source: entity("predicate", p.predicate, "predicate"),
        target: entity("predicate", p.target_relation, "target_relation"),
        notes: [
          [text(p.direction === "flip" ? "flips its direction" : "keeps its direction")],
          ...(str(p.label) ? [[text(`labelled "${p.label}"`)]] : []),
        ],
      };
    case "derived":
      return {
        source: [text("via"), ...entities("class", p.via_classes, "via_classes")],
        target: entity("predicate", p.target_relation, "target_relation"),
        notes: [
          leg("first", p.from, "from"),
          leg("then", p.to, "to"),
          ...(str(p.label) ? [[text(`labelled "${p.label}"`)]] : []),
        ],
      };
    default:
      return { source: [], target: [], notes: [] };
  }
}

/** Every entity a line names, by what it is, for a name lookup. */
export function lineEntities(line: RuleLine): Array<{ entity: EntityRole; id: string }> {
  return [...line.source, ...line.target, ...line.notes.flat()].flatMap((segment) =>
    "entity" in segment ? [{ entity: segment.entity, id: segment.id }] : [],
  );
}

/** The class ids a mapping's settings name (merge_by_name). */
export function settingsClassIds(settings: unknown): string[] {
  return list(obj(settings).merge_by_name).filter((id): id is string => typeof id === "string");
}
