import type { ReactNode } from "react";
import type { ProposedOperation } from "@/api/services/proposals";
import { answerLabel, direction, litmusReading } from "../litmusOperation";
import type { OperationContext } from "../useOperationContext";

function Row({ label, field, children }: { label: string; field: string; children: ReactNode }) {
  return (
    <div className="review-diff__row" data-testid={`review-litmus-change-${field}`}>
      <dt className="review-diff__field">{label}</dt>
      <dd className="review-diff__values">{children}</dd>
    </div>
  );
}

/**
 * THE CHANGE for a litmus operation (#2009), read as what it is: a test by its
 * question, name and state; an attachment by its test's question and which way
 * a yes pushes ("toward Risk", "away from Assessment"); an example by its
 * test's question, its passage, the answer it expects and why.
 */
export function LitmusChange({
  operation,
  context,
}: {
  operation: ProposedOperation;
  context: OperationContext;
}) {
  const reading = litmusReading(operation, context);
  if (!reading) return null;
  const answer = answerLabel(reading.expected);
  const toward = direction(reading);
  return (
    <dl
      className="review-diff review-litmus-change"
      data-op={operation.op}
      data-testid="review-litmus-change"
    >
      {reading.question && (
        <Row label={reading.kind === "litmus_test" ? "Question" : "Test"} field="question">
          <span className="review-litmus__question">{reading.question}</span>
        </Row>
      )}
      {reading.identifier && (
        <Row label="Name" field="identifier">
          <span className="review-mono">{reading.identifier}</span>
        </Row>
      )}
      {reading.state && (
        <Row label="State" field="state">
          {reading.state}
        </Row>
      )}
      {toward && (
        <Row label="A yes pushes" field="direction">
          <span>
            <strong>{toward}</strong>
            {reading.entityKind && (
              <span className="review-muted">{` · ${reading.entityKind}`}</span>
            )}
          </span>
        </Row>
      )}
      {reading.snippet && (
        <Row label="Passage" field="snippet">
          <blockquote className="review-evidence review-evidence--plain">
            {reading.snippet}
          </blockquote>
        </Row>
      )}
      {answer && (
        <Row label="Expected answer" field="expected">
          <strong className="review-litmus-change__answer" data-answer={answer}>
            {answer}
          </strong>
        </Row>
      )}
      {reading.reason && (
        <Row label="Why" field="reason">
          {reading.reason}
        </Row>
      )}
      {reading.origin && (
        <Row label="From" field="origin">
          <span className="review-muted">{reading.origin}</span>
        </Row>
      )}
    </dl>
  );
}
