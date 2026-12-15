"""
Unit tests for chunked individual extraction (#1552).

A source (input with source_id, page_starts, headings or pages) is read chunk
by chunk, leaving out its boilerplate sections, and the same triple found in
several chunks merges with every passage (chunk_merge.py). Pasted text is read
whole. These are the shared base's (IndividualExtractionOrchestrator); how each
implementation reads a chunk, reports progress and fails is in its own tests
(test_find_then_type_orchestrator.py, test_single_call_orchestrator.py).
"""

import os
import sys

sys.path.append(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
)

import pytest

from domain.extraction.chunking import Chunk
from domain.pipelines.entities import PipelineRunStatus, PipelineType
from domain.pipelines.exceptions import PipelineInputError
from domain.pipelines.individual_extraction.chunk_merge import merge_chunk_triples
from domain.pipelines.individual_extraction.orchestrator import (
    IndividualExtractionOrchestrator,
    IndividualExtractionState,
)


def _typing(label, class_label="Appliance", quote=None, start=None, confidence=0.8, near=None):
    triple = {
        "subject": {"kind": "individual", "id": "", "label": label},
        "predicate": {"property_definition_id": "", "label": "is_a"},
        "object": {"kind": "class", "id": "", "label": class_label},
        "confidence": confidence,
        "provenance": {
            "quote": quote,
            "start": start,
            "end": start + len(quote) if start is not None and quote else None,
        },
    }
    if near is not None:
        triple["near_matches"] = near
    return triple


def _relation(subject, predicate, obj, quote, start):
    return {
        "subject": {"kind": "individual", "id": "", "label": subject},
        "predicate": {"property_definition_id": "", "label": predicate},
        "object": {"kind": "individual", "id": "", "label": obj},
        "confidence": 0.7,
        "provenance": {"quote": quote, "start": start, "end": start + len(quote)},
    }


class TestMergeChunkTriples:
    def test_offsets_map_to_the_whole_text_and_pages(self):
        chunk = Chunk(index=1, start=1000, end=2000, page_first=3, page_last=4)
        merged = merge_chunk_triples(
            [(chunk, [_typing("Ice maker", quote="ice maker", start=10)])],
            page_starts=[0, 400, 800, 1500],
        )
        assert merged[0]["provenance"] == {"quote": "ice maker", "start": 1010, "end": 1019}
        assert merged[0]["passages"] == [
            {"quote": "ice maker", "start": 1010, "end": 1019, "page": 3}
        ]

    def test_without_page_starts_passages_have_no_page(self):
        chunk = Chunk(index=0, start=0, end=100)
        merged = merge_chunk_triples([(chunk, [_typing("Ice maker", quote="ice", start=4)])])
        assert merged[0]["passages"][0]["page"] is None

    def test_same_individual_in_several_chunks_merges_with_every_passage(self):
        first = Chunk(index=0, start=0, end=500, page_first=1, page_last=1)
        second = Chunk(index=1, start=501, end=1000, page_first=2, page_last=2)
        merged = merge_chunk_triples(
            [
                (
                    first,
                    [
                        _typing("Ice maker", quote="ice maker", start=5, confidence=0.6),
                        _typing("Water filter", quote="filter", start=40),
                    ],
                ),
                (second, [_typing("ice maker ", quote="Ice maker", start=7, confidence=0.9)]),
            ],
            page_starts=[0, 501],
        )
        assert [t["subject"]["label"] for t in merged] == ["Ice maker", "Water filter"]
        ice = merged[0]
        assert ice["confidence"] == 0.9
        assert ice["passages"] == [
            {"quote": "ice maker", "start": 5, "end": 14, "page": 1},
            {"quote": "Ice maker", "start": 508, "end": 517, "page": 2},
        ]
        assert ice["provenance"] == {"quote": "ice maker", "start": 5, "end": 14}

    def test_same_label_of_another_class_stays_separate(self):
        chunk = Chunk(index=0, start=0, end=100)
        merged = merge_chunk_triples(
            [
                (chunk, [_typing("Filter", "Part", "Filter", 0)]),
                (chunk, [_typing("Filter", "Procedure", "Filter", 0)]),
            ]
        )
        assert len(merged) == 2

    def test_duplicate_relationships_merge(self):
        first = Chunk(index=0, start=0, end=100)
        second = Chunk(index=1, start=100, end=200)
        merged = merge_chunk_triples(
            [
                (first, [_relation("Ice maker", "part of", "Freezer", "in the freezer", 3)]),
                (second, [_relation("Ice Maker", "part of", "freezer", "the freezer", 0)]),
            ]
        )
        assert len(merged) == 1
        assert [p["start"] for p in merged[0]["passages"]] == [3, 100]

    def test_unplaced_quote_keeps_null_offsets_and_the_chunk_page(self):
        one_page = Chunk(index=0, start=0, end=100, page_first=2, page_last=2)
        two_pages = Chunk(index=1, start=100, end=300, page_first=2, page_last=3)
        merged = merge_chunk_triples(
            [
                (one_page, [_typing("Door", quote="the door", start=None)]),
                (two_pages, [_typing("Shelf", quote="a shelf", start=None)]),
            ],
            page_starts=[0, 50, 200],
        )
        assert merged[0]["provenance"] == {"quote": "the door", "start": None, "end": None}
        assert merged[0]["passages"] == [
            {"quote": "the door", "start": None, "end": None, "page": 2}
        ]
        assert merged[1]["passages"][0]["page"] is None

    def test_triple_without_a_quote_has_no_passage(self):
        chunk = Chunk(index=0, start=50, end=100)
        merged = merge_chunk_triples([(chunk, [_typing("Door")])])
        assert merged[0]["passages"] == []
        assert merged[0]["provenance"] == {"quote": None, "start": None, "end": None}

    def test_near_matches_union_keeps_the_best_similarity(self):
        chunk = Chunk(index=0, start=0, end=100)
        merged = merge_chunk_triples(
            [
                (
                    chunk,
                    [
                        _typing(
                            "Ice maker",
                            near=[{"entity_id": "a", "label": "Icemaker", "similarity": 0.84}],
                        )
                    ],
                ),
                (chunk, [_typing("Ice maker")]),
                (
                    chunk,
                    [
                        _typing(
                            "Ice maker",
                            near=[
                                {"entity_id": "b", "label": "Ice bin", "similarity": 0.86},
                                {"entity_id": "a", "label": "Icemaker", "similarity": 0.88},
                            ],
                        )
                    ],
                ),
            ]
        )
        assert merged[0]["near_matches"] == [
            {"entity_id": "a", "label": "Icemaker", "similarity": 0.88},
            {"entity_id": "b", "label": "Ice bin", "similarity": 0.86},
        ]

    def test_merged_triple_takes_an_id_found_in_a_later_chunk(self):
        chunk = Chunk(index=0, start=0, end=100)
        later = _relation("Ice maker", "part of", "Freezer", "freezer", 0)
        later["subject"]["id"] = "ice-id"
        later["object"]["id"] = "freezer-id"
        first = _relation("Ice maker", "part of", "Freezer", "the freezer", 10)
        first["object"]["id"] = "kept-id"
        merged = merge_chunk_triples([(chunk, [first]), (chunk, [later])])
        assert merged[0]["subject"]["id"] == "ice-id"
        assert merged[0]["object"]["id"] == "kept-id"

    def test_provenance_is_the_first_placed_passage(self):
        first = Chunk(index=0, start=0, end=100, page_first=1, page_last=1)
        second = Chunk(index=1, start=100, end=200, page_first=2, page_last=2)
        merged = merge_chunk_triples(
            [
                (first, [_typing("Door", quote="a door", start=None)]),
                (second, [_typing("Door", quote="door", start=5)]),
            ],
            page_starts=[0, 100],
        )
        assert merged[0]["provenance"] == {"quote": "door", "start": 105, "end": 109}
        assert merged[0]["passages"][0]["start"] is None  # passages keep their order

    def test_repeated_page_starts_keep_page_numbers(self):
        chunk = Chunk(index=0, start=0, end=34)
        merged = merge_chunk_triples(
            [(chunk, [_typing("Drawer", quote="Drawer", start=21)])],
            page_starts=[0, 10, 21, 21],
        )
        assert merged[0]["passages"][0]["page"] == 4

    def test_input_triples_are_not_modified(self):
        chunk = Chunk(index=0, start=100, end=200)
        triple = _typing("Door", quote="door", start=1)
        merge_chunk_triples([(chunk, [triple])])
        assert triple["provenance"]["start"] == 1
        assert "passages" not in triple


class _ReadRecorder(IndividualExtractionOrchestrator):
    """
    The shared base with an extraction that only records what it was given to
    read: pasted text whole, or a source's chunks' texts.
    """

    def __init__(self):
        super().__init__(llm_provider=None, extraction_service=None)
        self.calls: list[str] = []

    async def _extract_text(self, state):
        self.calls.append(state.source_text)
        return [], [], {"model": state.model}

    async def _extract_by_chunk(self, state, chunks, page_starts):
        self.calls.extend(state.source_text[c.start : c.end] for c in chunks)
        chunk_rows = [
            {"index": c.index, "page_first": c.page_first, "failure_reason": None} for c in chunks
        ]
        return [], [], {"model": state.model, "chunks": chunk_rows}, None


def _state(**input_data):
    return IndividualExtractionState(
        run_id="run-1",
        pipeline_type=PipelineType.INDIVIDUAL_EXTRACTION,
        input_data={"ontology_id": "onto-1", "model": "m", **input_data},
    )


def _long_text(sentences: int) -> str:
    """
    Sentences of 60 characters, each starting with a distinct name, in
    English (so the boilerplate skip supports it).
    """
    names = [f"Part{i:03d}" for i in range(sentences)]
    return " ".join(n + " is the " + "x" * (60 - len(n) - 9) + "." for n in names)


class TestChunking:
    """What the base gives an implementation to read."""

    async def test_pasted_text_is_read_whole(self):
        orchestrator = _ReadRecorder()
        text = _long_text(200)  # longer than one chunk, but no source inputs
        await orchestrator.execute(_state(text=text))
        assert orchestrator.calls == [text]

    async def test_a_source_is_read_chunk_by_chunk(self):
        orchestrator = _ReadRecorder()
        text = _long_text(300)  # 18299 characters -> 3 chunks
        state = await orchestrator.execute(
            _state(text=text, source_id="src-1", page_starts=[0, 9000])
        )
        assert len(orchestrator.calls) == 3
        assert "".join(orchestrator.calls).replace(" ", "") == text.replace(" ", "")
        assert state.current_status == PipelineRunStatus.COMPLETED

    async def test_short_source_is_one_chunk(self):
        orchestrator = _ReadRecorder()
        await orchestrator.execute(_state(text="Door one. Shelf two.", source_id="src-1"))
        assert orchestrator.calls == ["Door one. Shelf two."]

    async def test_page_range_reads_only_those_pages(self):
        orchestrator = _ReadRecorder()
        text = "Door one. Shelf two. Drawer three."
        await orchestrator.execute(_state(text=text, page_starts=[0, 10, 21], pages="2"))
        assert orchestrator.calls == ["Shelf two."]

    async def test_page_range_with_no_text_is_an_input_error(self):
        with pytest.raises(PipelineInputError):
            await _ReadRecorder().execute(_state(text="Door one.", page_starts=[0], pages="5-9"))

    @pytest.mark.parametrize(
        "extra",
        [
            {"pages": "1-2"},  # needs page_starts
            {"page_starts": "0, 10"},
            {"page_starts": [0, -1]},
            {"page_starts": [0, 12, 5]},
            {"headings": [{"title": "No start"}]},
            {"pages": ["1"], "page_starts": [0]},
            {"pages": "two", "page_starts": [0]},
        ],
    )
    async def test_invalid_source_inputs_are_input_errors(self, extra):
        with pytest.raises(PipelineInputError):
            await _ReadRecorder().execute(_state(text="Door one.", **extra))


_ENGLISH = (
    "Bracket mounts on the wall with the screws. Anchor goes into the hole before the"
    " screw. Dock snaps onto the bracket when it is level."
)
_FRENCH = (
    "Support se fixe au mur avec les vis. Ancrage va dans le trou pour que le support"
    " tienne. Station se place sur le support et elle est de niveau."
)
_WARRANTY = (
    "LIMITED WARRANTY\nMoen warrants to the original consumer purchaser that this product"
    " is free from defects in workmanship. Proof of purchase is required."
)


class TestSkipBoilerplate:
    """A source's boilerplate and other-language copies are skipped by default (#1575)."""

    def _sheet(self):
        text = "\n\n".join([_ENGLISH, _FRENCH, _WARRANTY])
        starts = [0, len(_ENGLISH) + 2, len(_ENGLISH) + len(_FRENCH) + 4]
        return text, starts

    async def test_french_copy_and_warranty_are_skipped_and_reported(self):
        orchestrator = _ReadRecorder()
        text, starts = self._sheet()

        state = await orchestrator.execute(_state(text=text, source_id="src-1", page_starts=starts))

        assert orchestrator.calls == [_ENGLISH]
        result = state.result
        assert [(s["reason"], s["page_first"]) for s in result["skipped_sections"]] == [
            ("other_language", 2),
            ("warranty", 3),
        ]
        assert result["skipped_sections_by_reason"] == {"other_language": 1, "warranty": 1}
        assert result["warnings"][0].startswith("Skipped 2 sections as boilerplate")
        assert [c["page_first"] for c in result["metadata"]["chunks"]] == [1]

    async def test_skip_boilerplate_false_extracts_everything(self):
        orchestrator = _ReadRecorder()
        text, starts = self._sheet()

        state = await orchestrator.execute(
            _state(text=text, source_id="src-1", page_starts=starts, skip_boilerplate=False)
        )

        read = "".join(orchestrator.calls)
        assert "Support se fixe" in read and "Moen warrants" in read
        assert "skipped_sections" not in state.result

    async def test_a_long_source_with_no_headings_warns_the_skip_cannot_see_sections(self):
        state = await _ReadRecorder().execute(
            _state(text=_long_text(400), source_id="src-1", headings=[])
        )

        assert "no headings detected" in state.result["warnings"][-1]

    async def test_a_long_source_with_headings_has_no_such_warning(self):
        headings = [{"start": i * 100, "title": f"H{i}", "level": 1} for i in range(3)]

        state = await _ReadRecorder().execute(
            _state(text=_long_text(400), source_id="src-1", headings=headings)
        )

        assert not any("could not see" in w for w in state.result["warnings"])

    async def test_no_such_warning_when_skipping_is_off(self):
        state = await _ReadRecorder().execute(
            _state(text=_long_text(400), source_id="src-1", skip_boilerplate=False)
        )

        assert not any("could not see" in w for w in state.result["warnings"])

    async def test_pasted_text_is_never_filtered(self):
        orchestrator = _ReadRecorder()

        await orchestrator.execute(_state(text=_FRENCH))

        assert orchestrator.calls == [_FRENCH]

    async def test_a_source_that_is_not_english_is_read_whole_and_warned_about(self):
        # #1791: the skip's patterns are English only
        orchestrator = _ReadRecorder()
        text = "\n\n".join([_FRENCH] * 3)

        state = await orchestrator.execute(_state(text=text, source_id="src-1"))

        assert "".join(orchestrator.calls).count("Support se fixe") == 3
        assert "skipped_sections" not in state.result
        assert "doesn't look like English" in state.result["warnings"][-1]

    async def test_nothing_left_is_an_input_error_naming_the_switch(self):
        with pytest.raises(PipelineInputError, match="skip_boilerplate"):
            await _ReadRecorder().execute(_state(text=_FRENCH, source_id="src-1"))

    async def test_skip_boilerplate_must_be_a_boolean(self):
        with pytest.raises(PipelineInputError, match="skip_boilerplate"):
            await _ReadRecorder().execute(
                _state(text=_ENGLISH, source_id="src-1", skip_boilerplate="no")
            )
