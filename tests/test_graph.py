"""Offline checks for graph extraction, traversal and schema rendering."""

import unittest

from graphrag.graph import build_schema, expand_ids, load_graph
from graphrag.retrieval import build_nodes


class FakeReader:
    def __init__(self, schema, nodes, degrees, expanded=()):
        self.schema = schema
        self.nodes = nodes
        self.degrees = degrees
        self.expanded = expanded
        self.calls = []

    async def execute_read(self, query, parameters=None, *, generated=False):
        self.calls.append((query, parameters, generated))
        if query.startswith("CALL "):
            return self.schema
        if "properties(n)" in query:
            return self.nodes
        if "count(r)" in query:
            return self.degrees
        if "$core_ids" in query:
            return self.expanded
        raise AssertionError("Unexpected query.")


class GraphTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.reader = FakeReader(
            schema=[{
                "nodes": [{"name": "Room"}, {"name": "Light"}],
                "relationships": [({"name": "Light"}, "LOCATED_IN", {"name": "Room"})],
            }],
            nodes=[
                {"id": "room-A", "labels": ["Room"], "props": {"name": "Kitchen"}},
                {
                    "id": "light-A",
                    "labels": ["Light", "Device"],
                    "props": {"name": "Desk lamp", "state": "off"},
                },
                {"id": "room-B", "labels": ["Room"], "props": {"name": "Hall"}},
            ],
            degrees=[
                {"id": "room-A", "degree": 3},
                {"id": "light-A", "degree": 1},
                {"id": "room-B", "degree": 2},
            ],
            expanded=[{"id": "room-A"}, {"id": "light-A"}, {"id": "room-B"}],
        )

    async def test_graph_snapshot(self):
        snapshot = await load_graph(self.reader)
        self.assertEqual(len(snapshot.records), 3)
        self.assertEqual(snapshot.degree_by_id, {"room-A": 3, "room-B": 2})
        self.assertEqual(snapshot.properties["Light"], ["name", "state"])
        self.assertEqual(snapshot.properties["Device"], ["name", "state"])
        self.assertEqual(snapshot.properties["Room"], ["name"])

    async def test_expansion_uses_parameters_and_preserves_core(self):
        snapshot = await load_graph(self.reader)
        core = ["light-A", "light-A"]
        expanded = await expand_ids(self.reader, core, snapshot.degree_by_id, 2)
        self.assertEqual(expanded, ["light-A", "room-A", "room-B"])
        query, parameters, generated = self.reader.calls[-1]
        self.assertNotIn("light-A", query)
        self.assertIn("[*1..2]", query)
        self.assertEqual(parameters, {"core_ids": ["light-A"]})
        self.assertFalse(generated)

    async def test_expansion_with_no_core_or_depth(self):
        self.assertEqual(await expand_ids(self.reader, [], {}, 2), [])
        self.assertEqual(await expand_ids(self.reader, ["x"], {}, 0), ["x"])
        self.assertEqual(self.reader.calls, [])
        with self.assertRaises(ValueError):
            await expand_ids(self.reader, ["x"], {}, -1)

    async def test_schema_includes_all_labels_and_relationships(self):
        snapshot = await load_graph(self.reader)
        nodes = build_nodes(snapshot.records)
        chosen = [node for node in nodes if node.id == "light-A"]
        description = build_schema(snapshot, chosen)
        self.assertIn("## Node Type: Device", description)
        self.assertIn("## Node Type: Light", description)
        self.assertIn("name, state", description)
        self.assertIn('name: "Desk lamp"', description)
        self.assertIn("(:Light)-[:LOCATED_IN]->(:Room)", description)

    async def test_empty_graph(self):
        snapshot = await load_graph(FakeReader([], [], []))
        self.assertFalse(snapshot.records)
        self.assertFalse(snapshot.degree_by_id)
        self.assertIn("No node types found.", build_schema(snapshot, []))


if __name__ == "__main__":
    unittest.main()
