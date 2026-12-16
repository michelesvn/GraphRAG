"""Shared graph question-answering pipeline for interactive and batch use."""

import logging
from dataclasses import dataclass, field

from .config import RetrievalSettings
from .graph import build_schema, expand_ids, load_graph
from .prompts import answer_messages, query_messages, rewrite_messages
from .query_generation import (
    execute_with_fallback,
    extract_cypher,
    format_context,
    strip_thinking,
)
from .retrieval import build_embeddings, build_nodes, retrieve_ids

logger = logging.getLogger(__name__)


@dataclass
class Answer:
    question: str
    goal: str
    answer: str
    cypher: str | None = None
    records: list[dict] = field(default_factory=list)
    fallback: str = "none"
    error: str | None = None
    core_node_count: int = 0
    expanded_node_count: int = 0


class GraphRAG:
    """Build a graph snapshot once, then answer natural-language questions.

    The clients and embedding model are injected to support offline testing.
    Reinitialize the pipeline when graph contents change.
    """

    def __init__(self, graph_client, llm_client, embedding_model, settings=None):
        self.graph_client = graph_client
        self.llm_client = llm_client
        self.embedding_model = embedding_model
        self.settings = settings or RetrievalSettings()
        self.snapshot = None
        self.nodes = []
        self.node_by_id = {}
        self.embeddings = None

    async def initialize(self) -> None:
        snapshot = await load_graph(self.graph_client)
        nodes = build_nodes(snapshot.records)
        if not nodes:
            raise ValueError("The graph is empty. Load a sample graph before running the pipeline.")
        embeddings = build_embeddings(nodes, self.embedding_model)
        self.snapshot = snapshot
        self.nodes = nodes
        self.node_by_id = {node.id: node for node in nodes}
        self.embeddings = embeddings
        logger.info("Indexed %d graph nodes", len(nodes))

    async def ask(self, question: str) -> Answer:
        if self.snapshot is None:
            raise RuntimeError("Initialize the pipeline before asking questions.")
        question = question.strip()
        if not question:
            raise ValueError("A question cannot be empty.")

        # Retrieve against the original question, not the rewritten goal.
        goal = strip_thinking(await self.llm_client.chat(rewrite_messages(question))).strip()
        goal = goal or question

        core_ids = retrieve_ids(
            question, self.nodes, self.embeddings, self.embedding_model, self.settings
        )
        expanded_ids = await expand_ids(
            self.graph_client,
            core_ids,
            self.snapshot.degree_by_id,
            self.settings.expansion_depth,
        )
        selected = [self.node_by_id[node_id] for node_id in expanded_ids if node_id in self.node_by_id]
        schema = build_schema(self.snapshot, selected)
        logger.debug("Retrieved %d core nodes, %d after expansion", len(core_ids), len(selected))

        output = await self.llm_client.chat(query_messages(goal, schema))
        response = Answer(
            question=question,
            goal=goal,
            answer="Can't answer",
            core_node_count=len(core_ids),
            expanded_node_count=len(selected),
        )

        try:
            cypher = extract_cypher(output)
        except ValueError:
            response.error = "No usable Cypher query was generated."
            return response
        response.cypher = cypher

        if cypher.strip().rstrip(";").strip().lower() == "return null as unavailable":
            return response

        result = await execute_with_fallback(self.graph_client, cypher)
        response.cypher = result.query
        response.records = result.records
        response.fallback = result.fallback
        response.error = result.error
        if result.error or not result.records:
            return response

        answer = await self.llm_client.chat(answer_messages(question, format_context(result.records)))
        response.answer = strip_thinking(answer).strip() or "Can't answer"
        return response
