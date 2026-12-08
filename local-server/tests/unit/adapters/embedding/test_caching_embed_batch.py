"""CachingEmbeddingService.embed_batch embeds only what it hasn't seen (#2067)."""

from adapters.embedding.caching_embedding_service import CachingEmbeddingService


class Counting:
    def __init__(self):
        self.batches = []

    def embed(self, text):
        return [float(len(text))]

    def embed_batch(self, texts):
        self.batches.append(list(texts))
        return [[float(len(t))] for t in texts]


def test_only_uncached_texts_reach_the_wrapped_service():
    wrapped = Counting()
    service = CachingEmbeddingService(wrapped)

    assert service.embed_batch(["a", "bb", "a"]) == [[1.0], [2.0], [1.0]]
    assert service.embed_batch(["bb", "ccc"]) == [[2.0], [3.0]]
    assert service.embed_batch(["a", "ccc"]) == [[1.0], [3.0]]

    assert wrapped.batches == [["a", "bb"], ["ccc"]]
