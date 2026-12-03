import { useId, useMemo, useState } from "react";
import {
  Button,
  Chip,
  EntityPicker,
  Field,
  Icon,
  NumberInput,
  SegmentedControl,
  Select,
  TextInput,
} from "@tinkermonkey/heimdall-ui";
import type { Choice, MappingChoices } from "@/api/services/mappings";
import type { RuleKind } from "../ruleModel";
import {
  LEG_FIELDS,
  RULE_FIELDS,
  SETTINGS_FIELDS,
  type ChoiceKind,
  type FieldSpec,
  type Side,
} from "./ruleFields";
import "./ruleEditor.css";

type Params = Record<string, unknown>;

/** What is edited: one rule kind's params, or the mapping's settings. */
export type EditedKind = RuleKind | "settings";

export interface RuleEditorProps {
  kind: EditedKind;
  /** The params (or settings) as they stand in the editor. */
  value: Params;
  onChange: (value: Params) => void;
  /** What each side of the mapping offers; the pickers wait for it. */
  choices: MappingChoices | undefined;
  /** Ids to name when the choices don't list them (an entity that is gone). */
  labels?: Map<string, string>;
  "data-testid"?: string;
}

const RESULTS_LIMIT = 50;

function obj(value: unknown): Params {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Params)
    : {};
}

function ids(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((v): v is string => typeof v === "string") : [];
}

function choiceLabel(choice: Choice): string {
  return choice.owner_title ? `${choice.title} (${choice.owner_title})` : choice.title;
}

function sideList(choices: MappingChoices | undefined, side: Side, of: ChoiceKind): Choice[] {
  return choices ? choices[side][of] : [];
}

interface PickerProps {
  options: Choice[];
  /** The picked ids, in order; one for a single pick. */
  picked: string[];
  multiple: boolean;
  onPick: (ids: string[]) => void;
  labels?: Map<string, string>;
  disabled: boolean;
  inputId: string;
  testId: string;
}

/**
 * Pick one entity, or several, from a side's choices by typing part of its
 * name or identifier. A picked id the choices don't list (gone, or of another
 * kind) shows as a rose chip, so a broken reference is plain to see.
 */
function ChoicePicker({
  options,
  picked,
  multiple,
  onPick,
  labels,
  disabled,
  inputId,
  testId,
}: PickerProps) {
  const [query, setQuery] = useState("");
  const byId = useMemo(() => new Map(options.map((o) => [o.id, o])), [options]);
  const results = useMemo(() => {
    const words = query.trim().toLowerCase();
    if (!words) return [];
    return options
      .filter((o) => !picked.includes(o.id))
      .filter((o) =>
        [o.title, o.identifier ?? "", o.owner_title ?? ""].some((t) =>
          t.toLowerCase().includes(words),
        ),
      )
      .slice(0, RESULTS_LIMIT)
      .map((o) => ({ id: o.id, label: choiceLabel(o) }));
  }, [options, picked, query]);

  return (
    <div className="rule-editor__picker" data-testid={testId}>
      {picked.length > 0 && (
        <div className="rule-editor__picked" role="list" aria-label="Picked">
          {picked.map((id) => {
            const found = byId.get(id);
            return (
              <span key={id} role="listitem" className="rule-editor__picked-item">
                <Chip
                  form={found ? "id-tag" : "default"}
                  variant={found ? undefined : "rose"}
                  title={
                    found ? (found.identifier ?? undefined) : "Not on this side of the mapping"
                  }
                  data-testid={`${testId}-picked`}
                  data-entity-id={id}
                >
                  {found ? choiceLabel(found) : (labels?.get(id) ?? id)}
                </Chip>
                <Button
                  variant="ghost"
                  size="sm"
                  icon
                  aria-label={`Remove ${found ? found.title : id}`}
                  disabled={disabled}
                  onClick={() => onPick(picked.filter((p) => p !== id))}
                  data-testid={`${testId}-remove`}
                >
                  <Icon name="x" size={12} />
                </Button>
              </span>
            );
          })}
        </div>
      )}
      {(multiple || picked.length === 0) && (
        <EntityPicker
          inputId={inputId}
          query={query}
          onQueryChange={setQuery}
          results={results}
          onSelect={(result) => {
            onPick(multiple ? [...picked, result.id] : [result.id]);
            setQuery("");
          }}
          onClear={() => setQuery("")}
          placeholder={disabled ? "Loading…" : "Search by name…"}
          disabled={disabled}
          data-testid={`${testId}-input`}
        />
      )}
    </div>
  );
}

interface FieldProps {
  spec: FieldSpec;
  value: unknown;
  onChange: (value: unknown) => void;
  choices: MappingChoices | undefined;
  labels?: Map<string, string>;
  testId: string;
}

function GuardField({ value, onChange, choices, labels, testId }: Omit<FieldProps, "spec">) {
  const inputId = useId();
  const guard = obj(value);
  const attributes = sideList(choices, "source", "attributes");
  const attribute = attributes.find((a) => a.id === guard.attribute);
  const mode = guard.not_in ? "not_in" : "in";
  const values = ids(guard[mode]);
  const allowed = attribute?.allowed_values ?? [];
  const set = (next: Params) => onChange(next);
  return (
    <div className="rule-editor__group" data-testid={testId}>
      <ChoicePicker
        options={attributes}
        picked={typeof guard.attribute === "string" ? [guard.attribute] : []}
        multiple={false}
        onPick={(picked) => set(picked.length ? { attribute: picked[0], in: [] } : {})}
        labels={labels}
        disabled={!choices}
        inputId={inputId}
        testId={`${testId}-attribute`}
      />
      {typeof guard.attribute === "string" && (
        <div className="rule-editor__row">
          <SegmentedControl
            value={mode}
            onChange={(next) => set({ attribute: guard.attribute, [String(next)]: values })}
            options={[
              { value: "in", label: "is" },
              { value: "not_in", label: "is not" },
            ]}
            aria-label="Guard test"
            data-testid={`${testId}-mode`}
          />
          {allowed.length > 0 ? (
            <Select
              multiple
              values={values}
              onValuesChange={(next) => set({ attribute: guard.attribute, [mode]: next })}
              placeholder="Values…"
              ariaLabel="Guard values"
              data-testid={`${testId}-values`}
            >
              {/* A value the attribute no longer allows stays pickable, to be dropped. */}
              {[...new Set([...allowed, ...values])].map((v) => (
                <Select.CheckboxItem key={v} value={v}>
                  {v}
                </Select.CheckboxItem>
              ))}
            </Select>
          ) : (
            <TextInput
              value={values.join(", ")}
              onChange={(e) =>
                set({
                  attribute: guard.attribute,
                  [mode]: e.target.value
                    .split(",")
                    .map((v) => v.trim())
                    .filter(Boolean),
                })
              }
              placeholder="value, value"
              aria-label="Guard values"
              data-testid={`${testId}-values`}
            />
          )}
        </div>
      )}
    </div>
  );
}

function SetterRow({
  setter,
  onChange,
  onRemove,
  choices,
  labels,
  testId,
}: {
  setter: Params;
  onChange: (setter: Params) => void;
  onRemove: () => void;
  choices: MappingChoices | undefined;
  labels?: Map<string, string>;
  testId: string;
}) {
  const attributeId = useId();
  const fromId = useId();
  const source = setter.from_name === true ? "from_name" : "from" in setter ? "from" : "value";
  const keep = (next: Params) => ({
    attribute: setter.attribute,
    ...next,
    ...(next.value === undefined && setter.suffix ? { suffix: setter.suffix } : {}),
  });
  return (
    <li className="rule-editor__setter" data-testid={testId}>
      <ChoicePicker
        options={sideList(choices, "target", "attributes")}
        picked={typeof setter.attribute === "string" ? [setter.attribute] : []}
        multiple={false}
        onPick={(picked) => onChange({ ...setter, attribute: picked[0] })}
        labels={labels}
        disabled={!choices}
        inputId={attributeId}
        testId={`${testId}-attribute`}
      />
      <SegmentedControl
        value={source}
        onChange={(next) =>
          onChange(
            next === "from_name"
              ? keep({ from_name: true })
              : next === "from"
                ? keep({ from: "" })
                : { attribute: setter.attribute, value: "" },
          )
        }
        options={[
          { value: "value", label: "a value" },
          { value: "from", label: "from an attribute" },
          { value: "from_name", label: "from its name" },
        ]}
        aria-label="Where the value comes from"
        data-testid={`${testId}-source`}
      />
      {source === "value" && (
        <TextInput
          value={typeof setter.value === "string" ? setter.value : ""}
          onChange={(e) => onChange({ attribute: setter.attribute, value: e.target.value })}
          placeholder="Value"
          aria-label="Value"
          data-testid={`${testId}-value`}
        />
      )}
      {source === "from" && (
        <ChoicePicker
          options={sideList(choices, "source", "attributes")}
          picked={typeof setter.from === "string" && setter.from ? [setter.from] : []}
          multiple={false}
          onPick={(picked) => onChange({ ...setter, from: picked[0] ?? "" })}
          labels={labels}
          disabled={!choices}
          inputId={fromId}
          testId={`${testId}-from`}
        />
      )}
      {source !== "value" && (
        <TextInput
          value={typeof setter.suffix === "string" ? setter.suffix : ""}
          onChange={(e) => {
            const { suffix: _dropped, ...rest } = setter;
            void _dropped;
            onChange(e.target.value ? { ...rest, suffix: e.target.value } : rest);
          }}
          placeholder="Suffix (optional)"
          aria-label="Suffix"
          data-testid={`${testId}-suffix`}
        />
      )}
      <Button variant="ghost" size="sm" onClick={onRemove} data-testid={`${testId}-remove`}>
        Remove setter
      </Button>
    </li>
  );
}

function SettersField({ value, onChange, choices, labels, testId }: Omit<FieldProps, "spec">) {
  const setters = Array.isArray(value) ? (value as Params[]) : [];
  return (
    <div className="rule-editor__group" data-testid={testId}>
      {setters.length > 0 && (
        <ol className="rule-editor__setters">
          {setters.map((setter, index) => (
            <SetterRow
              key={index}
              setter={setter}
              onChange={(next) => onChange(setters.map((s, i) => (i === index ? next : s)))}
              onRemove={() => onChange(setters.filter((_, i) => i !== index))}
              choices={choices}
              labels={labels}
              testId={`${testId}-${index}`}
            />
          ))}
        </ol>
      )}
      <Button
        variant="ghost"
        size="sm"
        onClick={() => onChange([...setters, { attribute: "", value: "" }])}
        data-testid={`${testId}-add`}
      >
        <Icon name="plus" size={12} /> Add a setter
      </Button>
    </div>
  );
}

/** One field of the params, by its spec. */
function ParamField({ spec, value, onChange, choices, labels, testId }: FieldProps) {
  const inputId = useId();
  let control;
  switch (spec.type) {
    case "entity":
    case "entities":
      control = (
        <ChoicePicker
          options={sideList(choices, spec.side, spec.of)}
          picked={spec.type === "entity" ? (typeof value === "string" ? [value] : []) : ids(value)}
          multiple={spec.type === "entities"}
          onPick={(picked) =>
            onChange(spec.type === "entity" ? picked[0] : picked.length ? picked : undefined)
          }
          labels={labels}
          disabled={!choices}
          inputId={inputId}
          testId={testId}
        />
      );
      break;
    case "choice":
      control = (
        <Select
          id={inputId}
          value={typeof value === "string" ? value : ""}
          onChange={(next) => onChange(next || undefined)}
          placeholder={spec.required ? "Pick one…" : "None"}
          data-testid={testId}
        >
          {!spec.required && <Select.Item value="">None</Select.Item>}
          {spec.options.map((option) => (
            <Select.Item key={option} value={option}>
              {option}
            </Select.Item>
          ))}
        </Select>
      );
      break;
    case "text":
      control = (
        <TextInput
          id={inputId}
          value={typeof value === "string" ? value : ""}
          onChange={(e) => onChange(e.target.value || undefined)}
          data-testid={testId}
        />
      );
      break;
    case "number":
      control = (
        <NumberInput
          id={inputId}
          min={1}
          step={1}
          value={typeof value === "number" ? value : ""}
          onChange={(e) => onChange(e.target.value ? Number(e.target.value) : undefined)}
          data-testid={testId}
        />
      );
      break;
    case "guard":
      return (
        <Field label={spec.label} hint="optional">
          <GuardField {...{ value, onChange, choices, labels, testId }} />
        </Field>
      );
    case "setters":
      return (
        <Field label={spec.label} hint="optional">
          <SettersField {...{ value, onChange, choices, labels, testId }} />
        </Field>
      );
    case "leg":
      return (
        <fieldset className="rule-editor__leg" data-testid={testId}>
          <legend>{spec.label}</legend>
          <FieldList
            fields={LEG_FIELDS}
            value={obj(value)}
            onChange={onChange}
            choices={choices}
            labels={labels}
            testId={testId}
          />
        </fieldset>
      );
  }
  return (
    <Field
      label={spec.label}
      htmlFor={inputId}
      required={spec.required}
      hint={"side" in spec ? `${spec.side} taxonomy` : spec.required ? undefined : "optional"}
    >
      {control}
    </Field>
  );
}

function FieldList({
  fields,
  value,
  onChange,
  choices,
  labels,
  testId,
}: {
  fields: FieldSpec[];
  value: Params;
  onChange: (value: Params) => void;
  choices: MappingChoices | undefined;
  labels?: Map<string, string>;
  testId: string;
}) {
  return (
    <>
      {fields.map((spec) => (
        <ParamField
          key={spec.key}
          spec={spec}
          value={value[spec.key]}
          onChange={(next) => {
            const { [spec.key]: _old, ...rest } = value;
            void _old;
            onChange(next === undefined ? rest : { ...rest, [spec.key]: next });
          }}
          choices={choices}
          labels={labels}
          testId={`${testId}-${spec.key}`}
        />
      ))}
    </>
  );
}

/** The fields an editor of this kind shows. */
export function fieldsOf(kind: EditedKind): FieldSpec[] {
  return kind === "settings" ? SETTINGS_FIELDS : RULE_FIELDS[kind];
}

/**
 * The editor for one mapping rule's params, by its kind, or for a mapping's
 * settings: one entry point, the kind's fields behind it (see `RULE_FIELDS`).
 * Each entity field picks from the side of the mapping the params name it on.
 * Used by the mapping page's Propose a change, and by review's Edit rule.
 */
export function RuleEditor({
  kind,
  value,
  onChange,
  choices,
  labels,
  "data-testid": testId = "rule-editor",
}: RuleEditorProps) {
  return (
    <div className="rule-editor stack-lg" data-testid={testId} data-kind={kind}>
      <FieldList
        fields={fieldsOf(kind)}
        value={value}
        onChange={onChange}
        choices={choices}
        labels={labels}
        testId={testId}
      />
    </div>
  );
}
