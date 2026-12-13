"""
Unit tests for OnnxEmbedding: the vectors it computes, and the pooling it reproduces.

Most tests run the real all-MiniLM-L12-v2 ONNX export, so what the tests run is what the
desktop app ships. The model comes from the Hugging Face hub cache (CI downloads it before
the offline test run); a missing model fails these tests, it does not skip them.
tests/fixtures/embedding/all_minilm_l12_v2_reference.json holds the vectors
sentence-transformers 6.3.0 computed for the same texts, before it was dropped (#1880).
"""

import json
from pathlib import Path

import numpy as np
import pytest

from adapters.embedding.onnx_embedding import (
    BATCH_SIZE,
    OnnxEmbedding,
    mean_pool_and_normalise,
    read_model_settings,
)

REFERENCE = json.loads(
    (
        Path(__file__).resolve().parents[2] / "fixtures/embedding/all_minilm_l12_v2_reference.json"
    ).read_text()
)
# "The same embeddings" (#1880): at least this cosine to what sentence-transformers computed
MINIMUM_COSINE = 0.999


def cosine(a: list[float], b: list[float]) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


@pytest.fixture(scope="module")
def embedding() -> OnnxEmbedding:
    service = OnnxEmbedding()
    service.warm_up()
    assert service.is_loaded(), "the all-MiniLM-L12-v2 model is not in the Hugging Face cache"
    return service


class TestMatchesSentenceTransformers:
    def test_a_batch_has_the_reference_vectors(self, embedding: OnnxEmbedding) -> None:
        vectors = embedding.embed_batch(REFERENCE["texts"])

        cosines = [cosine(v, r) for v, r in zip(vectors, REFERENCE["vectors"])]
        assert len(vectors) == len(REFERENCE["texts"])
        assert min(cosines) >= MINIMUM_COSINE, cosines

    def test_single_texts_have_the_reference_vectors(self, embedding: OnnxEmbedding) -> None:
        for text, reference in zip(REFERENCE["texts"], REFERENCE["vectors"]):
            assert cosine(embedding.embed(text), reference) >= MINIMUM_COSINE, text

    def test_the_reference_set_covers_a_text_longer_than_the_models_limit(self) -> None:
        longest = max(REFERENCE["texts"], key=len)

        assert len(longest.split()) > 128


class TestVectors:
    def test_a_vector_has_the_models_384_dimensions_and_unit_length(
        self, embedding: OnnxEmbedding
    ) -> None:
        vector = embedding.embed("A person who owns a pet.")

        assert len(vector) == 384
        assert np.linalg.norm(vector) == pytest.approx(1.0, abs=1e-5)

    def test_batch_vectors_come_back_in_the_order_of_the_texts(
        self, embedding: OnnxEmbedding
    ) -> None:
        # More texts than one model pass takes, longest first: passes group by length
        texts = [("word " * n).strip() for n in range(BATCH_SIZE + 8, 0, -1)]

        batch = embedding.embed_batch(texts)

        assert len(batch) == len(texts)
        for text, vector in zip(texts, batch):
            assert cosine(vector, embedding.embed(text)) >= MINIMUM_COSINE

    def test_a_text_does_not_change_with_the_texts_batched_beside_it(
        self, embedding: OnnxEmbedding
    ) -> None:
        alone = embedding.embed("Person")
        padded_beside_a_long_text = embedding.embed_batch(["Person", REFERENCE["texts"][-1]])[0]

        assert cosine(alone, padded_beside_a_long_text) >= MINIMUM_COSINE

    def test_the_tail_beyond_the_models_limit_does_not_change_the_vector(
        self, embedding: OnnxEmbedding
    ) -> None:
        head = "token " * 200

        assert cosine(embedding.embed(head), embedding.embed(head + "something else")) > 0.99999

    def test_an_empty_batch_is_an_empty_list(self, embedding: OnnxEmbedding) -> None:
        assert embedding.embed_batch([]) == []

    def test_an_empty_text_embeds(self, embedding: OnnxEmbedding) -> None:
        assert len(embedding.embed("")) == 384


class TestSimilarity:
    def test_it_is_the_cosine_of_the_two_vectors(self) -> None:
        service = OnnxEmbedding()

        assert service.similarity([1.0, 0.0], [1.0, 1.0]) == pytest.approx(0.70710678)
        assert service.similarity([1.0, 0.0], [0.0, 2.0]) == pytest.approx(0.0)

    def test_a_zero_vector_is_not_similar_to_anything(self) -> None:
        assert OnnxEmbedding().similarity([0.0, 0.0], [1.0, 0.0]) == 0.0

    def test_related_texts_score_above_unrelated_ones(self, embedding: OnnxEmbedding) -> None:
        pet = embedding.embed("A person who owns a pet.")
        related = embedding.embed("A dog owner.")
        unrelated = embedding.embed("Quarterly revenue grew by four percent.")

        assert embedding.similarity(pet, related) > embedding.similarity(pet, unrelated)


class TestMeanPooling:
    def test_padding_does_not_count_toward_the_mean(self) -> None:
        tokens = np.array([[[3.0, 0.0], [0.0, 4.0], [9.0, 9.0]]], dtype=np.float32)
        mask = np.array([[1, 1, 0]])

        pooled = mean_pool_and_normalise(tokens, mask)

        # mean of the two real tokens is (1.5, 2.0), length 2.5
        assert pooled[0] == pytest.approx([0.6, 0.8])

    def test_every_row_is_unit_length(self) -> None:
        tokens = np.random.default_rng(0).normal(size=(4, 7, 5)).astype(np.float32)
        mask = np.ones((4, 7), dtype=np.int64)

        pooled = mean_pool_and_normalise(tokens, mask)

        assert np.linalg.norm(pooled, axis=1) == pytest.approx(np.ones(4), abs=1e-6)


class TestModelSettings:
    def write_model(self, folder: Path, module_types: list[str], pooling: dict) -> None:
        (folder / "1_Pooling").mkdir()
        (folder / "modules.json").write_text(
            json.dumps(
                [
                    {
                        "idx": i,
                        "name": str(i),
                        "path": "1_Pooling" if "Pooling" in t else "",
                        "type": t,
                    }
                    for i, t in enumerate(module_types)
                ]
            )
        )
        (folder / "1_Pooling" / "config.json").write_text(json.dumps(pooling))
        (folder / "sentence_bert_config.json").write_text(json.dumps({"max_seq_length": 256}))

    MEAN = {"pooling_mode_cls_token": False, "pooling_mode_mean_tokens": True}
    ALL_MODULES = [
        "sentence_transformers.models.Transformer",
        "sentence_transformers.models.Pooling",
        "sentence_transformers.models.Normalize",
    ]

    def test_mean_pooling_then_normalising_gives_the_max_sequence_length(
        self, tmp_path: Path
    ) -> None:
        self.write_model(tmp_path, self.ALL_MODULES, self.MEAN)

        assert read_model_settings(tmp_path) == 256

    def test_a_model_that_pools_the_cls_token_is_refused(self, tmp_path: Path) -> None:
        cls = {"pooling_mode_cls_token": True, "pooling_mode_mean_tokens": False}
        self.write_model(tmp_path, self.ALL_MODULES, cls)

        with pytest.raises(RuntimeError, match="pooling is"):
            read_model_settings(tmp_path)

    def test_a_model_without_the_normalise_step_is_refused(self, tmp_path: Path) -> None:
        self.write_model(tmp_path, self.ALL_MODULES[:2], self.MEAN)

        with pytest.raises(RuntimeError, match="modules are"):
            read_model_settings(tmp_path)

    def test_the_real_model_folder_is_accepted(self, embedding: OnnxEmbedding) -> None:
        assert read_model_settings(embedding._model_dir()) == 128
