import { useState, type MouseEvent } from "react";
import { useNavigate } from "@tanstack/react-router";
import { Button, Field, FormCallout, TextArea, TextInput } from "@tinkermonkey/heimdall-ui";
import { ApiError } from "@/api/client/interceptors";
import { useFlagSchemaChange } from "@/api/hooks/proposals";
import type { SchemaChangeLink } from "./goldModel";

export interface SchemaChangeFlagProps {
  proposalId: string;
  taxonomyId: string;
  operationId: string;
  /** The flag the decision already links, if it has one. */
  link?: SchemaChangeLink;
  busy?: boolean;
}

/** The Claims page, with the flag's claim selected. */
export function claimHref(taxonomyId: string, claimId: string): string {
  const search = new URLSearchParams({ taxonomy: taxonomyId, selected: claimId });
  return `/app/claims?${search.toString()}`;
}

/** Names separated by commas or new lines, blanks dropped. */
export function namesOf(text: string): string[] {
  return text
    .split(/[,\n]/)
    .map((name) => name.trim())
    .filter(Boolean);
}

/**
 * SCHEMA NEEDS TO CHANGE (#2131): a review's finding that today's schema can't
 * type this element well. The decision stands (the element stays decided
 * under today's schema); the finding is a reviewer claim on the taxonomy,
 * linked from the decision and written into gold. A mistaken flag is closed by
 * judging its claim "not a defect" on the Claims page.
 */
export function SchemaChangeFlag({
  proposalId,
  taxonomyId,
  operationId,
  link,
  busy = false,
}: SchemaChangeFlagProps) {
  const navigate = useNavigate();
  const flag = useFlagSchemaChange();
  const [open, setOpen] = useState(false);
  const [text, setText] = useState(link?.text ?? "");
  const [affected, setAffected] = useState("");
  const [intendedClass, setIntendedClass] = useState(link?.intended_class ?? "");
  const [proposedChange, setProposedChange] = useState("");
  const [textError, setTextError] = useState<string>();
  const [serverError, setServerError] = useState<string>();

  const openClaim = (event: MouseEvent<HTMLAnchorElement>) => {
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.button !== 0) return;
    event.preventDefault();
    navigate({ to: "/app/claims", search: { taxonomy: taxonomyId, selected: link.claim_id } });
  };

  const submit = async () => {
    if (!text.trim()) {
      setTextError("Write what needs to change.");
      return;
    }
    try {
      await flag.mutateAsync({
        id: proposalId,
        operationId,
        data: {
          text: text.trim(),
          affected_ids: namesOf(affected),
          intended_class: intendedClass.trim() || null,
          proposed_change: proposedChange.trim() || null,
        },
      });
      setOpen(false);
    } catch (error) {
      setServerError(
        error instanceof ApiError
          ? error.detail
          : error instanceof Error
            ? error.message
            : "The schema change couldn't be recorded.",
      );
    }
  };

  const disabled = busy || flag.isPending;
  return (
    <div className="review-schema-change" data-testid="review-schema-change">
      {link && (
        <FormCallout variant="info" icon="info" data-testid="review-schema-change-flag">
          <span>
            <strong>Schema needs to change:</strong> {link.text}
            {link.intended_class && (
              <>
                {" "}
                Typed as <strong>{link.intended_class}</strong> once it does.
              </>
            )}{" "}
            <a
              className="entity-link"
              href={claimHref(taxonomyId, link.claim_id)}
              onClick={openClaim}
              data-testid="review-schema-change-claim"
            >
              Open its claim
            </a>
            . A mistaken flag is closed by judging the claim &quot;not a defect&quot;.
          </span>
        </FormCallout>
      )}
      {!open ? (
        <div className="review-chips">
          <Button
            variant="secondary"
            size="sm"
            disabled={disabled}
            aria-expanded={false}
            aria-controls="review-schema-change-form"
            onClick={() => setOpen(true)}
            data-testid="review-schema-change-open"
          >
            {link ? "Change the schema finding" : "Schema needs to change"}
          </Button>
        </div>
      ) : (
        <form
          id="review-schema-change-form"
          className="review-why"
          aria-label="Schema needs to change"
          onSubmit={(event) => {
            event.preventDefault();
            void submit();
          }}
          data-testid="review-schema-change-form"
        >
          <span className="review-muted">
            The decision stays as it is, under today&apos;s schema. This becomes a claim on the
            taxonomy, linked from the decision and written into gold.
          </span>
          <Field label="What needs to change" htmlFor="review-schema-change-text">
            <TextArea
              id="review-schema-change-text"
              value={text}
              rows={3}
              error={!!textError}
              aria-describedby={textError ? "review-schema-change-text-error" : undefined}
              disabled={disabled}
              onChange={(event) => {
                setText(event.target.value);
                setTextError(undefined);
                setServerError(undefined);
              }}
              data-testid="review-schema-change-text"
            />
          </Field>
          {textError && (
            <span
              id="review-schema-change-text-error"
              className="review-add__error"
              role="alert"
              data-testid="review-schema-change-text-error"
            >
              {textError}
            </span>
          )}
          <Field
            label="Typed as, once it changes (a class name)"
            htmlFor="review-schema-change-class"
          >
            <TextInput
              id="review-schema-change-class"
              value={intendedClass}
              disabled={disabled}
              onChange={(event) => setIntendedClass(event.target.value)}
              data-testid="review-schema-change-class"
            />
          </Field>
          <Field
            label="Classes, predicates or attributes it names (comma separated)"
            htmlFor="review-schema-change-affected"
          >
            <TextInput
              id="review-schema-change-affected"
              value={affected}
              disabled={disabled}
              onChange={(event) => setAffected(event.target.value)}
              data-testid="review-schema-change-affected"
            />
          </Field>
          <Field label="The change it suggests" htmlFor="review-schema-change-proposed">
            <TextInput
              id="review-schema-change-proposed"
              value={proposedChange}
              disabled={disabled}
              onChange={(event) => setProposedChange(event.target.value)}
              data-testid="review-schema-change-proposed"
            />
          </Field>
          {serverError && (
            <FormCallout variant="error" icon="alert" data-testid="review-schema-change-error">
              {serverError}
            </FormCallout>
          )}
          <div className="review-chips">
            <Button
              type="submit"
              variant="primary"
              size="sm"
              disabled={disabled}
              data-testid="review-schema-change-save"
            >
              {flag.isPending ? "Recording…" : "Record it"}
            </Button>
            <Button
              variant="secondary"
              size="sm"
              disabled={flag.isPending}
              onClick={() => setOpen(false)}
              data-testid="review-schema-change-cancel"
            >
              Cancel
            </Button>
          </div>
        </form>
      )}
    </div>
  );
}
