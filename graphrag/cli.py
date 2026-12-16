"""Shared command-line helpers."""

import argparse
import logging
from contextlib import asynccontextmanager

from .config import ConfigurationError, Settings
from .neo4j_client import Neo4jClient
from .ollama_client import OllamaClient


def add_common_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--retrieval-profile", choices=("standard", "broad"), default="standard",
        help="Semantic retrieval configuration (default: standard).",
    )
    parser.add_argument(
        "--verbose", action="store_true",
        help="Show generated Cypher and retrieved records. Use only with non-sensitive data.",
    )


def configure_logging(verbose: bool) -> None:
    # Do not enable third-party HTTP/driver debug output, which can include data.
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
    logging.getLogger("graphrag").setLevel(logging.INFO if verbose else logging.WARNING)


@asynccontextmanager
async def open_pipeline(profile: str):
    settings = Settings.from_env(profile)

    from sentence_transformers import SentenceTransformer
    from .pipeline import GraphRAG

    async with Neo4jClient(
        settings.neo4j_uri,
        settings.neo4j_user,
        settings.neo4j_password,
        database=settings.neo4j_database,
        timeout=settings.neo4j_timeout,
        max_records=settings.neo4j_max_records,
    ) as graph_client:
        await graph_client.verify_connectivity()
        model = SentenceTransformer(settings.embedding_model)
        async with OllamaClient(
            settings.ollama_host, settings.ollama_model, timeout=settings.ollama_timeout
        ) as llm:
            pipeline = GraphRAG(graph_client, llm, model, settings.retrieval)
            await pipeline.initialize()
            yield pipeline


def fallback_notice(fallback: str | None) -> str | None:
    """Warn when query repairs may have broadened the evidence."""
    if fallback and fallback != "none":
        return f"Query fallback used ({fallback}): results may be less precise."
    return None


def startup_error(error: Exception) -> str:
    """Describe common local problems without printing connection details."""
    if isinstance(error, ConfigurationError):
        return str(error)
    if isinstance(error, ModuleNotFoundError):
        return "Install the project dependencies with pip install -r requirements.txt."
    if isinstance(error, TimeoutError):
        return "A request timed out. Check the local services and configured timeouts."
    return (
        f"Unable to run GraphRAG ({type(error).__name__}). "
        "Check .env, Neo4j connectivity, the sample graph and Ollama."
    )
