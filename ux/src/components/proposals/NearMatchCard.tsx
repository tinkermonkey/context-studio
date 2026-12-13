import { useClassesByIds } from "@/api/hooks/ontology/useClasses";
import { useIndividual, useIndividualsByIds } from "@/api/hooks/ontology/useIndividuals";
import { usePropertiesByIds } from "@/api/hooks/ontology/useProperties";
import { useRelationshipsTouching } from "@/api/hooks/ontology/useRelationships";
import { formatAgo } from "./proposalModel";
import { matchText, similarityLabel, type NearMatch } from "./sourceModel";
import "./proposals.css";

/** How many of a near match's relationships its card lists. */
export const RELATIONSHIPS_LISTED = 3;

/**
 * What a near match is (#2135), so a reviewer need not guess: its title and
 * classes, what it means, its other names, how it matched and where it came
 * from, and a few of its relationships. Read when the card opens.
 */
export function NearMatchCard({ match }: { match: NearMatch }) {
  const { data: individual, isLoading } = useIndividual(match.entity_id);
  const classIds = individual?.class_ids ?? match.found?.class_ids ?? [];
  const { data: classes } = useClassesByIds(classIds);
  const classTitles = classIds.map(
    (id, i) =>
      classes?.items.find((c) => c.id === id)?.title ?? match.found?.class_titles[i] ?? "a class",
  );
  const touching = useRelationshipsTouching([match.entity_id], RELATIONSHIPS_LISTED);
  const others = touching.items.map((r) =>
    r.source_id === match.entity_id ? r.target_id : r.source_id,
  );
  const { data: ends } = useIndividualsByIds(others);
  const { data: properties } = usePropertiesByIds(
    touching.items.map((r) => r.property_definition_id),
  );
  const titleOf = (id: string) => ends?.items.find((i) => i.id === id)?.title ?? "an individual";
  const predicateOf = (id: string) => {
    const property = properties?.items.find((p) => p.id === id);
    return property?.canonical_predicate ?? property?.title ?? "related to";
  };
  const title = individual?.title ?? match.title ?? match.entity_id;
  const found = match.found;
  const how = [
    similarityLabel(match),
    found && !(found.offered && found.matched_by === "similarity") ? matchText(found) : undefined,
  ].filter(Boolean);
  const labels = individual?.alternative_labels ?? [];
  return (
    <div className="near-match-card" data-testid={`near-match-card-${match.entity_id}`}>
      <span className="near-match-card__title">{title}</span>
      {classTitles.length > 0 && (
        <span className="near-match-card__classes" data-testid="near-match-card-classes">
          {classTitles.map((t, i) => (
            <span key={`${classIds[i]}`} className="near-match-card__class">
              {t}
            </span>
          ))}
        </span>
      )}
      <p className="near-match-card__text">
        {individual?.description || (isLoading ? "Loading…" : "No description.")}
      </p>
      {labels.length > 0 && (
        <span className="near-match-card__muted">Also called {labels.join(", ")}</span>
      )}
      {how.length > 0 && <span className="near-match-card__muted">{how.join(" · ")}</span>}
      {found?.created_at && (
        <span className="near-match-card__muted">
          Landed {formatAgo(found.created_at)}
          {found.proposal_id
            ? ` from proposal ${found.proposal_title ?? found.proposal_id.slice(0, 8)}`
            : ""}
        </span>
      )}
      {touching.items.length > 0 && (
        <span
          className="near-match-card__relationships"
          data-testid="near-match-card-relationships"
        >
          {touching.items.map((r) => (
            <span key={r.id} className="near-match-card__relationship">
              {r.source_id === match.entity_id
                ? `${predicateOf(r.property_definition_id)} ${titleOf(r.target_id)}`
                : `${titleOf(r.source_id)} ${predicateOf(r.property_definition_id)} this`}
            </span>
          ))}
          {touching.total > touching.items.length && (
            <span className="near-match-card__muted">and more</span>
          )}
        </span>
      )}
    </div>
  );
}
