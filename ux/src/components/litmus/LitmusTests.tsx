import { useState } from "react";
import { Button, Chip, Panel } from "@tinkermonkey/heimdall-ui";
import { useLitmusTests, useMeasureLitmusTest, type LitmusTestOn } from "@/api/hooks/litmus";
import type { LitmusMeasurement, LitmusTestSummary } from "@/api/services/litmus";
import "./litmus.css";

interface LitmusTestsProps {
  /**
   * The entities whose tests to list, the page's own first: a class; an
   * individual, then its classes.
   */
  entityIds: Array<string | null | undefined>;
  /** The page's entity kind, for "a yes pulls toward this class". */
  kind: "class" | "individual";
}

const STATE_VARIANT = { kept: "emerald", draft: "neutral", retired: "rose" } as const;

function percent(value: number): string {
  return `${Math.round(value * 100)}%`;
}

/** "92% agreement on 12 examples", or "Not measured yet". */
export function agreementLabel(test: LitmusTestSummary): string {
  if (test.measured_agreement == null || test.measured_examples == null) return "Not measured yet";
  const examples = test.measured_examples === 1 ? "example" : "examples";
  return `${percent(test.measured_agreement)} agreement on ${test.measured_examples} ${examples}`;
}

/** What a yes to the test does for the entity it was listed under. */
function polarityLabel(entry: LitmusTestOn, ownId: string | undefined, kind: string): string {
  const attachment = entry.test.attachments.find((a) => a.entity_id === entry.entityId);
  if (!attachment) return "";
  const where =
    entry.entityId === ownId
      ? `this ${kind}`
      : `${attachment.title ?? attachment.entity_id} (its ${attachment.entity_kind})`;
  return attachment.polarity === "toward"
    ? `A yes points to ${where}`
    : `A yes points away from ${where}`;
}

function MeasurementResult({ measured }: { measured: LitmusMeasurement }) {
  const misses = measured.answers.filter((a) => !a.agrees);
  const rule = measured.keep_rule;
  const state = measured.test.state;
  return (
    <div
      className="litmus-test__result"
      role="status"
      data-testid={`litmus-result-${measured.test.id}`}
    >
      <span>
        Measured with {measured.decision_model}: {percent(measured.agreement)} on{" "}
        {measured.examples} examples, so it is {state}
        {state === "draft" &&
          ` (kept at ${percent(rule.min_agreement)} on at least ${rule.min_examples} examples)`}
        .
      </span>
      {misses.length > 0 && (
        <>
          <span>
            {misses.length} {misses.length === 1 ? "example" : "examples"} answered otherwise:
          </span>
          <ul className="litmus-test__misses" aria-label="Examples answered otherwise">
            {misses.map((a) => (
              <li key={a.example_id} data-testid={`litmus-miss-${a.example_id}`}>
                “{a.snippet}”: expected {a.expected_answer ? "yes" : "no"}, got{" "}
                {a.answer == null ? "no answer" : a.answer ? "yes" : "no"}
                {a.p_yes != null && ` (p yes ${a.p_yes.toFixed(2)})`}
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

function TestRow({ entry, ownId, kind }: { entry: LitmusTestOn; ownId?: string; kind: string }) {
  const { test } = entry;
  const measure = useMeasureLitmusTest();
  const [measured, setMeasured] = useState<LitmusMeasurement>();
  const noExamples = test.example_count === 0;

  const onMeasure = () => {
    setMeasured(undefined);
    measure.mutate({ testId: test.id }, { onSuccess: setMeasured });
  };

  return (
    <li className="litmus-test" data-testid={`litmus-test-${test.id}`}>
      <div className="litmus-test__head">
        <span className="litmus-test__question">{test.question}</span>
        <Button
          variant="secondary"
          size="sm"
          onClick={onMeasure}
          disabled={noExamples || measure.isPending}
          title={noExamples ? "This test has no examples to measure it against" : undefined}
          aria-label={`Measure “${test.question}” against its examples`}
          data-testid={`litmus-measure-${test.id}`}
        >
          {measure.isPending ? "Measuring…" : "Measure"}
        </Button>
      </div>
      <div className="litmus-test__meta">
        <Chip variant={STATE_VARIANT[test.state as keyof typeof STATE_VARIANT] ?? "neutral"}>
          {test.state}
        </Chip>
        <Chip form="id-tag">{test.identifier}</Chip>
        <span data-testid={`litmus-agreement-${test.id}`}>{agreementLabel(test)}</span>
        {test.measured_examples !== test.example_count && (
          <span data-testid={`litmus-example-count-${test.id}`}>
            · {test.example_count} {test.example_count === 1 ? "example" : "examples"}
            {test.measured_examples != null && " now"}
          </span>
        )}
      </div>
      <span className="litmus-test__polarity">{polarityLabel(entry, ownId, kind)}</span>
      {measure.isError && (
        <div
          className="litmus-test__result litmus-test__result--error"
          role="alert"
          data-testid={`litmus-error-${test.id}`}
        >
          Couldn't measure: {measure.error.message}
        </div>
      )}
      {measured && <MeasurementResult measured={measured} />}
    </li>
  );
}

/**
 * The litmus tests on a class or an individual (and on an individual's
 * classes): each test's question, state and measured agreement, with a
 * Measure action. Tests only advise; measuring retypes nothing. Renders
 * nothing while loading, on a failed lookup, or when no test sits there.
 */
export function LitmusTests({ entityIds, kind }: LitmusTestsProps) {
  const { data } = useLitmusTests(entityIds);
  if (!data || data.length === 0) return null;
  const ownId = entityIds[0] ?? undefined;
  return (
    <Panel
      title={`Litmus tests · ${data.length}`}
      subtitle="Yes/no questions that tell near neighbours apart. A test is kept once a decision model answers its examples reliably; tests only advise."
      noPadding
      data-testid="litmus-tests-panel"
    >
      <ul className="litmus-tests" aria-label="Litmus tests">
        {data.map((entry) => (
          <TestRow key={entry.test.id} entry={entry} ownId={ownId} kind={kind} />
        ))}
      </ul>
    </Panel>
  );
}
