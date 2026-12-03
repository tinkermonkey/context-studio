import { Chip, InspectorPanel, Panel } from "@tinkermonkey/heimdall-ui";
import { useMappingUses } from "@/api/hooks/mappings";
import type { MappingUse } from "@/api/services/mappings";
import { EntityLink } from "@/components/entity/EntityLink";
import "./mappings.css";

interface MappingUsedByProps {
  /** The entities whose uses to list: a class and its attributes, a relationship type and its predicate. */
  entityIds: Array<string | null | undefined>;
  /** Render as an InspectorPanel section (inside a drawer) rather than a page panel. */
  inInspector?: boolean;
}

function rowKey(use: MappingUse): string {
  return `${use.mapping_id}-${use.rule_id ?? "settings"}-${use.role}-${use.entity_id}`;
}

/** "element rule #2 'persona'", or "settings" for a mapping's own settings. */
function placeOf(use: MappingUse): string {
  if (!use.rule_kind) return "settings";
  const name = use.rule_identifier ? ` '${use.rule_identifier}'` : "";
  return `${use.rule_kind} rule #${(use.rule_position ?? 0) + 1}${name}`;
}

function UseRow({ use }: { use: MappingUse }) {
  return (
    <li
      className="mapping-uses__item"
      data-testid={`mapping-use-${use.rule_id ?? use.mapping_id}-${use.entity_id}`}
    >
      <EntityLink kind="mapping" id={use.mapping_id}>
        {use.mapping_identifier}
      </EntityLink>
      <EntityLink
        kind="mapping"
        id={use.mapping_id}
        search={{ rule: use.rule_id ?? "settings" }}
        data-testid={`mapping-use-link-${use.rule_id ?? use.mapping_id}-${use.entity_id}`}
      >
        {placeOf(use)}
      </EntityLink>
      <Chip form="id-tag" title={`Where in the rule: ${use.role}`}>
        {use.side}
      </Chip>
      {use.entity_kind === "attribute" && <Chip variant="violet">attribute</Chip>}
    </li>
  );
}

/**
 * The mapping rules (and mapping settings) that name an entity, each linking to
 * its mapping. Renders nothing while loading, on a failed lookup, or when none
 * names it. The rule's place links to the rule on the mapping page, which
 * scrolls to it and highlights it.
 */
export function MappingUsedBy({ entityIds, inInspector }: MappingUsedByProps) {
  const { data: uses } = useMappingUses(entityIds);
  if (!uses || uses.length === 0) return null;

  const list = (
    <ul className="mapping-uses" aria-label="Mapping rules that name it" data-testid="mapping-uses">
      {uses.map((use) => (
        <UseRow key={rowKey(use)} use={use} />
      ))}
    </ul>
  );
  return inInspector ? (
    <InspectorPanel.Section title="Used by mapping rules" count={uses.length}>
      {list}
    </InspectorPanel.Section>
  ) : (
    <Panel
      title={`Used by mapping rules · ${uses.length}`}
      subtitle="Deleting or narrowing it needs these rules fixed first"
      noPadding
      data-testid="mapping-used-by"
    >
      {list}
    </Panel>
  );
}
