"""Node representations and semantic retrieval for a Neo4j knowledge graph."""

from __future__ import annotations

import json
import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

import numpy as np
from sklearn.preprocessing import normalize


class EmbeddingModel(Protocol):
    """Minimal interface required of a sentence embedding model."""

    def encode(self, sentences: Sequence[str], **kwargs: Any) -> Any:
        ...


class RetrievalSettings(Protocol):
    top_k_query: int
    top_k_word: int
    threshold_query: float
    gap_query: float
    threshold_word: float
    gap_word: float
    max_word_matches: int


@dataclass(frozen=True)
class Node:
    id: str
    labels: tuple[str, ...]
    properties: dict[str, Any]
    text: str
    cypher: str


def cypher_identifier(value: str) -> str:
    """Quote identifiers containing punctuation, whitespace or escape characters."""
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value):
        return value
    return "`" + value.replace("`", "``") + "`"


def cypher_literal(value: Any) -> str:
    """Format property values for illustrative Cypher node patterns.

    Unrecognized property types, such as driver-specific temporal or spatial
    values, are presented as quoted strings. These patterns are examples for
    the LLM, not executable database statements.
    """
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float) and math.isfinite(value):
        return repr(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, Mapping):
        parts = (
            f"{cypher_identifier(str(key))}: {cypher_literal(item)}"
            for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))
        )
        return "{" + ", ".join(parts) + "}"
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(cypher_literal(item) for item in value) + "]"
    return json.dumps(str(value), ensure_ascii=False)


def _node_text(labels: tuple[str, ...], properties: Mapping[str, Any]) -> str:
    # Preserve the original natural-language format used to embed nodes.
    label = labels[0] if labels else "Entity"
    parts = [f"{key} {value}" for key, value in properties.items()]
    if not parts:
        return f"A {label}."
    description = parts[0] if len(parts) == 1 else (
        ", ".join(parts[:-1]) + " and " + parts[-1]
    )
    return f"A {label} with {description}."


def _node_cypher(labels: tuple[str, ...], properties: Mapping[str, Any]) -> str:
    label_pattern = "".join(f":{cypher_identifier(label)}" for label in labels)
    if not properties:
        return f"({label_pattern})"
    props = cypher_literal(properties)
    separator = " " if label_pattern else ""
    return f"({label_pattern}{separator}{props})"


def build_nodes(records: Sequence[Mapping[str, Any]]) -> list[Node]:
    """Build deterministic text/Cypher representations from Neo4j node records.

    Records must contain the aliases id, labels and props. Labels and property
    keys are ordered consistently. Node identity is preserved independently of
    its description, which need not be unique in the graph.
    """
    nodes = []
    for record in records:
        node_id = str(record["id"])
        labels = tuple(sorted(record["labels"]))
        properties = dict(sorted(record["props"].items()))
        nodes.append(
            Node(
                id=node_id,
                labels=labels,
                properties=properties,
                text=_node_text(labels, properties),
                cypher=_node_cypher(labels, properties),
            )
        )
    return sorted(nodes, key=lambda node: node.id)


def _normalized_embeddings(values: Any, expected_rows: int) -> np.ndarray:
    embeddings = np.asarray(values, dtype=float)
    if embeddings.ndim == 1 and expected_rows == 1:
        embeddings = embeddings.reshape(1, -1)
    if embeddings.ndim != 2 or embeddings.shape[0] != expected_rows:
        raise ValueError(f"Expected {expected_rows} embedding rows.")
    return normalize(embeddings, norm="l2", axis=1)


def build_embeddings(nodes: Sequence[Node], model: EmbeddingModel) -> np.ndarray:
    """Encode and L2-normalize text representations, once per graph load."""
    if not nodes:
        return np.empty((0, 0), dtype=float)
    values = model.encode(
        [node.text for node in nodes],
        convert_to_tensor=False,
        batch_size=32,
        show_progress_bar=False,
    )
    return _normalized_embeddings(values, len(nodes))


def _similarities(text: str, embeddings: np.ndarray, model: EmbeddingModel) -> np.ndarray:
    query = _normalized_embeddings(
        model.encode([text], convert_to_tensor=False), expected_rows=1
    )
    if embeddings.shape[1] != query.shape[1]:
        raise ValueError("Query and node embeddings must have the same dimension.")
    # Keep one score per node, even when the graph contains only one node.
    return embeddings @ query[0]


def _top_indices(similarities: np.ndarray, top_k: int) -> list[int]:
    if top_k <= 0:
        return []
    # Stable sorting resolves equal scores in the deterministic node order.
    return np.argsort(-similarities, kind="stable")[:top_k].tolist()


def _query_matches(
    question: str,
    embeddings: np.ndarray,
    model: EmbeddingModel,
    settings: RetrievalSettings,
) -> list[int]:
    """Rank by whole-question similarity, retaining the best match unconditionally."""
    similarities = _similarities(question, embeddings, model)
    ranked = _top_indices(similarities, settings.top_k_query)
    if not ranked:
        return []
    matches = [ranked[0]]
    previous_score = similarities[ranked[0]]
    for index in ranked[1:]:
        score = similarities[index]
        if (
            score >= settings.threshold_query
            and previous_score - score <= settings.gap_query
        ):
            matches.append(index)
            previous_score = score
    return matches


def _word_matches(
    question: str,
    embeddings: np.ndarray,
    model: EmbeddingModel,
    settings: RetrievalSettings,
) -> list[int]:
    """Aggregate the best per-word similarity observed for each candidate node."""
    scores: dict[int, float] = {}
    if settings.max_word_matches <= 0 or settings.top_k_word <= 0:
        return []
    for word in question.split():
        similarities = _similarities(word, embeddings, model)
        for index in _top_indices(similarities, settings.top_k_word):
            score = float(similarities[index])
            scores[index] = max(score, scores.get(index, score))

    ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    if not ranked:
        return []
    best_index, best_score = ranked[0]
    matches = [best_index]
    # The original word-based filter compares candidates with the highest
    # aggregate score, rather than chaining gaps between accepted candidates.
    for index, score in ranked[1:settings.max_word_matches]:
        if score > settings.threshold_word and best_score - score <= settings.gap_word:
            matches.append(index)
        else:
            break
    return matches


def retrieve_ids(
    question: str,
    nodes: Sequence[Node],
    embeddings: np.ndarray,
    model: EmbeddingModel,
    settings: RetrievalSettings,
) -> list[str]:
    """Combine whole-question and word-level retrieval, preserving ranked order.

    The whole-question ranking comes first, followed by new word-level matches.
    Deduplication uses node IDs, never the natural-language descriptions.
    """
    if not question.strip() or not nodes:
        return []
    if embeddings.ndim != 2 or embeddings.shape[0] != len(nodes):
        raise ValueError("Node embeddings must align with the node sequence.")
    indices = _query_matches(question, embeddings, model, settings)
    indices.extend(_word_matches(question, embeddings, model, settings))
    return list(dict.fromkeys(nodes[index].id for index in indices))
