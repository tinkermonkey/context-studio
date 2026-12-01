import { Chip } from "@tinkermonkey/heimdall-ui";
import { useMapping } from "@/api/hooks/mappings";
import type { ProposedOperation } from "@/api/services/proposals";
import { asApplied } from "@/components/proposals/proposalModel";
import type { OperationContext } from "@/components/proposals/useOperationContext";
import { operationRule } from "./ruleOperation";
import { RuleLine } from "./RuleLine";
import { ruleLine, settingsClassIds, type RuleLine as RuleLineModel } from "./ruleModel";
import "./mappings.css";

function labeler(operation: ProposedOperation, context: OperationContext) {
  return ({ id }: { id: string }) => ({ text: context.nameOf(id, operation) ?? id });
}

/** A rule's line without its notes: one line for a table cell. */
function summary(line: RuleLineModel): RuleLineModel {
  return { ...line, notes: [] };
}

/**
 * A mapping_rule operation's rule as source-to-target chips: a create shows the
 * new rule, a delete the one removed (struck through), and an update the rule
 * as it is now and as it becomes. `compact` is one line, for a table cell.
 */
export function OperationRule({
  operation: proposed,
  context,
  compact,
}: {
  operation: ProposedOperation;
  context: OperationContext;
  compact?: boolean;
}) {
  const operation = asApplied(proposed);
  const { kind, beforeKind, before, after } = operationRule(operation);
  const label = labeler(proposed, context);
  const shape = compact ? summary : (line: RuleLineModel) => line;
  const id = proposed.id;
  const hasAfter = after !== undefined;
  const hasBefore = before !== undefined && operation.op !== "create";
  if (!hasAfter && !hasBefore) return null;
  return (
    <div className="rule-line" data-testid={`operation-rule-${id}`} data-rule-kind={kind}>
      {hasBefore && !(compact && hasAfter) && (
        <>
          {!compact && hasAfter && <span className="rule-line__text">Now</span>}
          <RuleLine
            line={shape(ruleLine(beforeKind, before))}
            label={label}
            tone={operation.op === "delete" ? "removed" : "before"}
            data-testid={`operation-rule-before-${id}`}
          />
        </>
      )}
      {hasAfter && (
        <>
          {!compact && hasBefore && <span className="rule-line__text">Becomes</span>}
          <RuleLine
            line={shape(ruleLine(kind, after))}
            label={label}
            data-testid={`operation-rule-after-${id}`}
          />
        </>
      )}
    </div>
  );
}

/** Which mapping a rule operation is on, and where among its rules a create or move puts it. */
export function OperationRuleWhere({ operation }: { operation: ProposedOperation }) {
  const mappingId = (operation.fields?.mapping_id ?? operation.base?.mapping_id) as
    | string
    | undefined;
  const { data: mapping } = useMapping(typeof mappingId === "string" ? mappingId : undefined);
  const { kind } = operationRule(operation);
  const position = operation.fields?.position;
  return (
    <span className="review-muted" data-testid="review-mapping-rule-where">
      {kind ? `${kind} rule` : "rule"}
      {mapping ? ` of mapping ${mapping.identifier}` : ""}
      {typeof position === "number" ? `, at position ${position + 1}` : ""}
    </span>
  );
}

/** A mapping operation's settings and target taxonomy, by name. */
export function OperationMappingSettings({
  operation,
  context,
}: {
  operation: ProposedOperation;
  context: OperationContext;
}) {
  const settings = (operation.fields?.settings ?? operation.base?.settings) as
    | Record<string, unknown>
    | undefined;
  const target = (operation.fields?.target_taxonomy_id ?? operation.base?.target_taxonomy_id) as
    | string
    | undefined;
  const merged = settingsClassIds(settings);
  const depth = settings?.fold_depth;
  if (!target && merged.length === 0 && depth === undefined) return null;
  return (
    <div className="rule-line" data-testid={`operation-mapping-${operation.id}`}>
      {target && (
        <div className="rule-line__main">
          <span className="rule-line__text">Reads its taxonomy as</span>
          <Chip form="id-tag">{context.nameOf(target, operation) ?? target}</Chip>
        </div>
      )}
      {merged.length > 0 && (
        <div className="rule-line__main">
          <span className="rule-line__text">Merges by name</span>
          {merged.map((classId) => (
            <Chip key={classId} form="id-tag">
              {context.nameOf(classId, operation) ?? classId}
            </Chip>
          ))}
        </div>
      )}
      {depth !== undefined && (
        <div className="rule-line__main">
          <span className="rule-line__text">Fold depth</span>
          <Chip form="id-tag">{String(depth)}</Chip>
        </div>
      )}
    </div>
  );
}
