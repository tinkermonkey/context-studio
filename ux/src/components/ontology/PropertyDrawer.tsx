import { useState, useEffect } from "react";
import {
  InspectorPanel,
  TextInput as Input,
  KVGrid,
  ConfirmDialog,
  SegmentedControl,
} from "@tinkermonkey/heimdall-ui";
import { InlineInspector } from "@/components/ui/InlineInspector";
import { PendingProposalOperations } from "@/components/entity/PendingProposalOperations";
import { MappingUsedBy } from "@/components/mappings/MappingUsedBy";
import { useMappingUses } from "@/api/hooks/mappings";
import { mappingCheckPending } from "./mappingCheck";
import { ProposeDeleteDrawer } from "./ProposeDeleteDrawer";
import { EditableField } from "@/components/ui/EditableField";
import { SuggestField } from "@/components/ontology/suggesters/SuggestField";
import {
  useUpdateProperty,
  useDeleteProperty,
  useCreateProperty,
  useEdgeAttributes,
} from "@/api/hooks/ontology/useProperties";
import { cardinalityLabel, edgeAttributeLabel } from "./relationshipStructure";
import { useRelationships } from "@/api/hooks/ontology/useRelationships";
import { useClass, useClassesByIds } from "@/api/hooks/ontology/useClasses";
import { useToasts } from "@/components/ui/Toast";
import { useUndoDelete } from "@/hooks/useUndoDelete";
import { propertiesCopy } from "@/routes/app/schema/properties/-copy";
import { ApiError } from "@/api/client/interceptors";
import type { components } from "@/api/types";

type PropertyDefinitionResponse = components["schemas"]["PropertyDefinitionResponse"];

interface PropertyDrawerProps {
  property: PropertyDefinitionResponse | null;
}

const RELEVANCE_OPTIONS = [
  { value: "none", label: "Not Evaluated" },
  { value: "true", label: "Relevant" },
  { value: "false", label: "Irrelevant" },
];

function relevanceToString(value: boolean | null | undefined): string {
  if (value === true) return "true";
  if (value === false) return "false";
  return "none";
}

function stringToRelevance(value: string): boolean | null {
  if (value === "true") return true;
  if (value === "false") return false;
  return null;
}

export function PropertyDrawer({ property }: PropertyDrawerProps) {
  const [mode, setMode] = useState<"view" | "edit">("view");
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [proposingDelete, setProposingDelete] = useState(false);
  const [descriptionDraft, setDescriptionDraft] = useState(property?.description ?? "");
  const [relevanceValue, setRelevanceValue] = useState<boolean | null>(
    property?.is_relevant ?? null,
  );

  const { toast } = useToasts();
  const updateMutation = useUpdateProperty();
  const deleteMutation = useDeleteProperty();
  const createMutation = useCreateProperty();

  // The five most recent usages plus the server total; titles resolve by id.
  const { data: relationshipsResponse } = useRelationships(
    { property_id: property?.id, limit: 5, sort_by: "created_at", sort_order: "desc" },
    { enabled: !!property?.id },
  );
  const propertyRelationships = relationshipsResponse?.items || [];
  const edgeAttributesQuery = useEdgeAttributes(property?.id);
  const edgeAttributes = edgeAttributesQuery.data ?? [];
  // Mapping rules that name the type or its edge attributes: deleting it directly
  // would break them, so Delete proposes it instead (#1870), on the taxonomy of
  // its domain class (else its range class), as the server reads it
  const usesQuery = useMappingUses([property?.id, ...edgeAttributes.map((a) => a.id)]);
  const endClassId = property?.domain_class_id ?? property?.range_class_id ?? null;
  const endClassQuery = useClass(endClassId ?? "");
  const endClass = endClassQuery.data;
  const onDelete = () => {
    // Until the lookup has answered for the type and its edge attributes, a
    // direct delete could orphan rules it hasn't seen yet
    if (!edgeAttributesQuery.isSuccess || !usesQuery.isSuccess) {
      toast(
        "error",
        mappingCheckPending("relationship type", edgeAttributesQuery.error ?? usesQuery.error),
      );
      return;
    }
    if (usesQuery.data.length === 0) {
      setShowDeleteConfirm(true);
      return;
    }
    if (!endClassId) {
      toast(
        "error",
        "Mapping rules name this relationship type, and with no domain or range class it has no taxonomy to propose its delete on. Fix or remove those rules first.",
      );
      return;
    }
    if (!endClass) {
      toast("error", mappingCheckPending("relationship type", endClassQuery.error));
      return;
    }
    setProposingDelete(true);
  };
  const relationshipTotal = relationshipsResponse?.total ?? propertyRelationships.length;
  const { data: classesResponse } = useClassesByIds(
    propertyRelationships.flatMap((rel) => [rel.source_id, rel.target_id]),
  );
  const classMap = new Map((classesResponse?.items || []).map((c) => [c.id, c.title]));

  const { performDelete, undo } = useUndoDelete({
    onDelete: (id: string) => deleteMutation.mutateAsync(id),
    onDeleteError: (id: string, error: Error) => {
      toast("error", `Failed to delete property: ${error.message}`);
    },
    undoWindowMs: 8000,
  });

  useEffect(() => {
    setMode("view");
    setDescriptionDraft(property?.description ?? "");
    setRelevanceValue(property?.is_relevant ?? null);
  }, [property]);

  const handleDelete = async () => {
    if (!property) return;
    await performDelete(property.id);
    toast("success", propertiesCopy.delete.successToast, "Undo", {
      action: {
        label: "Undo",
        onAction: undo,
      },
      autoDismissMs: 8000,
    });
  };

  if (!property) return null;

  const handleDuplicate = async () => {
    try {
      const baseIdentifier = property.identifier + "_copy";
      await createMutation.mutateAsync({
        identifier: baseIdentifier,
        title: `Copy of ${property.title}`,
        description: property.description ?? undefined,
      });
      toast("success", "Property duplicated");
    } catch (error) {
      const message = error instanceof ApiError ? error.detail : "Failed to duplicate property";
      toast("error", message);
    }
  };

  const handleSaveDescription = async (value: string) => {
    if (value === (property.description ?? "")) return;
    try {
      await updateMutation.mutateAsync({ id: property.id, data: { description: value || null } });
    } catch (error) {
      const message = error instanceof ApiError ? error.detail : "Failed to save description";
      toast("error", message);
      setDescriptionDraft(property.description ?? "");
    }
  };

  const handleRelevanceChange = async (value: string) => {
    const newIsRelevant = stringToRelevance(value);
    setRelevanceValue(newIsRelevant);
    try {
      await updateMutation.mutateAsync({ id: property.id, data: { is_relevant: newIsRelevant } });
    } catch (error) {
      const message = error instanceof ApiError ? error.detail : "Failed to update relevance";
      toast("error", message);
      setRelevanceValue(property.is_relevant ?? null);
    }
  };

  return (
    <>
      <InlineInspector
        eyebrow="property"
        title={property.title}
        id={property.id}
        mode={mode}
        onEdit={() => setMode("edit")}
        onDone={() => setMode("view")}
        onDelete={onDelete}
        onDuplicate={() => {
          void handleDuplicate();
        }}
        data-testid="property-inspector"
      >
        {mode === "view" ? (
          <>
            <InspectorPanel.Section title="Details">
              <KVGrid
                rows={[
                  { key: "Identifier", value: property.identifier },
                  { key: "Title", value: property.title },
                  { key: "Predicate", value: property.canonical_predicate || "—" },
                  { key: "Description", value: property.description || "—" },
                  { key: "Cardinality", value: cardinalityLabel(property) },
                  { key: "Hierarchy", value: property.hierarchy ? "yes (no cycles)" : "no" },
                  { key: "Symmetric", value: property.symmetric ? "yes" : "no" },
                  {
                    key: "Created",
                    value: new Date(property.created_at ?? "").toLocaleDateString(),
                  },
                ]}
              />
            </InspectorPanel.Section>

            {edgeAttributes.length > 0 && (
              <InspectorPanel.Section title="Edge Attributes">
                <div data-testid="property-edge-attributes">
                  <KVGrid
                    rows={[...edgeAttributes]
                      .sort((a, b) => (a.sort_order ?? 0) - (b.sort_order ?? 0))
                      .map((attribute) => ({
                        key: attribute.identifier,
                        value: edgeAttributeLabel(attribute),
                      }))}
                  />
                </div>
              </InspectorPanel.Section>
            )}

            <PendingProposalOperations kind="property" entityId={property.id} inInspector />

            <MappingUsedBy entityIds={[property.id, property.predicate_id]} inInspector />

            <InspectorPanel.Section title="Used By Relationships">
              {propertyRelationships.length === 0 ? (
                <KVGrid rows={[{ key: "Relationships", value: "None" }]} />
              ) : (
                <KVGrid
                  rows={[
                    { key: "Total", value: String(relationshipTotal) },
                    ...propertyRelationships.map((rel) => ({
                      key: classMap.get(rel.source_id) ?? rel.source_id.slice(0, 8),
                      value: `→ ${classMap.get(rel.target_id) ?? rel.target_id.slice(0, 8)}`,
                    })),
                  ]}
                />
              )}
            </InspectorPanel.Section>
          </>
        ) : (
          <>
            <InspectorPanel.Section title="Details">
              <div className="stack">
                <div>
                  <label className="form-group-label">Identifier</label>
                  <Input
                    type="text"
                    value={property.identifier}
                    disabled
                    mono
                    data-testid="property-drawer-identifier"
                  />
                </div>

                <EditableField
                  label="Title"
                  value={property.title}
                  onSave={async (v) => {
                    await updateMutation.mutateAsync({ id: property.id, data: { title: v } });
                  }}
                  validate={(v) => (!v.trim() ? "Title is required" : undefined)}
                  data-testid="property-drawer-title-field"
                />

                <EditableField
                  label="Predicate"
                  value={property.canonical_predicate ?? ""}
                  onSave={async (v) => {
                    await updateMutation.mutateAsync({
                      id: property.id,
                      data: { canonical_predicate: v.trim() || null },
                    });
                  }}
                  validate={(v) =>
                    !v.trim() && property.canonical_predicate
                      ? "A relationship type's predicate can't be cleared"
                      : undefined
                  }
                  placeholder="e.g. navigates-to"
                  mono
                  data-testid="property-drawer-canonical-predicate-field"
                />

                <div
                  onBlur={(e) => {
                    if (!e.currentTarget.contains(e.relatedTarget as Node)) {
                      void handleSaveDescription(descriptionDraft);
                    }
                  }}
                >
                  <label className="form-group-label">Description</label>
                  <SuggestField
                    entityId={property.id}
                    value={descriptionDraft}
                    onChange={setDescriptionDraft}
                    onCommit={(v) => void handleSaveDescription(v)}
                    rows={4}
                    testId="property-drawer-description-input"
                  />
                </div>

                <div>
                  <label className="form-group-label">Relevance</label>
                  <SegmentedControl
                    value={relevanceToString(relevanceValue)}
                    onChange={(v) => {
                      void handleRelevanceChange(String(v));
                    }}
                    options={RELEVANCE_OPTIONS}
                    data-testid="property-drawer-relevance-control"
                  />
                </div>
              </div>
            </InspectorPanel.Section>

            <InspectorPanel.Section title="Metrics">
              <KVGrid
                rows={[
                  {
                    key: "Created",
                    value: new Date(property.created_at ?? "").toLocaleDateString(),
                  },
                ]}
              />
            </InspectorPanel.Section>
          </>
        )}
      </InlineInspector>

      <ConfirmDialog
        isOpen={showDeleteConfirm}
        onClose={() => setShowDeleteConfirm(false)}
        title={propertiesCopy.delete.confirmTitle}
        message={
          <span data-testid="property-delete-confirm">
            This property will be permanently deleted.
          </span>
        }
        confirmLabel={propertiesCopy.delete.confirmButton}
        onConfirm={() => {
          void handleDelete();
        }}
        variant="danger"
      />
      <ProposeDeleteDrawer
        target={
          proposingDelete && endClass
            ? {
                kind: "property",
                id: property.id,
                title: property.title,
                taxonomyId: endClass.taxonomy_id,
              }
            : null
        }
        onClose={() => setProposingDelete(false)}
      />
    </>
  );
}
