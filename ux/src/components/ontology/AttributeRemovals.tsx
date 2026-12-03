import { useState } from "react";
import { Button, ConfirmDialog } from "@tinkermonkey/heimdall-ui";
import {
  useDeleteAttributeDefinition,
  useUpdateAttributeDefinition,
} from "@/api/hooks/ontology/useClasses";
import type { MappingUse } from "@/api/services/mappings";
import type { components } from "@/api/types";
import { useToasts } from "@/components/ui/Toast";
import { ApiError } from "@/api/client/interceptors";
import { mappingCheckPending } from "./mappingCheck";
import { ProposeDeleteDrawer, type DeleteTarget } from "./ProposeDeleteDrawer";
import "./AttributeRemovals.css";

type AttributeDefinition = components["schemas"]["AttributeDefinitionResponse"];

/** An attribute to remove, or only one of its allowed values. */
interface Removal {
  attribute: AttributeDefinition;
  value?: string;
}

interface AttributeRemovalsProps {
  attributes: AttributeDefinition[];
  /** The mapping uses of the attributes (the drawer's lookup); undefined until it answers. */
  uses: MappingUse[] | undefined;
  /** Why the lookup (or what it needs) failed, if it did. */
  checkError?: Error | null;
  /**
   * The taxonomy a removal rules name is proposed on: undefined while it
   * loads, null when there is none (a relationship type with no end class).
   */
  taxonomyId: string | null | undefined;
  "data-testid": string;
}

/** "string required default each": an attribute in brief, its allowed values shown apart. */
function typeLabel(attribute: AttributeDefinition): string {
  const parts = [attribute.datatype];
  if (attribute.is_required) parts.push("required");
  if (attribute.default_value) parts.push(`default ${attribute.default_value}`);
  return parts.join(" ");
}

/** Whether the value is the attribute's default, which removing it clears. */
function isDefault(attribute: AttributeDefinition, value: string): boolean {
  return !!attribute.default_value && attribute.default_value === value;
}

/**
 * The attributes of a class or relationship type, each with Remove and, when
 * it allows two or more values, a remove per value (#1949). As Delete on a
 * class (#1870): when a mapping rule names the attribute, the removal opens
 * the Propose delete drawer (the rules it would break, with their fixes);
 * otherwise a confirm, then the change is made directly.
 */
export function AttributeRemovals({
  attributes,
  uses,
  checkError,
  taxonomyId,
  "data-testid": testId,
}: AttributeRemovalsProps) {
  const { toast } = useToasts();
  const [confirming, setConfirming] = useState<Removal | null>(null);
  const [proposing, setProposing] = useState<DeleteTarget | null>(null);
  const deleteMutation = useDeleteAttributeDefinition();
  const updateMutation = useUpdateAttributeDefinition();

  const remove = (removal: Removal) => {
    const { attribute, value } = removal;
    // Until the lookup has answered, a direct change could orphan rules it hasn't seen
    if (uses === undefined) {
      toast("error", mappingCheckPending("attribute", checkError, "Remove"));
      return;
    }
    if (!uses.some((u) => u.entity_id === attribute.id)) {
      setConfirming(removal);
      return;
    }
    if (taxonomyId === null) {
      toast(
        "error",
        "Mapping rules name this attribute, and with no domain or range class its relationship type has no taxonomy to propose the change on. Fix or remove those rules first.",
      );
      return;
    }
    if (taxonomyId === undefined) {
      toast("error", mappingCheckPending("attribute", checkError, "Remove"));
      return;
    }
    setProposing({
      kind: "attribute",
      id: attribute.id,
      title: attribute.identifier,
      taxonomyId,
      removeValue:
        value === undefined
          ? undefined
          : {
              value,
              allowedValues: attribute.allowed_values ?? [],
              clearsDefault: isDefault(attribute, value),
            },
    });
  };

  const removeDirectly = async () => {
    if (!confirming) return;
    const { attribute, value } = confirming;
    // Closed before the request, so a second click can't send it again
    setConfirming(null);
    try {
      if (value === undefined) {
        await deleteMutation.mutateAsync(attribute.id);
        toast("success", `Removed the attribute ${attribute.identifier}`);
      } else {
        const kept = (attribute.allowed_values ?? []).filter((v) => v !== value);
        // The default must stay an allowed value: removing it clears the default ("")
        const data = isDefault(attribute, value)
          ? { allowed_values: kept, default_value: "" }
          : { allowed_values: kept };
        await updateMutation.mutateAsync({ id: attribute.id, data });
        toast("success", `Removed ${value} from ${attribute.identifier}`);
      }
    } catch (error) {
      const message = error instanceof ApiError ? error.detail : (error as Error).message;
      toast("error", `Couldn't remove it: ${message}`);
    }
  };

  const sorted = [...attributes].sort((a, b) => (a.sort_order ?? 0) - (b.sort_order ?? 0));
  return (
    <div className="attribute-removals" data-testid={testId}>
      {sorted.map((attribute) => {
        const values = attribute.allowed_values ?? [];
        return (
          <div
            key={attribute.id}
            className="attribute-removals__row"
            data-testid={`attribute-row-${attribute.id}`}
          >
            <div className="attribute-removals__head">
              <span className="attribute-removals__name mono">{attribute.identifier}</span>
              <span className="attribute-removals__type">{typeLabel(attribute)}</span>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => remove({ attribute })}
                aria-label={`Remove attribute ${attribute.identifier}`}
                data-testid={`attribute-remove-${attribute.id}`}
              >
                Remove
              </Button>
            </div>
            {values.length > 0 && (
              <ul
                className="attribute-removals__values"
                aria-label={`Allowed values of ${attribute.identifier}`}
              >
                {values.map((value, i) => (
                  <li
                    key={i}
                    className="attribute-removals__value"
                    data-testid={`attribute-value-${attribute.id}-${i}`}
                  >
                    {value}
                    {/* Removing the only value would allow any: not a removal */}
                    {values.length > 1 && (
                      <button
                        type="button"
                        className="attribute-removals__value-remove"
                        onClick={() => remove({ attribute, value })}
                        aria-label={`Remove allowed value ${value} of ${attribute.identifier}`}
                        data-testid={`attribute-value-remove-${attribute.id}-${i}`}
                      >
                        ×
                      </button>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </div>
        );
      })}
      <ConfirmDialog
        isOpen={!!confirming}
        onClose={() => setConfirming(null)}
        onConfirm={() => void removeDirectly()}
        title={confirming?.value === undefined ? "Remove attribute" : "Remove allowed value"}
        message={
          confirming?.value === undefined
            ? `Remove the attribute ${confirming?.attribute.identifier}? This cannot be undone.`
            : `Remove ${confirming.value} from the allowed values of ${confirming.attribute.identifier}?${
                isDefault(confirming.attribute, confirming.value)
                  ? " It is the default, so the attribute will have no default."
                  : ""
              }`
        }
        confirmLabel="Remove"
      />
      <ProposeDeleteDrawer target={proposing} onClose={() => setProposing(null)} />
    </div>
  );
}
