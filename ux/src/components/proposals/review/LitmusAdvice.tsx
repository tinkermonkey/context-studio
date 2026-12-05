import type { components } from "@/api/types";
import { formatProbability } from "../proposalModel";

type Advice = components["schemas"]["LitmusAdviceResponse"];
type Answer = components["schemas"]["LitmusAnswerResponse"];

/** "yes", "no", or "no answer" when the decision model gave no probability. */
export function answerLabel(answer: Answer): string {
  if (answer.answer === true) return "yes";
  if (answer.answer === false) return "no";
  return "no answer";
}

/** "toward Risk · away from Assessment", or "" when the answer points nowhere. */
export function directionLabel(answer: Answer, classLabel: (id: string) => string): string {
  const parts = [
    ...(answer.toward?.length ? [`toward ${answer.toward.map(classLabel).join(", ")}`] : []),
    ...(answer.away?.length ? [`away from ${answer.away.map(classLabel).join(", ")}`] : []),
  ];
  return parts.join(" · ");
}

/**
 * The class the litmus tests suggest for an element, when it is not the class
 * it is shown with now (a reviewer who picked it has taken the advice).
 */
export function litmusSuggestion(
  advice: Advice | null | undefined,
  shownClassId: string | undefined,
): string | undefined {
  const suggested = advice?.suggested_class_id ?? undefined;
  return suggested && suggested !== shownClassId ? suggested : undefined;
}

/**
 * LITMUS TESTS in the review inspector (#1997): each kept test asked about an
 * extracted individual, its answer and probability, and which classes the
 * answer points toward or away from; then the class they suggest, if any. The
 * tests only advise: the suggestion is offered first under Or a better class
 * while the element awaits a decision, and nothing changes until the reviewer
 * picks it.
 */
export function LitmusAdvice({
  advice,
  shownClassId,
  classLabel,
}: {
  advice: Advice;
  /** The class the element is shown with now (as proposed, or as edited). */
  shownClassId: string | undefined;
  classLabel: (id: string) => string;
}) {
  if (advice.answers.length === 0) return null;
  const suggested = litmusSuggestion(advice, shownClassId);
  return (
    <section className="review-block" aria-label="Litmus tests" data-testid="review-litmus">
      <div className="review-block__head">
        <span className="review-eyebrow">{`LITMUS TESTS · ${advice.answers.length}`}</span>
        <span className="review-block__subtitle" data-testid="review-litmus-model">
          {advice.decision_model}
        </span>
      </div>
      <ul className="review-litmus" aria-label="Litmus test answers">
        {advice.answers.map((answer, i) => {
          const direction = directionLabel(answer, classLabel);
          return (
            <li
              key={answer.test_id}
              className="review-litmus__answer"
              data-answer={answerLabel(answer)}
              data-testid={`review-litmus-answer-${i + 1}`}
            >
              <span className="review-litmus__question">{answer.question}</span>
              <span className="review-litmus__verdict">
                <strong>{answerLabel(answer)}</strong>
                {answer.p_yes !== null && answer.p_yes !== undefined && (
                  <span className="review-mono"> p {formatProbability(answer.p_yes)}</span>
                )}
                {direction && <span className="review-muted">{` · ${direction}`}</span>}
              </span>
            </li>
          );
        })}
      </ul>
      {suggested ? (
        <p className="review-litmus__suggestion" data-testid="review-litmus-suggestion">
          The tests point to <strong>{classLabel(suggested)}</strong>.
        </p>
      ) : (
        <p className="review-muted" data-testid="review-litmus-no-suggestion">
          The tests point to no other class.
        </p>
      )}
    </section>
  );
}
