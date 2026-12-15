"""
Find-then-type individual extraction: the orchestrator.

The same pipeline as IndividualExtractionOrchestrator (same inputs, same
result, same proposal), with pass 1 done differently:

1. **Find**: each chunk is read once for what it mentions, typing nothing.
2. **Type**: the mentions are merged over the whole source by their label key
   (labels.LabelKeys, the rule the triples are merged by), and each distinct
   one is typed once, against every class of the ontology with the opening of
   its definition: one class, or none when it is not something to record. An
   individual so has one class however many chunks mention it. A name with a
   corporate suffix is typed apart from the same name without one ("Acme LLC",
   "Acme"): the merge makes them one individual when they get the same class.
   Typing calls run side by side; they share one system prompt, which a
   provider can cache.
3. **Relate**: pass 2, per chunk, between the individuals typed in it. With
   the configuration's ``carry_individuals`` setting (a whole number, off
   unless the configuration sets it), each chunk's relate call also lists up to that many individuals
   typed in earlier chunks and not in this one, the nearest chunk's first, so
   a relationship the chunk states with an individual named only in an
   earlier chunk can be proposed (#1572). Measured on single_call, whose
   configuration sets 50 (#2192): see
   documentation/extraction/experiments/2026-12-14-carry-individuals.md.

The result is the triples the two-pass shape gives: a typing triple for each
chunk an individual is mentioned in, and the relationship triples, recognized
against the graph and merged over the source (chunk_merge.py).

Failures keep the rules of the two-pass shape. Nothing that failed reads as
"found nothing":

- a chunk whose find failed is a failed chunk;
- a mention that could not be typed is left out, and the chunk it was typed in
  is a failed chunk whose failure_reason says how many of its mentions could
  not be typed;
- a chunk whose relationships could not be read keeps its individuals and is a
  failed chunk whose failure_reason says so;
- the run fails when every chunk's find failed or every typing call failed,
  and at once when the provider refuses the model's requests while finding or
  typing (every later call would fail the same way). A refusal while relating
  costs the relationships of that chunk and the later ones, not what was typed.
  A run so completes even when every chunk is a failed chunk for its
  relationships: it keeps the individuals;
- a pasted text has no part to carry on with: any of these fails its run.

A run with failed chunks proposes what it has as a partial proposal, which
supersedes no other proposal of the source. Progress is counted in chunks, as
for the two-pass shape: a chunk is done when its relationships are read, so
the count stays at 0 while mentions are found and typed. What the run is doing
meanwhile is its stage, reported with the chunk count in one write: the stage's
key (one of STAGE_PROMPTS) with how far through it the run is, in chunks
searched while finding (a chunk whose find failed counts: it was searched),
distinct mentions typed while typing, and chunks whose relationships are read
while relating. A progress write that fails is logged and never fails the run.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any

from domain.extraction.chunking import Chunk
from domain.extraction.entities import Mention
from domain.extraction.attribute_values import AttributeTarget
from domain.extraction.find_then_type import mention_context, passage_of, typing_triple
from domain.extraction.prompts import (
    DERIVE_RELATIONSHIPS,
    FIND_MENTIONS,
    FIND_THEN_TYPE_STAGES,
    TYPE_MENTION,
)
from domain.extraction.triples import is_typing_triple
from domain.pipelines.entities import StageProgress
from domain.pipelines.exceptions import PipelineExecutionError
from domain.pipelines.individual_extraction.chunk_merge import merge_chunk_triples
from domain.pipelines.individual_extraction.labels import LabelKeys, has_corporate_suffix
from domain.pipelines.individual_extraction.orchestrator import (
    IndividualExtractionOrchestrator,
    IndividualExtractionState,
    _failure,
    _reason_is_for_caller,
    _spent,
)

_logger = logging.getLogger(__name__)

# Typing calls in flight at once
_TYPING_CONCURRENCY = 6

# The configuration setting naming how many individuals of earlier chunks
# each chunk's relate call also lists (#1572)
CARRY_SETTING = "carry_individuals"

# Metadata a run on a source has and a run on a pasted text does not
_CHUNKED_ONLY = ("chunks", "source_id", "pages")


@dataclass
class _Candidate:
    """A distinct mention of the source: every place it was found, and its typing."""

    # (index of the chunk among the run's chunks, the mention found there)
    found: list[tuple[int, Mention]] = field(default_factory=list)
    # The typing call's result; None when the call was never made
    typing: Any = None

    @property
    def typed_in(self) -> tuple[int, Mention]:
        """The place it is typed in: the first with a placed passage, else the first."""
        return next((place for place in self.found if place[1].start is not None), self.found[0])


@dataclass
class _ChunkFailure:
    """Why a chunk is a failed chunk, in the shape `_reason_is_for_caller` reads."""

    failure_reason: str
    incomplete_response: bool = False
    provider_failed: bool = False
    provider_refused: bool = False


class FindThenTypeOrchestrator(IndividualExtractionOrchestrator):
    """
    Individual extraction that finds a text's mentions first and types each
    one on its own against the ontology's whole class catalog.

    Execution, for a source (see the module docstring for the failure rules):
    - Find the mentions of each chunk in turn; a cancelled run stops before
      its next chunk
    - Type each distinct mention once, calls side by side
    - Relate the typed individuals of each chunk in turn, reporting progress
    - Each of the three is reported as the run's stage, with how far through
      it the run is
    - Recognize the triples' individuals and merge the triples over the text
    """

    STAGE_PROMPTS = FIND_THEN_TYPE_STAGES

    async def _extract_text(
        self, state: IndividualExtractionState
    ) -> tuple[list[dict[str, Any]], list[str], dict[str, Any]]:
        """
        Extract a pasted text as one chunk; a failure of any part fails the run.

        Raises:
            ExtractionFailedError: If a part of the extraction failed because
                an LLM response stayed incomplete or the provider did not answer
            PipelineExecutionError: If it failed for another reason
        """
        whole = Chunk(index=0, start=0, end=len(state.source_text))
        triples, warnings, metadata, failures, spent = await self._find_type_relate(
            state, [whole], [], report=False
        )
        if failures:
            failure = failures[0][1]
            raise _failure(
                [failure], f"Extraction failed: {failure.failure_reason}", state.model, spent
            )
        return triples, warnings, {k: v for k, v in metadata.items() if k not in _CHUNKED_ONLY}

    async def _extract_by_chunk(
        self, state: IndividualExtractionState, chunks: list[Chunk], page_starts: list[int]
    ) -> tuple[list[dict[str, Any]], list[str], dict[str, Any], str | None]:
        """
        Find, type and relate over a source's chunks, then merge the triples.

        Returns:
            (merged triples, warnings, metadata, a sentence saying which chunks
            failed or None when none did)

        Raises:
            ExtractionFailedError: If every chunk's find or every typing call
                failed because an LLM response stayed incomplete or the
                provider did not answer, or the provider refused the model's
                requests while finding or typing
            PipelineExecutionError: If they failed for another reason, or
                recognizing the individuals failed
        """
        triples, warnings, metadata, failures, _ = await self._find_type_relate(
            state, chunks, page_starts, report=True
        )
        unread = _failed_chunks_note(failures, len(chunks), state.run_id) if failures else None
        return triples, warnings, metadata, unread

    async def _find_type_relate(
        self,
        state: IndividualExtractionState,
        chunks: list[Chunk],
        page_starts: list[int],
        report: bool,
    ) -> tuple[
        list[dict[str, Any]],
        list[str],
        dict[str, Any],
        list[tuple[Chunk, _ChunkFailure]],
        list[Any],
    ]:
        """
        The whole flow over the given chunks: their typed individuals
        (_individuals), then their relationships, recognized and merged
        (_relate_and_merge). ``report`` is False for a pasted text, which is
        one chunk: no progress or stage is reported, and no message speaks of
        chunks.

        Returns:
            (merged triples, warnings, metadata, the failed chunks with why,
            every call's result for what the run cost)
        """
        texts = [state.source_text[chunk.start : chunk.end] for chunk in chunks]
        spent: list[Any] = []  # every call's result: what the run cost
        warnings: list[str] = []
        # Per chunk, why it is a failed chunk: (reason, the result that failed)
        problems: list[list[tuple[str, Any]]] = [[] for _ in chunks]
        chunk_triples, counts = await self._individuals(
            state, chunks, texts, report, spent, warnings, problems
        )
        triples, warnings, metadata, failures, spent = await self._relate_and_merge(
            state,
            chunks,
            page_starts,
            texts,
            chunk_triples,
            counts,
            report,
            spent,
            warnings,
            problems,
        )
        self._fill_attributes(state, triples, warnings, metadata, spent)
        return triples, warnings, metadata, failures, spent

    def _fill_attributes(
        self,
        state: IndividualExtractionState,
        triples: list[dict[str, Any]],
        warnings: list[str],
        metadata: dict[str, Any],
        spent: list[Any],
    ) -> None:
        """
        Set the attribute values the text states for each typed individual
        whose class has attributes (the fill_attributes stage, #2071), as
        ``attribute_values`` on its typing triple. The configuration's
        ``fill_attributes`` setting may name another model, effort and
        max_tokens, or turn the stage off with ``enabled: false``. A batch
        that could not be read leaves its individuals without values (a
        warning says so); it never fails the run.
        """
        setting = self._config.get("fill_attributes")
        setting = setting if isinstance(setting, dict) else {}
        if setting.get("enabled") is False:
            return
        targets: list[AttributeTarget] = []
        typings: list[dict[str, Any]] = []
        for triple in triples:
            subject, obj = triple.get("subject") or {}, triple.get("object") or {}
            if subject.get("kind") != "individual" or not is_typing_triple(triple):
                continue
            class_ref = obj.get("label") or obj.get("id")
            title = str(subject.get("label") or "").strip()
            passage = passage_of(triple, state.source_text)
            if title and passage and isinstance(class_ref, str) and class_ref:
                targets.append(AttributeTarget(title, class_ref, passage))
                typings.append(triple)
        if not targets:
            return
        try:
            result = self._extraction_service.fill_attributes(
                targets,
                state.ontology_id,
                setting.get("model") or state.model,
                state.temperature,
                max_tokens=setting.get("max_tokens"),
                effort=setting.get("effort"),
            )
        except Exception:
            _logger.exception("Reading attribute values failed for run %s", state.run_id)
            warnings.append("Attribute values could not be read; the individuals carry none.")
            return
        for index, values in result.values.items():
            typings[index]["attribute_values"] = values
        warnings.extend(result.warnings)
        if result.metadata.get("asked"):
            spent.append(result)
            metadata.update(_spent(state.model, spent))
            metadata["attribute_values"] = result.metadata

    async def _individuals(
        self,
        state: IndividualExtractionState,
        chunks: list[Chunk],
        texts: list[str],
        report: bool,
        spent: list[Any],
        warnings: list[str],
        problems: list[list[tuple[str, Any]]],
    ) -> tuple[list[list[dict[str, Any]]], dict[str, Any]]:
        """
        Find the chunks' mentions and type each distinct one once. Every call
        made is added to ``spent``, its warnings to ``warnings``, and why a
        chunk is a failed chunk to its entry of ``problems``.

        Returns:
            (each chunk's typing triples: one per place a typed mention was
            found in it; what the run's metadata says of them: ``mentions``)

        Raises:
            ExtractionFailedError, PipelineExecutionError: As _extract_by_chunk
        """
        service = self._extraction_service
        total = len(chunks)

        def where(index: int) -> str:
            return f"Chunk {index + 1} of {total}: " if report else ""

        if report:
            self._report_progress(0, total, StageProgress(FIND_MENTIONS, 0, total))

        # 1. Find
        found: list[list[Mention]] = []
        for index, text in enumerate(texts):
            await asyncio.sleep(0)  # a cancelled run stops here
            result = service.find_mentions(
                text=text,
                ontology_id=state.ontology_id,
                model=state.model,
                temperature=state.temperature,
                stage_prompts=self._stage_prompts,
                max_tokens=state.max_tokens,
            )
            spent.append(result)
            if result.failure_reason and result.provider_refused:
                raise _failure(
                    [result],
                    (
                        f"Extraction stopped at chunk {index + 1} of {total}, because every"
                        f" later call would fail the same way: {result.failure_reason}"
                        if report
                        else f"Extraction failed: {result.failure_reason}"
                    ),
                    state.model,
                    spent,
                )
            if result.failure_reason:
                problems[index].append((result.failure_reason, result))
            warnings.extend(where(index) + w for w in result.warnings)
            found.append(result.mentions)
            if report:
                self._report_progress(0, total, StageProgress(FIND_MENTIONS, index + 1, total))
        if all(problems):
            raise _failure(
                [failed for chunk in problems for _, failed in chunk],
                (
                    f"Extraction failed for every chunk ({total}): {problems[0][0][0]}"
                    if report
                    else f"Extraction failed: {problems[0][0][0]}"
                ),
                state.model,
                spent,
            )

        # 2. Type each distinct mention once
        candidates = _candidates(found)
        try:
            await self._type(state, texts, candidates, spent, report)
        except Exception as exc:
            raise PipelineExecutionError(
                "Typing what the text mentions failed", llm_metadata=_spent(state.model, spent)
            ) from exc
        asked = [c for c in candidates if c.typing is not None]
        untyped = [c for c in asked if c.typing.failure_reason]
        refused = next((c for c in untyped if c.typing.provider_refused), None)
        if refused is not None:
            raise _failure(
                [refused.typing],
                f"Extraction stopped while typing what the text mentions ({len(asked)} of"
                f" {len(candidates)} asked), because every later call would fail the same"
                f" way: {refused.typing.failure_reason}",
                state.model,
                spent,
            )
        if asked and len(untyped) == len(asked):
            raise _failure(
                [c.typing for c in untyped],
                f"Typing failed for every one of the {len(asked)} mentions:"
                f" {untyped[0].typing.failure_reason}",
                state.model,
                spent,
            )
        for index in range(total):
            here = [c for c in untyped if c.typed_in[0] == index]
            if here:
                of = sum(1 for c in candidates if c.typed_in[0] == index)
                problems[index].append(
                    (
                        f"{len(here)} of its {of} mentions could not be typed"
                        f" ({here[0].typed_in[1].name}): {here[0].typing.failure_reason}",
                        here[0].typing,
                    )
                )

        # The typing triples of each chunk: one per place a typed mention was found
        chunk_triples: list[list[dict[str, Any]]] = [[] for _ in chunks]
        for candidate in candidates:
            typing = candidate.typing
            if typing is None or typing.failure_reason or not typing.class_ref:
                continue
            for index, mention in candidate.found:
                chunk_triples[index].append(
                    typing_triple(mention, typing.class_ref, typing.confidence)
                )
        counts = {
            "mentions": {
                "found": sum(len(mentions) for mentions in found),
                "distinct": len(candidates),
                "typed": sum(1 for c in asked if c.typing.class_ref),
                "not_recorded": sum(
                    1 for c in asked if not c.typing.failure_reason and not c.typing.class_ref
                ),
                "untyped": len(untyped),
            }
        }
        return chunk_triples, counts

    async def _relate_and_merge(
        self,
        state: IndividualExtractionState,
        chunks: list[Chunk],
        page_starts: list[int],
        texts: list[str],
        chunk_triples: list[list[dict[str, Any]]],
        counts: dict[str, Any],
        report: bool,
        spent: list[Any],
        warnings: list[str],
        problems: list[list[tuple[str, Any]]],
    ) -> tuple[
        list[dict[str, Any]],
        list[str],
        dict[str, Any],
        list[tuple[Chunk, _ChunkFailure]],
        list[Any],
    ]:
        """
        Relate the typed individuals of each chunk in turn (the
        derive_relationships stage, with the predicates each subject class
        allows), with those of earlier chunks the ``carry_individuals``
        setting carries (_carried), then recognize every triple's individuals and merge the
        triples over the text. ``counts`` goes into the run's metadata as
        the individuals' step gives it.

        Returns:
            As _find_type_relate
        """
        service = self._extraction_service
        total = len(chunks)

        def where(index: int) -> str:
            return f"Chunk {index + 1} of {total}: " if report else ""

        # 3. Relate, per chunk
        if report:
            self._report_progress(0, total, StageProgress(DERIVE_RELATIONSHIPS, 0, total))
        refusal: str | None = None
        carry = self._carry_limit()
        for index, text in enumerate(texts):
            await asyncio.sleep(0)  # a cancelled run stops here
            listed = chunk_triples[index] + _carried(chunk_triples, index, carry)
            if not _has_relationships_to_read(listed):
                pass
            elif refusal is None:
                result = service.relate(
                    text=text,
                    typing_triples=listed,
                    ontology_id=state.ontology_id,
                    model=state.model,
                    temperature=state.temperature,
                    stage_prompts=self._stage_prompts,
                    max_tokens=self._relate_max_tokens(state),
                )
                spent.append(result)
                warnings.extend(where(index) + w for w in result.warnings)
                if result.failure_reason:
                    problems[index].append(
                        (f"Its relationships could not be read: {result.failure_reason}", result)
                    )
                    if result.provider_refused:
                        refusal = result.failure_reason
                else:
                    chunk_triples[index] = chunk_triples[index] + result.triples
            else:
                # Every later call would fail the same way: none is made
                problems[index].append(
                    (
                        f"Its relationships could not be read: {refusal}",
                        _ChunkFailure(refusal, provider_failed=True, provider_refused=True),
                    )
                )
            if report:
                done = index + 1
                self._report_progress(done, total, StageProgress(DERIVE_RELATIONSHIPS, done, total))

        # Recognition reads the graph: once, over every chunk's triples
        every_triple = [triple for triples in chunk_triples for triple in triples]
        try:
            recognized = service.recognize(
                every_triple, state.ontology_id, state.input_data.get("dataset_id")
            )
        except Exception as exc:
            raise PipelineExecutionError(
                "Recognizing the extracted individuals failed",
                llm_metadata=_spent(state.model, spent),
            ) from exc
        position = 0
        merged_input: list[tuple[Chunk, list[dict[str, Any]]]] = []
        for chunk, triples in zip(chunks, chunk_triples):
            merged_input.append((chunk, recognized[position : position + len(triples)]))
            position += len(triples)

        failures = [
            (chunk, _chunk_failure(problem)) for chunk, problem in zip(chunks, problems) if problem
        ]
        reasons = {chunk.index: failure.failure_reason for chunk, failure in failures}
        metadata = {
            **_spent(state.model, spent),
            "source_id": state.input_data.get("source_id"),
            "pages": state.input_data.get("pages"),
            **counts,
            **({CARRY_SETTING: carry} if carry else {}),
            "chunks": [
                {
                    "index": chunk.index,
                    "start": chunk.start,
                    "end": chunk.end,
                    "page_first": chunk.page_first,
                    "page_last": chunk.page_last,
                    "heading": chunk.heading,
                    "triples": len(triples),
                    "failure_reason": reasons.get(chunk.index),
                }
                for chunk, triples in merged_input
            ],
        }
        return (
            merge_chunk_triples(merged_input, page_starts),
            warnings,
            metadata,
            failures,
            spent,
        )

    def _relate_max_tokens(self, state: IndividualExtractionState) -> int | None:
        """The most output tokens a relate call may produce: the run's limit."""
        return state.max_tokens

    def _carry_limit(self) -> int:
        """
        The configuration's ``carry_individuals``: how many individuals typed
        in earlier chunks each chunk's relate call also lists. 0 (off) unless
        it is a positive whole number.
        """
        value = self._config.get(CARRY_SETTING)
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            return 0
        return value

    async def _type(
        self,
        state: IndividualExtractionState,
        texts: list[str],
        candidates: list[_Candidate],
        spent: list[Any],
        report: bool,
    ) -> None:
        """
        Type every candidate, _TYPING_CONCURRENCY calls at a time, each on a
        worker thread (the call reads nothing but its arguments). With
        ``report``, the stage says how many of the candidates' calls have
        returned, after each one; no chunk is done meanwhile. A call cut short
        by the run's cancellation reports nothing.

        The first call is made alone: it is the one that writes the catalog to
        a provider's cache, which the others then read. Once a call is refused
        as every later one would be, no further call is made: those candidates
        keep ``typing`` None. Every call that was made is added to ``spent``.
        """
        if not candidates:
            return
        prompt = self._extraction_service.typing_prompt(state.ontology_id, self._stage_prompts)
        gate = asyncio.Semaphore(_TYPING_CONCURRENCY)
        stopped = False
        returned = 0  # typing calls that have come back

        def report_typed() -> None:
            if report:
                stage = StageProgress(TYPE_MENTION, returned, len(candidates))
                self._report_progress(0, len(texts), stage)

        report_typed()

        async def type_one(candidate: _Candidate) -> None:
            nonlocal stopped, returned
            index, mention = candidate.typed_in
            async with gate:
                if stopped:
                    return
                candidate.typing = await asyncio.to_thread(
                    self._extraction_service.type_mention,
                    prompt,
                    mention_context(texts[index], mention),
                    mention,
                    state.model,
                    state.temperature,
                    state.max_tokens,
                )
                spent.append(candidate.typing)
                returned += 1
                report_typed()
                if candidate.typing.failure_reason and candidate.typing.provider_refused:
                    stopped = True

        await type_one(candidates[0])
        tasks = [asyncio.ensure_future(type_one(candidate)) for candidate in candidates[1:]]
        try:
            await asyncio.gather(*tasks)
        except BaseException:
            # A call that raised, or a cancelled run: the calls not yet made are not made
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            raise


def _candidates(found: list[list[Mention]]) -> list[_Candidate]:
    """
    The distinct mentions of a source, in order of first appearance: mentions
    whose names share a label key are one, whatever their kind, since that is
    how their triples will be merged.

    A name with a corporate suffix is kept apart from the same name without
    one: whether "Wikimedia Enterprise LLC" (a business) and "Wikimedia
    Enterprise" (a product) are one individual depends on the classes they are
    typed with, which the merge of their triples decides (LabelKeys' ``typed``).
    """
    keys = LabelKeys(mention.name for mentions in found for mention in mentions)
    candidates: dict[tuple[str, bool], _Candidate] = {}
    for index, mentions in enumerate(found):
        for mention in mentions:
            key = (keys.key(mention.name), has_corporate_suffix(mention.name))
            candidates.setdefault(key, _Candidate()).found.append((index, mention))
    return list(candidates.values())


def _carried(
    chunk_triples: list[list[dict[str, Any]]], index: int, limit: int
) -> list[dict[str, Any]]:
    """
    The typing triples a chunk's relate call carries from earlier chunks: of
    individuals typed in a chunk before ``index`` and not in it, one per label
    (case aside), the nearest chunk's first and each chunk's in the order
    typed, at most ``limit``. Each is carried without its passage, which is
    in another chunk's text. A chunk with no individual of its own carries
    none: every relationship it could state would have neither end in it.
    """

    def label(triple: dict[str, Any]) -> str:
        return str(triple["subject"]["label"]).strip().lower()

    seen = {label(t) for t in chunk_triples[index] if is_typing_triple(t)}
    if limit < 1 or not seen:
        return []
    carried: list[dict[str, Any]] = []
    for earlier in reversed(chunk_triples[:index]):
        for triple in earlier:
            if not is_typing_triple(triple) or label(triple) in seen:
                continue
            seen.add(label(triple))
            carried.append({**triple, "provenance": {"quote": None, "start": None, "end": None}})
            if len(carried) == limit:
                return carried
    return carried


def _has_relationships_to_read(typing_triples: list[dict[str, Any]]) -> bool:
    """Whether a chunk's typed individuals are two or more: relate asks nothing for fewer."""
    return len({triple["subject"]["label"] for triple in typing_triples}) > 1


def _chunk_failure(problems: list[tuple[str, Any]]) -> _ChunkFailure:
    """
    A failed chunk's reason, from everything that failed in it. It is written
    for the run's caller only when every part's reason was.
    """
    told = all(_reason_is_for_caller(failed) for _, failed in problems)
    return _ChunkFailure(
        failure_reason="; ".join(reason for reason, _ in problems),
        incomplete_response=told,
    )


def _failed_chunks_note(
    failures: list[tuple[Chunk, _ChunkFailure]], total: int, run_id: str
) -> str:
    """
    A sentence saying which chunks have a part that failed, so what they hold,
    or part of it, is missing. It leads the run's warnings and goes into its
    proposal, so it gives the first failure's reason only when that was written
    for the caller; any other stays in the run's failed_chunks.
    """
    numbers = ", ".join(str(chunk.index + 1) for chunk, _ in failures)
    noun = "chunk" if len(failures) == 1 else "chunks"
    first = failures[0][1]
    reason = (
        first.failure_reason
        if _reason_is_for_caller(first)
        else f"an internal error, recorded in failed_chunks of run {run_id}"
    )
    return (
        f"Extraction failed for {len(failures)} of {total} chunks ({noun} {numbers}), so what"
        f" they hold, or part of it, is missing. First failure: {reason}"
    )
