"""Exercise the full pipeline against an in-memory test double."""

import unittest

import numpy as np

from graphrag.pipeline import GraphRAG


class GraphFixture:
    async def execute_read(self, query, parameters=None, *, generated=False):
        if generated:
            if "Lamp" not in query:
                raise AssertionError("Unexpected query")
            return [{"state": "on"}]
        if query.startswith("CALL db.schema.visualization"):
            return [{
                "nodes": [{"name": "Device"}, {"name": "Room"}],
                "relationships": [({"name": "Device"}, "LOCATED_IN", {"name": "Room"})],
            }]
        if "properties(n) AS props" in query:
            return [
                {"id": "1", "labels": ["Device"],
                 "props": {"name": "Lamp", "state": "on"}},
                {"id": "2", "labels": ["Room"], "props": {"name": "Study"}},
            ]
        if "count(r) AS degree" in query:
            return [{"id": "1", "degree": 1}, {"id": "2", "degree": 1}]
        if "$core_ids" in query:
            if not parameters["core_ids"]:
                raise AssertionError("No core nodes")
            return [{"id": "2"}]
        raise AssertionError("Unexpected internal graph query")


class EmbeddingFixture:
    def encode(self, texts, **kwargs):
        return np.array([[1.0, 0.0] if "lamp" in text.lower() else [0.0, 1.0]
                         for text in texts])


class LanguageModelFixture:
    def __init__(self):
        self.calls = 0

    async def chat(self, messages):
        self.calls += 1
        request = messages[-1]["content"]
        if self.calls == 1:
            return "Create a query that retrieves the state of Lamp."
        if self.calls == 2:
            assert "LOCATED_IN" in request and "Lamp" in request
            return '```cypher\nMATCH (d:Device {name: "Lamp"}) RETURN d.state AS state\n```'
        if self.calls == 3:
            assert '"state": "on"' in request
            return "The lamp is on."
        raise AssertionError("Unexpected model call")


class WorkflowTests(unittest.IsolatedAsyncioTestCase):
    async def test_full_workflow(self):
        graph, llm = GraphFixture(), LanguageModelFixture()
        pipeline = GraphRAG(graph, llm, EmbeddingFixture())
        await pipeline.initialize()
        result = await pipeline.ask("Is the lamp on?")
        self.assertEqual(result.answer, "The lamp is on.")
        self.assertEqual(result.records, [{"state": "on"}])
        self.assertEqual(result.expanded_node_count, 2)
        self.assertEqual(llm.calls, 3)


if __name__ == "__main__":
    unittest.main()
