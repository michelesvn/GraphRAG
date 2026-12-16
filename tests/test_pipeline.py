"""Offline checks for the shared question-answering orchestration."""

import unittest
from unittest.mock import AsyncMock, patch

import numpy as np

from graphrag.config import retrieval_profile
from graphrag.pipeline import GraphRAG


class FakeEmbeddingModel:
    def encode(self, texts, **kwargs):
        return np.array([[1.0, 0.0] for _ in texts])


class PipelineTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.graph = AsyncMock()
        self.graph.execute_read.return_value = [{"state": "on"}]
        self.llm = AsyncMock()
        self.pipeline = GraphRAG(
            self.graph, self.llm, FakeEmbeddingModel(), retrieval_profile("standard")
        )
        self.snapshot = type("Snapshot", (), {
            "records": [
                {"id": "1", "labels": ["Device"],
                 "props": {"name": "Lamp", "state": "on"}},
            ],
            "degree_by_id": {"1": 1},
        })()
        with patch("graphrag.pipeline.load_graph", new=AsyncMock(return_value=self.snapshot)):
            await self.pipeline.initialize()

    async def ask(self, outputs):
        self.llm.chat.side_effect = outputs
        with (
            patch("graphrag.pipeline.expand_ids", new=AsyncMock(return_value=["1"])),
            patch("graphrag.pipeline.build_schema", return_value="Device(name, state)"),
        ):
            return await self.pipeline.ask("Is the lamp on?")

    async def test_complete_pipeline(self):
        answer = await self.ask([
            "Create a query that retrieves the state of Lamp.",
            "```cypher\nMATCH (d:Device {name: 'Lamp'}) RETURN d.state AS state\n```",
            "The lamp is on.",
        ])
        self.assertEqual(answer.answer, "The lamp is on.")
        self.assertEqual(answer.records, [{"state": "on"}])
        self.assertEqual(answer.core_node_count, 1)
        self.assertEqual(answer.expanded_node_count, 1)
        self.assertEqual(self.llm.chat.await_count, 3)
        self.graph.execute_read.assert_awaited_once_with(answer.cypher, generated=True)
        self.assertIn("state", self.llm.chat.call_args.args[0][-1]["content"])

    async def test_unavailable_sentinel_skips_query(self):
        answer = await self.ask([
            "Create a query that retrieves the requested data.",
            "```cypher\nRETURN null AS unavailable\n```",
        ])
        self.assertEqual(answer.answer, "Can't answer")
        self.graph.execute_read.assert_not_awaited()

    async def test_invalid_query_output(self):
        answer = await self.ask(["Goal", "I'm not able to generate a query."])
        self.assertEqual(answer.answer, "Can't answer")
        self.assertIsNotNone(answer.error)
        self.graph.execute_read.assert_not_awaited()

    async def test_empty_results_skip_answer_generation(self):
        self.graph.execute_read.return_value = []
        answer = await self.ask(["Goal", "MATCH (d:Device) RETURN d"])
        self.assertEqual(answer.answer, "Can't answer")
        self.assertEqual(answer.records, [])
        self.assertEqual(self.llm.chat.await_count, 2)

    async def test_uninitialized_pipeline(self):
        pipeline = GraphRAG(self.graph, self.llm, FakeEmbeddingModel())
        with self.assertRaises(RuntimeError):
            await pipeline.ask("question")

    async def test_empty_graph_rejected(self):
        self.snapshot.records = []
        pipeline = GraphRAG(self.graph, self.llm, FakeEmbeddingModel())
        with patch("graphrag.pipeline.load_graph", new=AsyncMock(return_value=self.snapshot)):
            with self.assertRaises(ValueError):
                await pipeline.initialize()


if __name__ == "__main__":
    unittest.main()
