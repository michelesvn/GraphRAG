"""Offline regression tests for node identity and semantic retrieval."""

import unittest
from types import SimpleNamespace

import numpy as np

from graphrag.retrieval import build_embeddings, build_nodes, retrieve_ids


class FakeEmbeddingModel:
    """Return deterministic vectors without downloading a model."""

    def __init__(self, vectors):
        self.vectors = vectors

    def encode(self, texts, **kwargs):
        return np.asarray([self.vectors[text] for text in texts], dtype=float)


def settings(**overrides):
    defaults = {
        "top_k_query": 3,
        "top_k_word": 2,
        "threshold_query": 0.5,
        "gap_query": 0.15,
        "threshold_word": 0.5,
        "gap_word": 0.15,
        "max_word_matches": 3,
    }
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


def node_record(node_id, name):
    return {"id": node_id, "labels": ["Device"], "props": {"name": name}}


class RetrievalTests(unittest.TestCase):
    def test_node_serialization_is_deterministic_and_escaped(self):
        records = [
            node_record("2", "Second"),
            {
                "id": "1",
                "labels": ["Device", "Additional label"],
                "props": {
                    "name": 'An "example"\\n',
                    "enabled": True,
                    "value`key": [1, False, None],
                },
            },
        ]
        nodes = build_nodes(records)
        self.assertEqual([node.id for node in nodes], ["1", "2"])
        self.assertEqual(
            nodes[0].cypher,
            '(:`Additional label`:Device {enabled: true, name: "An \\"example\\"\\\\n", '
            '`value``key`: [1, false, null]})',
        )
        self.assertEqual(nodes[0].labels, ("Additional label", "Device"))

    def test_one_node_retrieved_even_below_threshold(self):
        nodes = build_nodes([node_record("only", "Lamp")])
        model = FakeEmbeddingModel({nodes[0].text: [2, 0], "unrelated": [-1, 0]})
        embeddings = build_embeddings(nodes, model)
        self.assertEqual(embeddings.shape, (1, 2))
        np.testing.assert_allclose(embeddings, [[1.0, 0.0]])
        self.assertEqual(
            retrieve_ids("unrelated", nodes, embeddings, model, settings()),
            ["only"],
        )

    def test_distinct_nodes_with_identical_descriptions_are_not_collapsed(self):
        nodes = build_nodes([node_record("b", "Lamp"), node_record("a", "Lamp")])
        self.assertEqual(nodes[0].text, nodes[1].text)
        model = FakeEmbeddingModel({nodes[0].text: [1, 0], "Lamp": [1, 0]})
        embeddings = build_embeddings(nodes, model)
        self.assertEqual(
            retrieve_ids("Lamp", nodes, embeddings, model, settings()), ["a", "b"]
        )

    def test_word_matches_add_new_candidates(self):
        nodes = build_nodes([node_record(str(i), name) for i, name in enumerate(
            ("Lamp", "Kitchen", "Oven"), 1
        )])
        model = FakeEmbeddingModel({
            nodes[0].text: [1, 0, 0],
            nodes[1].text: [0, 1, 0],
            nodes[2].text: [0, 0, 1],
            "Lamp Kitchen": [1, 0, 0],
            "Lamp": [1, 0, 0],
            "Kitchen": [0, 1, 0],
        })
        result = retrieve_ids(
            "Lamp Kitchen", nodes, build_embeddings(nodes, model), model, settings()
        )
        self.assertEqual(result, ["1", "2"])

    def test_query_gap_tracks_previous_match_while_word_gap_tracks_best(self):
        nodes = build_nodes([node_record(str(i), name) for i, name in enumerate(
            ("A", "B", "C"), 1
        )])
        model = FakeEmbeddingModel({
            nodes[0].text: [1, 0],
            nodes[1].text: [0.9, np.sqrt(1 - 0.9 ** 2)],
            nodes[2].text: [0.8, np.sqrt(1 - 0.8 ** 2)],
            "query": [1, 0],
        })
        embeddings = build_embeddings(nodes, model)

        # The whole-query path accepts consecutive score gaps of 0.1.
        self.assertEqual(
            retrieve_ids(
                "query", nodes, embeddings, model, settings(max_word_matches=0)
            ),
            ["1", "2", "3"],
        )
        # The word path rejects the third result because its gap from the
        # highest aggregate score is 0.2.
        self.assertEqual(
            retrieve_ids(
                "query", nodes, embeddings, model,
                settings(top_k_query=1, top_k_word=3),
            ),
            ["1", "2"],
        )

    def test_empty_graph_and_empty_question(self):
        model = FakeEmbeddingModel({})
        self.assertEqual(build_embeddings([], model).shape, (0, 0))
        self.assertEqual(
            retrieve_ids("query", [], np.empty((0, 0)), model, settings()), []
        )
        nodes = build_nodes([node_record("a", "Lamp")])
        self.assertEqual(retrieve_ids(" ", nodes, np.empty((1, 2)), model, settings()), [])

    def test_embedding_node_count_mismatch(self):
        nodes = build_nodes([node_record("a", "Lamp")])
        with self.assertRaises(ValueError):
            retrieve_ids("Lamp", nodes, np.zeros((2, 3)), FakeEmbeddingModel({}), settings())


if __name__ == "__main__":
    unittest.main()
