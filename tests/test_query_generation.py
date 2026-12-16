"""Offline regression tests for query extraction, repair and result cleaning."""

from __future__ import annotations

import json
import unittest
from dataclasses import asdict

from graphrag.query_generation import (
    clean_records,
    execute_with_fallback,
    extract_cypher,
    format_context,
    neutralize_relationships,
    remove_return_properties,
    retain_match_return,
    strip_thinking,
)


class StatementError(Exception):
    code = "Neo.ClientError.Statement.SyntaxError"


class AuthorizationError(Exception):
    code = "Neo.ClientError.Security.Forbidden"


class UnsafeQueryError(ValueError):
    pass


class ResultLimitError(RuntimeError):
    pass


class FakeClient:
    def __init__(self, outcomes):
        self.outcomes = iter(outcomes)
        self.calls = []

    async def execute_read(self, query, parameters=None, *, generated=False):
        self.calls.append((query, generated))
        outcome = next(self.outcomes)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class ExtractionTests(unittest.TestCase):
    def test_extract_fenced_query_after_thinking(self):
        output = "<think>notes</think>\nHere is the query:\n```Cypher\nMATCH (n)\nRETURN n\n```"
        self.assertEqual(extract_cypher(output), "MATCH (n)\nRETURN n")

    def test_bare_query_and_untagged_fence(self):
        query = "// Retrieve devices\nMATCH (n) RETURN n;"
        self.assertEqual(extract_cypher(query), query)
        self.assertEqual(extract_cypher(f"```\n{query}\n```"), query)

    def test_thinking_removal(self):
        self.assertEqual(strip_thinking("answer <think>unfinished"), "answer")
        self.assertEqual(strip_thinking("<THINK>internal</THINK> answer"), "answer")

    def test_ambiguous_or_unrecognized_output(self):
        for output in (
            "The graph cannot answer.",
            "```cypher\nMATCH (n) RETURN n",
            "```cypher\nRETURN 1\n```\n```cypher\nRETURN 2\n```",
            "```python\nprint(1)\n```",
        ):
            with self.subTest(output=output), self.assertRaises(ValueError):
                extract_cypher(output)


class RepairTests(unittest.TestCase):
    def test_direction_repair_preserves_comments_and_strings(self):
        query = (
            '// (x)-[:R]->(y)\n'
            'MATCH (a {name: "x->y"})-[:R]->(b)<-[:S]-(c)-->(d)\n'
            'RETURN a'
        )
        self.assertEqual(
            neutralize_relationships(query),
            '// (x)-[:R]->(y)\n'
            'MATCH (a {name: "x->y"})-[:R]-(b)-[:S]-(c)--(d)\n'
            'RETURN a',
        )

    def test_return_projection_repair(self):
        query = "MATCH (a)--(b)\nreturn a.unknown, a.name, b.age, 'x.y' AS text"
        self.assertEqual(remove_return_properties(query), "MATCH (a)--(b)\nRETURN a, b")

    def test_last_resort_repair(self):
        query = "MATCH (n)\nWHERE n.name = 'Desk'\nRETURN n"
        self.assertEqual(retain_match_return(query), "MATCH (n)\nRETURN n")

    def test_multiline_return_projection(self):
        query = (
            "MATCH (facility:Facility)\n"
            "RETURN facility.name AS name,\n"
            "       facility.capacity AS capacity,\n"
            "       facility.area AS area"
        )
        self.assertEqual(
            remove_return_properties(query),
            "MATCH (facility:Facility)\nRETURN facility",
        )

    def test_inline_return_projection_preserves_suffix(self):
        query = (
            "MATCH (n) WHERE n.name = 'RETURN n.secret' "
            "RETURN n.state AS state, n.name AS name LIMIT 1;"
        )
        self.assertEqual(
            remove_return_properties(query),
            "MATCH (n) WHERE n.name = 'RETURN n.secret' RETURN n LIMIT 1;",
        )

    def test_last_resort_preserves_complete_multiline_clauses(self):
        query = (
            "MATCH (n:Device)-[:LOCATED_IN]->\n"
            "      (r:Room)\n"
            "WHERE r.name = 'MATCH (ignored)' AND\n"
            "      n.state = 'on'\n"
            "RETURN n.name AS name,\n"
            "       r.name AS room\n"
            "LIMIT 2"
        )
        self.assertEqual(
            retain_match_return(query),
            "MATCH (n:Device)-[:LOCATED_IN]->\n"
            "      (r:Room)\n"
            "RETURN n.name AS name,\n"
            "       r.name AS room",
        )

    def test_last_resort_recognizes_inline_clauses(self):
        self.assertEqual(
            retain_match_return("MATCH (n) WHERE n.name = 'Desk' RETURN n"),
            "MATCH (n)\nRETURN n",
        )

    def test_repairs_skip_compound_or_unsafe_structure(self):
        compound_queries = (
            "MATCH (n) RETURN n.name AS name UNION MATCH (m) RETURN m.name AS name",
            "MATCH (n) RETURN n.name; MATCH (m) RETURN m.name",
            "MATCH (n RETURN n.name",
        )
        for query in compound_queries:
            with self.subTest(query=query):
                self.assertEqual(remove_return_properties(query), query)
                self.assertEqual(retain_match_return(query), query)

        # Removing these binding clauses would leave unbound variables.
        for query in (
            "MATCH (n) WITH n.name AS name RETURN name",
            "UNWIND [1, 2] AS num MATCH (n) WHERE n.number = num RETURN n",
        ):
            self.assertEqual(retain_match_return(query), query)

        # ORDER BY may refer to a projection alias that would be discarded.
        query = "MATCH (n) RETURN n.name AS name ORDER BY name"
        self.assertEqual(remove_return_properties(query), query)

    def test_Null_records_and_nested_deduplication(self):
        records = [
            {"missing": None},
            {"node": {"name": "Room", "attributes": [None, "warm"]}, "missing": None},
            {"node": {"attributes": [None, "warm"], "name": "Room"}},
            {"active": False, "count": 0},
        ]
        expected = [
            {"node": {"name": "Room", "attributes": [None, "warm"]}},
            {"active": False, "count": 0},
        ]
        self.assertEqual(clean_records(records), expected)
        self.assertEqual(json.loads(format_context(records)), expected)


class ExecutionTests(unittest.IsolatedAsyncioTestCase):
    async def test_three_repairs_are_cumulative(self):
        query = (
            "MATCH (a)-[:R]->(b)\n"
            "WHERE b.name = 'Desk'\n"
            "RETURN b.unknown"
        )
        client = FakeClient([[], [], [], [{"name": "Desk"}, {"name": "Desk"}]])
        result = await execute_with_fallback(client, query)
        self.assertEqual(result.fallback, "match_return_only")
        self.assertEqual(result.query, "MATCH (a)-[:R]-(b)\nRETURN b")
        self.assertEqual(result.records, [{"name": "Desk"}])
        self.assertIsNone(result.error)
        self.assertEqual(
            [attempt.fallback for attempt in result.attempts],
            ["none", "relationship_direction", "return_properties", "match_return_only"],
        )
        self.assertEqual(
            [item[0] for item in client.calls],
            [
                query,
                "MATCH (a)-[:R]-(b)\nWHERE b.name = 'Desk'\nRETURN b.unknown",
                "MATCH (a)-[:R]-(b)\nWHERE b.name = 'Desk'\nRETURN b",
                "MATCH (a)-[:R]-(b)\nRETURN b",
            ],
        )
        self.assertTrue(all(generated for _, generated in client.calls))
        json.dumps(asdict(result), allow_nan=False)

    async def test_syntax_error_allows_repair(self):
        query = "MATCH (a)-[:R]->(b)\nRETURN b"
        client = FakeClient([StatementError("bad syntax"), [{"b": {"name": "Desk"}}]])
        result = await execute_with_fallback(client, query)
        self.assertEqual(result.fallback, "relationship_direction")
        self.assertIn("SyntaxError", result.attempts[0].error)
        self.assertIsNone(result.error)

    async def test_security_and_operational_failures_never_allow_repair(self):
        query = "MATCH (a)-[:R]->(b)\nRETURN b.unknown"
        for error in (
            UnsafeQueryError("unsafe"),
            AuthorizationError("permission denied"),
            ResultLimitError("too many records"),
            ConnectionError("connection failed"),
        ):
            with self.subTest(error=type(error).__name__):
                client = FakeClient([error])
                result = await execute_with_fallback(client, query)
                self.assertEqual(result.fallback, "none")
                self.assertEqual(result.records, [])
                self.assertIn(type(error).__name__, result.error)
                self.assertEqual(len(client.calls), 1)

    async def test_stop_if_a_repaired_query_is_rejected(self):
        client = FakeClient([[], UnsafeQueryError("rejected")])
        query = "MATCH (a)-[:R]->(b)\nRETURN b.unknown"
        result = await execute_with_fallback(client, query)
        self.assertEqual(result.fallback, "relationship_direction")
        self.assertEqual(result.error, "UnsafeQueryError")
        self.assertEqual(len(client.calls), 2)

    async def test_skip_redundant_repairs(self):
        client = FakeClient([[]])
        query = "MATCH (n) RETURN n"
        result = await execute_with_fallback(client, query)
        self.assertEqual(result.query, query)
        self.assertEqual(result.records, [])
        self.assertIsNone(result.error)
        self.assertEqual(len(client.calls), 1)

    async def test_success_without_repair(self):
        query = "MATCH (n) RETURN n"
        client = FakeClient([[{"a": 0, "b": False}, {"a": 0, "b": False}]])
        result = await execute_with_fallback(client, query)
        self.assertEqual(result.records, [{"a": 0, "b": False}])
        self.assertEqual(result.fallback, "none")
        self.assertEqual(len(client.calls), 1)


if __name__ == "__main__":
    unittest.main()
