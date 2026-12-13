import type { FocusEvent, MouseEvent, ReactNode } from "react";
import { useDatasets } from "@/api/hooks/ontology/useDatasets";
import type { ProposedOperation } from "@/api/services/proposals";
import { useHoverOverlay } from "./HoverOverlay";
import { NearMatchCard } from "./NearMatchCard";
import { ProposalLink } from "./ProposalLink";
import { formatAgo } from "./proposalModel";
import {
  CREATE_NEW,
  matchText,
  nearMatchesOf,
  similarityLabel,
  type NearMatch,
  type NearMatchChoice as Choice,
} from "./sourceModel";
import "./proposals.css";

interface NearMatchChoiceProps {
  operation: ProposedOperation;
  /** The proposal's taxonomy and dataset, to name the dataset in the question. */
  taxonomyId: string;
  datasetId?: string | null;
  choice: Choice;
  onChoose: (choice: Choice) => void;
  disabled?: boolean;
  /** A selector for the panel a match's card opens beside (default: the choice itself). */
  cardBeside?: string;
}

/**
 * How a near match matched: its similarity when extraction offered it; how the
 * duplicate finder matched it, when it found it since.
 */
function matchDetail(match: NearMatch): string | undefined {
  const parts = [similarityLabel(match)];
  if (match.found && !(match.found.offered && match.found.matched_by === "similarity")) {
    parts.push(
      match.found.offered ? matchText(match.found) : `found since: ${matchText(match.found)}`,
    );
  }
  if (!match.title) parts.push(match.entity_id);
  const text = parts.filter(Boolean).join(" · ");
  return text || undefined;
}

/** Where a near match found since came from: when it landed, from which proposal. */
function origin(match: NearMatch): ReactNode {
  const found = match.found;
  if (!found?.created_at || found.offered) return undefined;
  return (
    <span
      className="op-near-match__origin"
      data-testid={`operation-near-match-origin-${match.entity_id}`}
    >
      landed {formatAgo(found.created_at)}
      {found.proposal_id && (
        <>
          {" from proposal "}
          <ProposalLink proposalId={found.proposal_id}>
            {found.proposal_title ?? found.proposal_id.slice(0, 8)}
          </ProposalLink>
        </>
      )}
    </span>
  );
}

/**
 * "Already in dataset …?": each existing individual the create may be, as
 * extraction offered it (with its similarity) or as found since it was
 * proposed (how it matched, and where it came from), or creating a new one.
 * Choosing an existing individual applies the create as that individual. One
 * workflow for every possible duplicate (#2135).
 */
export function NearMatchChoice({
  operation,
  taxonomyId,
  datasetId,
  choice,
  onChoose,
  disabled = false,
  cardBeside = ".op-near-match",
}: NearMatchChoiceProps) {
  const { data: datasets } = useDatasets(taxonomyId);
  const dataset = datasets?.find((d) => d.id === datasetId);
  const name = `near-match-${operation.id}`;
  const title = typeof operation.fields?.title === "string" ? operation.fields.title : "this one";
  const options = [
    ...nearMatchesOf(operation).map((match) => ({
      match,
      value: match.entity_id,
      label: match.title ?? "No longer exists",
      detail: matchDetail(match),
      origin: origin(match),
      gone: !match.title,
    })),
    {
      value: CREATE_NEW,
      label: `Create new: ${title}`,
      match: undefined,
      detail: "a new individual",
      origin: undefined,
      gone: false,
    },
  ];
  // Hovering or focusing a match opens its card (#2135): what it is, so nobody has to guess.
  const overlay = useHoverOverlay(cardBeside, { lingerMs: 150, width: 320 });
  const cardId = (entityId: string) => `${name}-card-${entityId}`;
  const showCard =
    (match: NonNullable<(typeof options)[number]["match"]>) =>
    (event: MouseEvent<HTMLElement> | FocusEvent<HTMLElement>) =>
      overlay.show(
        cardId(match.entity_id),
        <NearMatchCard match={match} />,
        event.currentTarget,
        "near-match-card",
      );
  return (
    <fieldset className="op-near-match" data-testid="operation-near-match">
      <legend className="op-near-match__legend">
        Already in {dataset ? `dataset ${dataset.identifier}` : "the dataset"}?
      </legend>
      {options.map((option) => {
        const id = `${name}-${option.value}`;
        const checked = choice === option.value;
        return (
          <label
            key={option.value}
            htmlFor={id}
            {...(option.match && {
              onMouseEnter: showCard(option.match),
              onFocus: showCard(option.match),
              onMouseLeave: () => overlay.hide(cardId(option.value)),
              onBlur: () => overlay.hide(cardId(option.value)),
            })}
            className={["op-near-match__option", checked && "op-near-match__option--chosen"]
              .filter(Boolean)
              .join(" ")}
            data-testid={`operation-near-match-option-${option.value}`}
          >
            <input
              id={id}
              type="radio"
              name={name}
              value={option.value}
              checked={checked}
              disabled={disabled || option.gone}
              onChange={() => onChoose(option.value)}
              className="op-near-match__radio"
              aria-labelledby={`${id}-label`}
              aria-describedby={
                [
                  option.detail && `${id}-detail`,
                  overlay.openId === cardId(option.value) && cardId(option.value),
                ]
                  .filter(Boolean)
                  .join(" ") || undefined
              }
            />
            <span id={`${id}-label`} className="op-near-match__label">
              {option.label}
            </span>
            {option.detail && (
              <span id={`${id}-detail`} className="op-near-match__detail">
                {option.detail}
              </span>
            )}
            {option.origin}
          </label>
        );
      })}
      {overlay.overlay}
      <p className="op-near-match__note">
        Choosing an existing individual drops this create: relationships that name it point to the
        existing one instead, and the passage is added to its sources.
      </p>
    </fieldset>
  );
}
