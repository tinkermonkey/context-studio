import { useEffect, useState } from "react";
import { Button, Field, Modal, Select, TextArea, TextInput } from "@tinkermonkey/heimdall-ui";
import { ApiError } from "@/api/client/interceptors";
import { useCreateAdvocate, useUpdateAdvocate } from "@/api/hooks/advocates";
import { usePipelineConfigurations } from "@/api/hooks/pipeline/usePipelineConfigurations";
import type { Advocate, AdvocateUpdate } from "@/api/services/advocates";
import { advocatesCopy } from "./copy";

const copy = advocatesCopy.form;

/** The pipeline that runs advocates, and the implementation whose configurations they pick. */
export const ADVOCATE_REVIEW_TYPE = "advocate_review";
const ADVOCATE_REVIEW_IMPLEMENTATION = "default";
/** The Select's value for "no configuration_ref": the type's default configuration. */
const DEFAULT_CONFIGURATION = "__default__";

interface FieldErrors {
  name?: string;
  constituent?: string;
  perspective?: string;
}

interface AdvocateFormModalProps {
  isOpen: boolean;
  onClose: () => void;
  /** The advocate to edit; a new one is defined without it. */
  advocate?: Advocate;
  /** Called with the advocate as saved, and whether anything changed. */
  onSaved: (advocate: Advocate, changed: boolean) => void;
}

/**
 * Define an advocate, or edit one's persona: name, who it speaks for, its perspective, its
 * optional stated bar for oppose, and its configuration.
 */
export function AdvocateFormModal({ isOpen, onClose, advocate, onSaved }: AdvocateFormModalProps) {
  const createAdvocate = useCreateAdvocate();
  const updateAdvocate = useUpdateAdvocate();
  const { data: configurations } = usePipelineConfigurations(
    ADVOCATE_REVIEW_TYPE,
    ADVOCATE_REVIEW_IMPLEMENTATION,
  );
  const [name, setName] = useState("");
  const [constituent, setConstituent] = useState("");
  const [perspective, setPerspective] = useState("");
  const [statedBar, setStatedBar] = useState("");
  const [configuration, setConfiguration] = useState(DEFAULT_CONFIGURATION);
  const [errors, setErrors] = useState<FieldErrors>({});
  const [submitError, setSubmitError] = useState<string>();
  const editing = !!advocate;
  const pending = createAdvocate.isPending || updateAdvocate.isPending;

  useEffect(() => {
    if (!isOpen) return;
    setName(advocate?.name ?? "");
    setConstituent(advocate?.constituent ?? "");
    setPerspective(advocate?.perspective ?? "");
    setStatedBar(advocate?.stated_bar ?? "");
    setConfiguration(advocate?.configuration_ref ?? DEFAULT_CONFIGURATION);
    setErrors({});
    setSubmitError(undefined);
    // Reset only when the modal opens.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isOpen]);

  const validate = (): FieldErrors => {
    const next: FieldErrors = {};
    if (!name.trim()) next.name = copy.nameRequired;
    if (!constituent.trim()) next.constituent = copy.constituentRequired;
    if (!perspective.trim()) next.perspective = copy.perspectiveRequired;
    return next;
  };

  const configurationRef = configuration === DEFAULT_CONFIGURATION ? null : configuration;
  /** An empty stated bar is no bar: on an edit, it clears the advocate's. */
  const statedBarValue = statedBar.trim() || null;

  /** Only the fields that changed: an edit that changes nothing stores nothing. */
  const changes = (current: Advocate): AdvocateUpdate => {
    const update: AdvocateUpdate = {};
    if (name.trim() !== current.name) update.name = name.trim();
    if (constituent.trim() !== current.constituent) update.constituent = constituent.trim();
    if (perspective.trim() !== current.perspective) update.perspective = perspective.trim();
    if (statedBarValue !== (current.stated_bar ?? null)) update.stated_bar = statedBarValue;
    if (configurationRef !== (current.configuration_ref ?? null)) {
      update.configuration_ref = configurationRef;
    }
    return update;
  };

  const handleSubmit = async () => {
    const found = validate();
    setErrors(found);
    setSubmitError(undefined);
    if (Object.keys(found).length > 0) return;
    try {
      if (advocate) {
        const update = changes(advocate);
        if (Object.keys(update).length === 0) {
          onSaved(advocate, false);
          return;
        }
        const saved = await updateAdvocate.mutateAsync({ id: advocate.id, data: update });
        onSaved(saved, saved.version !== advocate.version);
      } else {
        const created = await createAdvocate.mutateAsync({
          name: name.trim(),
          constituent: constituent.trim(),
          perspective: perspective.trim(),
          stated_bar: statedBarValue,
          configuration_ref: configurationRef,
        });
        onSaved(created, true);
      }
    } catch (error) {
      if (error instanceof ApiError && error.status === 409 && /named/.test(error.detail)) {
        setErrors({ name: copy.duplicateName });
      } else {
        setSubmitError(error instanceof ApiError && error.detail ? error.detail : copy.failed);
      }
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={editing ? copy.editTitle : copy.createTitle}
      subtitle={editing ? copy.editSubtitle : copy.createSubtitle}
      data-testid="advocate-form-modal"
      footer={
        <div className="form-actions">
          <Button variant="ghost" onClick={onClose}>
            {copy.cancel}
          </Button>
          <Button
            variant="primary"
            onClick={handleSubmit}
            disabled={pending}
            aria-busy={pending}
            data-testid="advocate-submit-button"
          >
            {editing ? copy.save : copy.create}
          </Button>
        </div>
      }
    >
      <form
        className="stack-lg"
        noValidate
        onSubmit={(e) => {
          e.preventDefault();
          void handleSubmit();
        }}
      >
        <Field label={copy.nameLabel} htmlFor="advocate-name" required error={errors.name}>
          <TextInput
            id="advocate-name"
            value={name}
            placeholder={copy.namePlaceholder}
            onChange={(e) => {
              setName(e.target.value);
              setErrors((prev) => ({ ...prev, name: undefined }));
            }}
            onBlur={() => setErrors((prev) => ({ ...prev, name: validate().name }))}
            error={!!errors.name}
            aria-invalid={!!errors.name}
            data-testid="advocate-name-input"
          />
        </Field>
        <Field
          label={copy.constituentLabel}
          htmlFor="advocate-constituent"
          required
          error={errors.constituent}
        >
          <TextInput
            id="advocate-constituent"
            value={constituent}
            placeholder={copy.constituentPlaceholder}
            onChange={(e) => {
              setConstituent(e.target.value);
              setErrors((prev) => ({ ...prev, constituent: undefined }));
            }}
            onBlur={() => setErrors((prev) => ({ ...prev, constituent: validate().constituent }))}
            error={!!errors.constituent}
            aria-invalid={!!errors.constituent}
            data-testid="advocate-constituent-input"
          />
        </Field>
        <Field
          label={copy.perspectiveLabel}
          htmlFor="advocate-perspective"
          hint={copy.perspectiveHint}
          required
          error={errors.perspective}
        >
          <TextArea
            id="advocate-perspective"
            value={perspective}
            rows={10}
            mono
            onChange={(e) => {
              setPerspective(e.target.value);
              setErrors((prev) => ({ ...prev, perspective: undefined }));
            }}
            onBlur={() => setErrors((prev) => ({ ...prev, perspective: validate().perspective }))}
            error={!!errors.perspective}
            aria-invalid={!!errors.perspective}
            data-testid="advocate-perspective-input"
          />
        </Field>
        <Field label={copy.statedBarLabel} htmlFor="advocate-stated-bar" hint={copy.statedBarHint}>
          <TextArea
            id="advocate-stated-bar"
            value={statedBar}
            rows={4}
            mono
            placeholder={copy.statedBarPlaceholder}
            onChange={(e) => setStatedBar(e.target.value)}
            data-testid="advocate-stated-bar-input"
          />
        </Field>
        <Field
          label={copy.configurationLabel}
          htmlFor="advocate-configuration"
          hint={copy.configurationHint}
        >
          <Select
            id="advocate-configuration"
            value={configuration}
            onChange={setConfiguration}
            data-testid="advocate-configuration-select"
          >
            <Select.Item value={DEFAULT_CONFIGURATION}>{copy.configurationDefault}</Select.Item>
            {(configurations ?? []).map((c) => (
              <Select.Item
                key={c.config_ref}
                value={c.config_ref}
                description={c.model ?? undefined}
              >
                {c.name}
              </Select.Item>
            ))}
          </Select>
        </Field>
        {submitError && (
          <p className="form-error" role="alert" data-testid="advocate-form-error">
            {submitError}
          </p>
        )}
      </form>
    </Modal>
  );
}
