"""
ONNX embedding adapter implementation.

This adapter implements the EmbeddingService port by running the ONNX export that
the Hugging Face repo of a sentence-transformers model ships, with onnxruntime and
tokenizers (no PyTorch). It reproduces what the sentence-transformers library does
for the model's modules.json: tokenize (truncated at the model's maximum sequence
length), run the transformer, mean-pool the token vectors under the attention mask,
and L2-normalise. tests/unit/adapters/test_onnx_embedding.py holds it to the vectors
sentence-transformers produced (cosine >= 0.999).

The model is 'all-MiniLM-L12-v2' by default, which is lightweight and suitable for
desktop deployment.
"""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
import onnxruntime
from huggingface_hub import snapshot_download
from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode
from tokenizers import Tokenizer

from utils.async_executor import run_sync_in_executor
from utils.logger import get_logger

logger = get_logger(__name__)
tracer = trace.get_tracer(__name__)

# The files of the model's repo this adapter reads, relative to the model folder. The same
# folder layout is what the desktop payload bundles (app/build_payload.sh) and what
# embedding.model_path points at.
ONNX_FILE = "onnx/model.onnx"
MODEL_FILES = [
    ONNX_FILE,
    "tokenizer.json",
    "modules.json",
    "sentence_bert_config.json",
    "1_Pooling/config.json",
]
# Texts per model pass: a batch is padded to its longest text, so similar lengths share one
BATCH_SIZE = 32


@dataclass(frozen=True)
class _LoadedModel:
    """What a model load produces: the session and the tokenizer that feeds it."""

    session: onnxruntime.InferenceSession
    tokenizer: Tokenizer
    pad_id: int
    input_names: frozenset[str]


def read_model_settings(model_dir: Path) -> int:
    """
    Check the model's pooling is the one this adapter implements; return its max sequence length.

    The adapter implements mean pooling followed by L2 normalisation, the way
    all-MiniLM-L12-v2's modules.json describes it. A model that pools another way is
    refused, not embedded wrongly.

    Raises:
        RuntimeError: If modules.json or 1_Pooling/config.json describes another pipeline
    """
    modules = json.loads((model_dir / "modules.json").read_text())
    module_types = [module["type"].rsplit(".", 1)[-1] for module in modules]
    if module_types != ["Transformer", "Pooling", "Normalize"]:
        raise RuntimeError(f"Unsupported embedding model: modules are {module_types}")

    pooling_path = next(module["path"] for module in modules if module["type"].endswith("Pooling"))
    pooling = json.loads((model_dir / pooling_path / "config.json").read_text())
    modes = [key for key, value in pooling.items() if key.startswith("pooling_mode_") and value]
    if modes != ["pooling_mode_mean_tokens"]:
        raise RuntimeError(f"Unsupported embedding model: pooling is {modes}")

    config = json.loads((model_dir / "sentence_bert_config.json").read_text())
    return int(config["max_seq_length"])


def mean_pool_and_normalise(token_vectors: np.ndarray, attention_mask: np.ndarray) -> np.ndarray:
    """
    The sentence vectors of a batch: token vectors averaged under the mask, then unit length.

    Args:
        token_vectors: Transformer output, shape (batch, tokens, dimensions)
        attention_mask: 1 for a real token, 0 for padding, shape (batch, tokens)

    Returns:
        float32 array of shape (batch, dimensions), each row of length 1
    """
    mask = attention_mask[:, :, np.newaxis].astype(np.float32)
    summed = (token_vectors * mask).sum(axis=1)
    counts = np.maximum(mask.sum(axis=1), 1e-9)
    pooled = summed / counts
    norms = np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12)
    return (pooled / norms).astype(np.float32)


class OnnxEmbedding:
    """
    Embedding service running a sentence-transformers model from its ONNX export.

    This adapter is responsible for converting text into fixed-length semantic
    embeddings. The embeddings are returned as lists of floats suitable for
    similarity comparisons and semantic search.

    The model loads on first use, or earlier through warm_up(), which the app
    runs in a background thread at startup so no request pays for the load.
    """

    def __init__(
        self, model_name: str = "all-MiniLM-L12-v2", model_path: Optional[str] = None
    ) -> None:
        """
        Initialize the embedding service.

        Args:
            model_name: Name of the sentence-transformers model to use
            model_path: Folder holding that model's files (see MODEL_FILES); loaded from
                there, with no download, instead of fetched by name from the Hugging Face hub
        """
        self.model_name = model_name
        self.model_path = model_path
        self._model: Optional[_LoadedModel] = None
        # Pipeline workers and the API thread pool may trigger the first load at once
        self._load_lock = threading.Lock()

    def _ensure_model_loaded(self) -> _LoadedModel:
        """
        Lazily load the model if not already loaded.

        Defers model loading to the first embedding request to reduce
        application startup time.
        """
        model = self._model
        if model is not None:
            return model
        with self._load_lock:
            if self._model is None:
                self._model = self._load_model()
            return self._model

    def _load_model(self) -> _LoadedModel:
        """Load the model (called once, under the load lock)."""
        try:
            logger.info(f"Loading ONNX embedding model: {self.model_name}")
            model_dir = self._model_dir()
            max_seq_length = read_model_settings(model_dir)

            tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
            tokenizer.no_padding()  # a batch is padded in _encode, to its own longest text
            tokenizer.enable_truncation(max_length=max_seq_length)

            options = onnxruntime.SessionOptions()
            options.log_severity_level = 3  # errors only
            session = onnxruntime.InferenceSession(
                str(model_dir / ONNX_FILE), options, providers=["CPUExecutionProvider"]
            )
            model = _LoadedModel(
                session=session,
                tokenizer=tokenizer,
                pad_id=tokenizer.token_to_id("[PAD]") or 0,
                input_names=frozenset(node.name for node in session.get_inputs()),
            )
            # The first run is much slower than the rest (runtime set-up): pay it here,
            # so the model is ready for real work once published.
            self._encode(model, ["warm up"])
            logger.info("ONNX embedding model loaded successfully")
            return model
        except Exception as e:
            logger.error(f"Failed to load ONNX embedding model: {e}")
            raise

    def _model_dir(self) -> Path:
        """The folder holding the model's files: model_path, else the hub's cached copy."""
        if self.model_path:
            model_dir = Path(self.model_path)
        else:
            model_dir = Path(
                snapshot_download(
                    f"sentence-transformers/{self.model_name}", allow_patterns=MODEL_FILES
                )
            )
        if not (model_dir / ONNX_FILE).is_file():
            # e.g. a cache a sentence-transformers install left, which has no ONNX export
            raise RuntimeError(
                f"{model_dir / ONNX_FILE} is missing: fetch the model's ONNX export once with "
                "network access"
            )
        return model_dir

    def _encode(self, model: _LoadedModel, texts: list[str]) -> np.ndarray:
        """
        The vectors of `texts`, in order, as a float32 array of shape (len(texts), dimensions).

        Texts go through the model in batches of similar length, since a batch is padded to
        its longest text; the vectors come back in the order of `texts`.
        """
        encodings = model.tokenizer.encode_batch(texts)
        by_length = sorted(range(len(texts)), key=lambda i: len(encodings[i].ids))
        vectors: list[np.ndarray] = [np.empty(0, dtype=np.float32)] * len(texts)
        for start in range(0, len(by_length), BATCH_SIZE):
            indices = by_length[start : start + BATCH_SIZE]
            width = max(len(encodings[i].ids) for i in indices)
            input_ids = np.full((len(indices), width), model.pad_id, dtype=np.int64)
            attention_mask = np.zeros((len(indices), width), dtype=np.int64)
            for row, index in enumerate(indices):
                length = len(encodings[index].ids)
                input_ids[row, :length] = encodings[index].ids
                attention_mask[row, :length] = 1
            inputs = {
                "input_ids": input_ids,
                "attention_mask": attention_mask,
                "token_type_ids": np.zeros_like(input_ids),  # one segment: single texts
            }
            outputs = model.session.run(
                None, {name: value for name, value in inputs.items() if name in model.input_names}
            )
            pooled = mean_pool_and_normalise(np.asarray(outputs[0]), attention_mask)
            for row, index in enumerate(indices):
                vectors[index] = pooled[row]
        return np.stack(vectors)

    def embed(self, text: str) -> list[float]:
        """
        Embed a single text into a vector.

        Args:
            text: The text to embed

        Returns:
            The embedding as a list of floats

        Raises:
            RuntimeError: If model loading fails
        """
        with tracer.start_as_current_span("embedding.encode") as span:
            span.set_attribute("embedding.model", self.model_name)
            span.set_attribute("embedding.text_count", 1)

            try:
                model = self._ensure_model_loaded()
                return self._encode(model, [text])[0].tolist()
            except Exception as e:
                span.set_status(Status(StatusCode.ERROR))
                span.record_exception(e)
                logger.error(f"Failed to embed text: {e}")
                raise

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """
        Embed multiple texts in batch.

        This method is more efficient than calling embed() multiple times
        as it processes texts in a few model passes.

        Args:
            texts: List of texts to embed

        Returns:
            List of embeddings, each as a list of floats

        Raises:
            RuntimeError: If model loading fails
        """
        with tracer.start_as_current_span("embedding.encode") as span:
            span.set_attribute("embedding.model", self.model_name)
            span.set_attribute("embedding.text_count", len(texts))

            try:
                if not texts:
                    return []
                model = self._ensure_model_loaded()
                return [vector.tolist() for vector in self._encode(model, texts)]
            except Exception as e:
                span.set_status(Status(StatusCode.ERROR))
                span.record_exception(e)
                logger.error(f"Failed to embed batch: {e}")
                raise

    def similarity(self, embedding_a: list[float], embedding_b: list[float]) -> float:
        """
        Compute similarity between two embeddings using cosine similarity.

        Args:
            embedding_a: First embedding as a list of floats
            embedding_b: Second embedding as a list of floats

        Returns:
            Similarity score as float (typically 0.0 to 1.0 for cosine similarity)
        """
        vector_a = np.asarray(embedding_a, dtype=np.float64)
        vector_b = np.asarray(embedding_b, dtype=np.float64)
        norm = np.linalg.norm(vector_a) * np.linalg.norm(vector_b)
        if norm == 0:
            return 0.0
        return float(np.dot(vector_a, vector_b) / norm)

    def warm_up(self) -> None:
        """
        Load the model now, so the first request that needs it doesn't pay for it.

        Safe to call while the model is loaded or loading: it shares the load lock,
        so a request that needs the model meanwhile waits for this load instead of
        starting another. A failure is logged, not raised; the next request that
        needs the model tries the load again.
        """
        try:
            self._ensure_model_loaded()
        except Exception:
            logger.warning("Embedding model warm-up failed; the next use will retry the load")

    def is_loading(self) -> bool:
        """
        Whether the model is loading right now (warming up, or a first request).

        Returns:
            True while a load is in progress, False otherwise
        """
        return self._model is None and self._load_lock.locked()

    def is_loaded(self) -> bool:
        """
        Check if the embedding model is currently loaded.

        Returns:
            True if the model is loaded, False otherwise
        """
        return self._model is not None

    def cleanup(self) -> None:
        """
        Clean up resources (e.g., unload model).

        Called during application shutdown.
        """
        if self._model is not None:
            self._model = None
            logger.info("ONNX embedding model unloaded")

    async def embed_async(self, text: str) -> list[float]:
        """
        Embed a single text into a vector (async version).

        Runs the embedding operation in a thread pool to avoid blocking the event loop.

        Args:
            text: The text to embed

        Returns:
            The embedding as a list of floats

        Raises:
            RuntimeError: If model loading fails
        """
        return await run_sync_in_executor(self.embed, text)

    async def embed_batch_async(self, texts: list[str]) -> list[list[float]]:
        """
        Embed multiple texts in batch (async version).

        Runs the embedding operation in a thread pool to avoid blocking the event loop.

        Args:
            texts: List of texts to embed

        Returns:
            List of embeddings, each as a list of floats

        Raises:
            RuntimeError: If model loading fails
        """
        return await run_sync_in_executor(self.embed_batch, texts)

    async def similarity_async(self, embedding_a: list[float], embedding_b: list[float]) -> float:
        """
        Compute similarity between two embeddings (async version).

        Runs the computation in a thread pool to avoid blocking the event loop.

        Args:
            embedding_a: First embedding as a list of floats
            embedding_b: Second embedding as a list of floats

        Returns:
            Similarity score as float
        """
        return await run_sync_in_executor(self.similarity, embedding_a, embedding_b)
