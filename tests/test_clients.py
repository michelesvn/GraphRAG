"""Offline tests for generated-query validation and client behavior."""

import asyncio
import sys
import types
import unittest
from unittest.mock import patch

from graphrag.neo4j_client import (
    Neo4jClient,
    ResultLimitError,
    UnsafeQueryError,
    _collect_records,
    validate_read_query,
)
from graphrag.ollama_client import OllamaClient


class FakeRecord:
    def __init__(self, data):
        self._data = data

    def data(self):
        return self._data


async def fake_result(number):
    for index in range(number):
        yield FakeRecord({"index": index})


class QueryGuardTests(unittest.TestCase):
    def test_permitted_read_queries(self):
        permitted = [
            "MATCH (n) RETURN n",
            "OPTIONAL MATCH (n) RETURN count(n)",
            "WITH 1 AS x RETURN x;",
            "UNWIND [1, 2, 3] AS value RETURN value",
            "MATCH (n) WHERE n.name = 'CREATE; DELETE' RETURN n",
            'MATCH (n:`Set`) WHERE n.name = "Ana Maria" RETURN n.`set`',
            "// CREATE is used elsewhere\nMATCH (n) RETURN n",
            "MATCH (n) RETURN n; // End of statement",
        ]
        for query in permitted:
            with self.subTest(query=query):
                self.assertEqual(validate_read_query(query), query)

    def test_rejects_unsupported_or_potentially_mutating_queries(self):
        rejected = [
            "",
            "CREATE (n) RETURN n",
            "MATCH (n) DELETE n RETURN n",
            "MATCH (n) DETACH DELETE n RETURN n",
            "MATCH (n) SET n.x = 1 RETURN n",
            "MATCH (n) REMOVE n.x RETURN n",
            "MATCH (n) MERGE (m) RETURN n, m",
            "MATCH (n) CALL apoc.create.node([], {}) YIELD node RETURN node",
            "CALL db.labels() YIELD label RETURN label",
            "LOAD CSV FROM 'https://example.test/data' AS row RETURN row",
            "RETURN apoc.util.sleep(1000)",
            "USE system MATCH (n) RETURN n",
            "SHOW USERS",
            "MATCH (n) RETURN n; MATCH (m) DELETE m",
            "MATCH (n) RETURN n;;",
            "MATCH (n)",
            "MATCH (n) /* a block comment */ RETURN n",
            "MATCH (n) RETURN 'unterminated",
            "MATCH (n) RETURN `unterminated",
            "MATCH (n) \\u0043REATE (m) RETURN n",
            "RETURN 1 // comment\u2028 CREATE (n)",
        ]
        for query in rejected:
            with self.subTest(query=query):
                with self.assertRaises(UnsafeQueryError):
                    validate_read_query(query)


class RecordLimitTests(unittest.IsolatedAsyncioTestCase):
    async def test_bounded_result_is_complete(self):
        rows = await _collect_records(fake_result(2), 2)
        self.assertEqual(rows, [{"index": 0}, {"index": 1}])

    async def test_oversized_result_is_rejected(self):
        with self.assertRaises(ResultLimitError):
            await _collect_records(fake_result(3), 2)


class ClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_generated_statements_checked_and_internal_queries_allowed(self):
        calls = []

        class FakeTransaction:
            async def run(self, query, parameters):
                calls.append((query, parameters))
                return fake_result(2)

        class FakeSession:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *_args):
                pass

            async def execute_read(self, callback):
                return await callback(FakeTransaction())

        class FakeDriver:
            def session(self, **kwargs):
                self.session_options = kwargs
                return FakeSession()

            async def close(self):
                self.closed = True

            async def verify_connectivity(self):
                self.verified = True

        driver = FakeDriver()

        def mock_unit_of_work(timeout):
            self.assertEqual(timeout, 30)
            return lambda callback: callback

        dependency = types.SimpleNamespace(
            AsyncGraphDatabase=types.SimpleNamespace(driver=lambda *_a, **_kw: driver),
            unit_of_work=mock_unit_of_work,
        )
        with patch.dict(sys.modules, {"neo4j": dependency}):
            async with Neo4jClient("bolt://localhost", "demo", "demo") as client:
                await client.verify_connectivity()
                with self.assertRaises(UnsafeQueryError):
                    await client.execute_read("CALL db.labels() RETURN 1", generated=True)
                self.assertEqual(calls, [])
                await client.execute_read("CALL db.schema.visualization()")
                result = await client.execute_read(
                    "MATCH (n) WHERE n.name = $name RETURN n",
                    {"name": "Lamp"},
                    generated=True,
                )
                self.assertEqual(len(result), 2)
                self.assertEqual(calls[-1][1], {"name": "Lamp"})
                self.assertEqual(driver.session_options["default_access_mode"], "READ")
            self.assertTrue(driver.verified)
            self.assertTrue(driver.closed)

    async def test_ollama_uses_configured_host_and_model(self):
        class FakeOllama:
            def __init__(self, host, timeout):
                self.host = host
                self.timeout = timeout
                self.closed = False

            async def chat(self, **kwargs):
                self.kwargs = kwargs
                return {"message": {"content": "The lamp is off."}}

            async def close(self):
                self.closed = True

        with patch.dict(sys.modules, {"ollama": types.SimpleNamespace(AsyncClient=FakeOllama)}):
            async with OllamaClient("http://localhost:11434", "qwen3:4b", timeout=45) as client:
                messages = [{"role": "user", "content": "What is the lamp state?"}]
                self.assertEqual(await client.chat(messages), "The lamp is off.")
                self.assertEqual(client._client.host, "http://localhost:11434")
                self.assertEqual(client._client.timeout, 45)
                self.assertEqual(client._client.kwargs["model"], "qwen3:4b")
                self.assertEqual(client._client.kwargs["messages"], messages)
            self.assertTrue(client._client.closed)

    async def test_ollama_request_has_total_timeout(self):
        class FakeOllama:
            def __init__(self, host, timeout):
                self.cancelled = False
                self.closed = False

            async def chat(self, **kwargs):
                try:
                    await asyncio.Event().wait()
                finally:
                    self.cancelled = True

            async def aclose(self):
                self.closed = True

        with patch.dict(sys.modules, {"ollama": types.SimpleNamespace(AsyncClient=FakeOllama)}):
            with self.assertRaises(TimeoutError):
                async with OllamaClient("http://localhost:11434", "qwen3:4b", timeout=0.01) as client:
                    await client.chat([{"role": "user", "content": "State?"}])
            self.assertTrue(client._client.cancelled)
            self.assertTrue(client._client.closed)

    async def test_ollama_older_client_without_public_close_remains_compatible(self):
        class LegacyOllama:
            def __init__(self, host, timeout):
                self.timeout = timeout

            async def chat(self, **kwargs):
                return {"message": {"content": "ok"}}

        with patch.dict(sys.modules, {"ollama": types.SimpleNamespace(AsyncClient=LegacyOllama)}):
            async with OllamaClient("http://localhost:11434", "qwen3:4b") as client:
                self.assertEqual(client._client.timeout, 300.0)
                self.assertEqual(await client.chat([]), "ok")

    def test_invalid_ollama_timeout_is_rejected(self):
        dependency = types.SimpleNamespace(AsyncClient=lambda **kwargs: None)
        with patch.dict(sys.modules, {"ollama": dependency}):
            for timeout in (0, -1, float("inf"), float("nan")):
                with self.subTest(timeout=timeout):
                    with self.assertRaises(ValueError):
                        OllamaClient("http://localhost:11434", "qwen3:4b", timeout=timeout)


if __name__ == "__main__":
    unittest.main()
