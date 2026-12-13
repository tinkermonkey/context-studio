import { useProperties } from "@/api/hooks/ontology";

/** Upper bound on one class's properties; a class with more is not a real schema. */
const MAX_PROPERTIES = 500;

interface ClassOpenPropertiesProps {
  classId: string;
}

/**
 * The property definitions a class is the domain of that have no range class.
 * The schema graph draws a property as a domain → range edge, so these would
 * otherwise not show at all.
 */
export function ClassOpenProperties({ classId }: ClassOpenPropertiesProps) {
  const { data, isPending, error } = useProperties(undefined, {
    domain_class_id: classId,
    limit: MAX_PROPERTIES,
  });
  const open = (data?.items ?? []).filter((p) => !p.range_class_id);

  return (
    <section
      className="class-open-properties"
      data-testid="class-open-properties"
      aria-labelledby="class-open-properties-title"
    >
      <h3 id="class-open-properties-title" className="class-open-properties__title">
        Properties with no range class
      </h3>
      {error ? (
        <p className="class-open-properties__note" role="alert">
          Could not load this class&apos;s properties.
        </p>
      ) : isPending ? (
        <p className="class-open-properties__note">Loading…</p>
      ) : open.length === 0 ? (
        <p className="class-open-properties__note">None: every property is drawn as an edge.</p>
      ) : (
        <ul className="class-open-properties__list">
          {open.map((property) => (
            <li key={property.id} className="class-open-properties__item">
              <span className="class-open-properties__name">{property.title}</span>
              <span className="class-open-properties__id">{property.identifier}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
