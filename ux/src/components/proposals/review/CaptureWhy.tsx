import { useEffect, useRef, useState } from "react";
import { Button, Field, FormCallout, SegmentedControl, TextInput } from "@tinkermonkey/heimdall-ui";
import { ApiError, isTimeout } from "@/api/client/interceptors";
import { useProposeReviewWhy } from "@/api/hooks/proposals";
import type { ChangeProposal, ProposedOperation } from "@/api/services/proposals";
import type { components } from "@/api/types";
import { ProposalLink } from "../ProposalLink";
import { ReviewClassPicker } from "./ReviewClassPicker";

type ClassResponse = components["schemas"]["ClassResponse"];
type ShouldBe = "class" | "new_entity" | "none";

const SHOULD_BE: { value: ShouldBe; label: string }[] = [
  { value: "class", label: "Another class" },
  { value: "new_entity", label: "A new entity" },
  { value: "none", label: "Nothing" },
];

export interface CaptureWhyProps {
  proposalId: string;
  operation: ProposedOperation;
  /** The classes it could have been: the taxonomy's classes that are not derived. */
  classes: ClassResponse[];
  /** The class it was proposed as: left out of the picker. */
  current?: ClassResponse;
  classesLoading?: boolean;
  classLabel: (id: string) => string;
  busy: boolean;
  onClose: () => void;
}

/** What the new proposal holds, in a line: its examples, or the draft test it makes. */
export function proposedWhyText(proposal: ChangeProposal): string {
  const test = proposal.operations.find((o) => o.kind === "litmus_test");
  if (test) {
    const question = typeof test.fields?.question === "string" ? test.fields.question : "";
    return `A draft test, "${question}", with this as its example.`;
  }
  const examples = proposal.operations.filter((o) => o.kind === "litmus_example").length;
  return `An example on ${examples} ${examples === 1 ? "test" : "tests"} between the classes.`;
}

function whyErrorMessage(error: unknown): string {
  if (isTimeout(error)) {
    return "The server is taking longer than expected. Check the proposals list before proposing it again.";
  }
  if (error instanceof ApiError) return error.detail;
  return error instanceof Error ? error.message : "The why couldn't be proposed.";
}

/**
 * WHY? (#1995): what an extracted element should have been (another class, a
 * new entity the taxonomy has no class for, or nothing) and one line on why. It
 * is proposed on the class's taxonomy as a litmus example on the tests between
 * the classes, or a draft test, for review. The element's own decision is
 * untouched.
 */
export function CaptureWhy({
  proposalId,
  operation,
  classes,
  current,
  classesLoading = false,
  classLabel,
  busy,
  onClose,
}: CaptureWhyProps) {
  const propose = useProposeReviewWhy();
  const [shouldBe, setShouldBe] = useState<ShouldBe>("class");
  const [classId, setClassId] = useState<string>();
  const [reason, setReason] = useState("");
  const [classError, setClassError] = useState<string>();
  const [reasonError, setReasonError] = useState<string>();
  const [serverError, setServerError] = useState<string>();
  const [proposed, setProposed] = useState<ChangeProposal>();
  const reasonRef = useRef<HTMLInputElement>(null);
  useEffect(() => {
    reasonRef.current?.focus();
  }, []);

  const submit = async () => {
    const missingClass =
      shouldBe === "class" && !classId ? "Pick the class it should have been." : undefined;
    const missingReason = reason.trim() ? undefined : "Write one line on why.";
    setClassError(missingClass);
    setReasonError(missingReason);
    if (missingClass || missingReason) return;
    try {
      const made = await propose.mutateAsync({
        id: proposalId,
        data: {
          operation_id: operation.id,
          should_be: shouldBe,
          class_id: shouldBe === "class" ? classId : undefined,
          reason: reason.trim(),
        },
      });
      setProposed(made);
    } catch (error) {
      setServerError(whyErrorMessage(error));
    }
  };

  if (proposed) {
    return (
      <div className="review-why" data-testid="review-why-done">
        <FormCallout variant="info" icon="check" data-testid="review-why-proposed">
          Proposed for review. {proposedWhyText(proposed)}{" "}
          <ProposalLink proposalId={proposed.id} data-testid="review-why-proposal">
            Open the proposal
          </ProposalLink>
        </FormCallout>
        <div className="review-chips">
          <Button variant="secondary" size="sm" onClick={onClose} data-testid="review-why-close">
            Done
          </Button>
        </div>
      </div>
    );
  }

  const disabled = busy || propose.isPending;
  return (
    <form
      id="review-why-form"
      className="review-why"
      aria-label="Why"
      onSubmit={(event) => {
        event.preventDefault();
        void submit();
      }}
      data-testid="review-why-form"
    >
      <span className="review-muted">
        It goes to review as a litmus example, or a draft test, for telling the classes apart. This
        element&apos;s decision stays as it is.
      </span>
      <Field label="It should have been" htmlFor="review-why-should-be">
        <SegmentedControl
          id="review-why-should-be"
          value={shouldBe}
          onChange={(value) => {
            setShouldBe(value as ShouldBe);
            setClassError(undefined);
            setServerError(undefined);
          }}
          options={SHOULD_BE}
          disabled={disabled}
          data-testid="review-why-should-be"
        />
      </Field>
      {shouldBe === "class" && (
        <div className="review-why__class">
          {classId && (
            <span className="review-why__picked" data-testid="review-why-class">
              {classLabel(classId)}
            </span>
          )}
          <ReviewClassPicker
            classes={classes}
            current={current}
            disabled={disabled}
            loading={classesLoading}
            inputId="review-why-class-search"
            label={classId ? "Another class instead" : "The class it should have been"}
            onPick={(id) => {
              setClassId(id);
              setClassError(undefined);
              setServerError(undefined);
            }}
            data-testid="review-why-class-picker"
          />
          {classError && (
            <span className="review-add__error" role="alert" data-testid="review-why-class-error">
              {classError}
            </span>
          )}
        </div>
      )}
      <Field label="Why, in one line" htmlFor="review-why-reason">
        <TextInput
          ref={reasonRef}
          id="review-why-reason"
          value={reason}
          maxLength={1000}
          error={!!reasonError}
          aria-describedby={reasonError ? "review-why-reason-error" : undefined}
          disabled={disabled}
          onChange={(event) => {
            setReason(event.target.value);
            setReasonError(undefined);
            setServerError(undefined);
          }}
          data-testid="review-why-reason"
        />
      </Field>
      {reasonError && (
        <span
          id="review-why-reason-error"
          className="review-add__error"
          role="alert"
          data-testid="review-why-reason-error"
        >
          {reasonError}
        </span>
      )}
      {serverError && (
        <FormCallout variant="error" icon="alert" data-testid="review-why-error">
          {serverError}
        </FormCallout>
      )}
      <div className="review-chips">
        <Button
          type="submit"
          variant="primary"
          size="sm"
          disabled={disabled}
          data-testid="review-why-propose"
        >
          {propose.isPending ? "Proposing…" : "Propose"}
        </Button>
        <Button
          variant="secondary"
          size="sm"
          disabled={propose.isPending}
          onClick={onClose}
          data-testid="review-why-cancel"
        >
          Cancel
        </Button>
      </div>
    </form>
  );
}
