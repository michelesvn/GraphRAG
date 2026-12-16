"""Extract a graph snapshot, expand relevant nodes and construct schema context."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from .retrieval import Node, cypher_identifier


class GraphReader(Protocol):
    """Read interface shared by the Neo4j client and offline test doubles."""

    async def execute_read(
        self,
        query: str,
        parameters: Mapping[str, Any] | None = None,
        *,
        generated: bool = False,
    ) -> list[dict[str, Any]]:
        ...


@dataclass(frozen=True)
class GraphSnapshot:
    """Graph information extracted once at the beginning of a run."""

    raw_schema: list[dict[str, Any]]
    records: list[dict[str, Any]]
    degree_by_id: dict[str, int]
    properties: dict[str, list[str]]


async def load_graph(client: GraphReader) -> GraphSnapshot:
    """Read schema, nodes, degrees and property names from the graph.

    A node qualifies for subsequent expansion if its degree is at least the
    rounded mean degree, as in the original retrieval heuristic.
    """
    raw_schema = await client.execute_read("CALL db.schema.visualization()")
    records = await client.execute_read(
        "MATCH (n) RETURN elementId(n) AS id, labels(n) AS labels, "
        "properties(n) AS props ORDER BY id"
    )
    degree_records = await client.execute_read(
        "MATCH (n) OPTIONAL MATCH (n)-[r]-() "
        "RETURN elementId(n) AS id, count(r) AS degree"
    )

    degrees = {str(row["id"]): int(row["degree"]) for row in degree_records}
    mean_degree = round(sum(degrees.values()) / len(degrees)) if degrees else 0
    degree_by_id = {
        node_id: degree
        for node_id, degree in degrees.items()
        if degree >= mean_degree
    }

    # The complete property maps have already been retrieved. Aggregate their
    # keys by label instead of interpolating arbitrary labels into new queries.
    properties_by_label: dict[str, set[str]] = {}
    for entry in raw_schema:
        for node in entry.get("nodes", []):
            properties_by_label.setdefault(str(node["name"]), set())
    for record in records:
        for label in record["labels"]:
            properties_by_label.setdefault(label, set()).update(record["props"])
    properties = {
        label: sorted(keys) for label, keys in sorted(properties_by_label.items())
    }

    return GraphSnapshot(raw_schema, records, degree_by_id, properties)


async def expand_ids(
    client: GraphReader,
    core_ids: Sequence[str],
    degree_by_id: Mapping[str, int],
    depth: int,
) -> list[str]:
    """Preserve core nodes and selectively add neighbors within the graph depth.

    The depth is validated before insertion into the path pattern; node IDs
    themselves are passed as Cypher parameters. Expanded nodes must meet the
    precomputed degree threshold.
    """
    if not isinstance(depth, int) or isinstance(depth, bool) or depth < 0:
        raise ValueError("Graph expansion depth must be a non-negative integer.")
    core = list(dict.fromkeys(core_ids))
    if not core or depth == 0:
        return core
    query = (
        "MATCH (n) WHERE elementId(n) IN $core_ids\n"
        f"MATCH (n)-[*1..{depth}]-(m)\n"
        "RETURN DISTINCT elementId(m) AS id ORDER BY id"
    )
    records = await client.execute_read(query, {"core_ids": core})
    expanded = sorted({
        str(row["id"])
        for row in records
        if str(row["id"]) in degree_by_id
    })
    return list(dict.fromkeys(core + expanded))


def build_schema(snapshot: GraphSnapshot, selected_nodes: Sequence[Node]) -> str:
    """Describe labels, properties, example nodes and relationship directions."""
    examples_by_label: dict[str, list[str]] = {}
    unlabeled_examples: list[str] = []
    for node in selected_nodes:
        if not node.labels:
            unlabeled_examples.append(node.cypher)
        for label in node.labels:
            examples_by_label.setdefault(label, []).append(node.cypher)

    labels = set(snapshot.properties) | set(examples_by_label)
    relationships: set[tuple[str, str, str]] = set()
    for entry in snapshot.raw_schema:
        for node in entry.get("nodes", []):
            labels.add(str(node["name"]))
        # Neo4j Record.data() represents relationships as
        # (start-node property dict, type, end-node property dict).
        for start, rel_type, end in entry.get("relationships", []):
            start_label = str(start["name"])
            end_label = str(end["name"])
            labels.update((start_label, end_label))
            relationships.add((start_label, str(rel_type), end_label))

    lines: list[str] = []
    for label in sorted(labels):
        lines.append(f"## Node Type: {cypher_identifier(label)}")
        property_names = snapshot.properties.get(label, [])
        if property_names:
            property_list = ", ".join(cypher_identifier(name) for name in property_names)
            lines.append(f"- Has properties: {property_list}")
        else:
            lines.append("- Has no properties specified")

        examples = sorted(set(examples_by_label.get(label, [])))
        if examples:
            lines.append("- Example nodes:")
            lines.extend(f"  {example}" for example in examples)
        else:
            lines.append("- Example nodes: None found")
        lines.append("")

    if unlabeled_examples:
        lines.append("## Unlabeled node examples")
        lines.extend(f"- {example}" for example in sorted(set(unlabeled_examples)))
        lines.append("")

    if not labels and not unlabeled_examples:
        lines.extend(["No node types found.", ""])

    lines.append("## Relationships")
    if relationships:
        for start, rel_type, end in sorted(relationships):
            lines.append(
                f"- (:{cypher_identifier(start)})"
                f"-[:{cypher_identifier(rel_type)}]->"
                f"(:{cypher_identifier(end)})"
            )
    else:
        lines.append("- No relationships found.")

    return "\n".join(lines)
