"""Runtime configuration and the two original retrieval profiles."""

import os
from dataclasses import dataclass, field
from pathlib import Path


class ConfigurationError(ValueError):
    """An invalid local setting with a safe, actionable error message."""


@dataclass(frozen=True)
class RetrievalSettings:
    top_k_query: int = 3
    top_k_word: int = 2
    threshold_query: float = 0.50
    gap_query: float = 0.15
    threshold_word: float = 0.50
    gap_word: float = 0.15
    max_word_matches: int = 3
    expansion_depth: int = 2


def retrieval_profile(name: str = "standard") -> RetrievalSettings:
    """Return one of the two experimental retrieval configurations."""
    if name == "standard":
        return RetrievalSettings()
    if name == "broad":
        return RetrievalSettings(
            top_k_query=5,
            threshold_query=0.40,
            threshold_word=0.40,
            max_word_matches=5,
        )
    raise ValueError(f"Unknown retrieval profile: {name}")


@dataclass(frozen=True)
class Settings:
    neo4j_uri: str
    neo4j_user: str
    neo4j_password: str = field(repr=False)
    neo4j_database: str | None = None
    neo4j_timeout: float = 30.0
    neo4j_max_records: int = 1000
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "qwen3:4b"
    ollama_timeout: float = 300.0
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    retrieval: RetrievalSettings = field(default_factory=RetrievalSettings)

    @classmethod
    def from_env(cls, profile: str = "standard") -> "Settings":
        """Read project-local .env values; existing environment variables take precedence."""
        from dotenv import load_dotenv

        load_dotenv(Path(__file__).resolve().parent.parent / ".env")
        password = os.getenv("NEO4J_PASSWORD", "")
        if not password or password in {"change-me", "your-password", "your_neo4j_password", "replace_with_local_password"}:
            raise ConfigurationError("Set NEO4J_PASSWORD in .env to the password for your demo database.")
        uri = os.getenv("NEO4J_URI", "bolt://localhost:7687").strip()
        user = os.getenv("NEO4J_USER", "neo4j").strip()
        host = os.getenv("OLLAMA_HOST", "http://localhost:11434").strip()
        llm = os.getenv("OLLAMA_MODEL", "qwen3:4b").strip()
        embedding = os.getenv(
            "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
        ).strip()
        if not all((uri, user, host, llm, embedding)):
            raise ConfigurationError("Connection settings and model names cannot be empty.")
        try:
            timeout = float(os.getenv("NEO4J_TIMEOUT", "30"))
            limit = int(os.getenv("NEO4J_MAX_RECORDS", "1000"))
            ollama_timeout = float(os.getenv("OLLAMA_TIMEOUT", "300"))
        except ValueError as exc:
            raise ConfigurationError(
                "NEO4J_TIMEOUT and OLLAMA_TIMEOUT must be numbers; NEO4J_MAX_RECORDS must be an integer."
            ) from exc
        if not 0 < timeout <= 600 or not 1 <= limit <= 100000:
            raise ConfigurationError("Set a positive Neo4j timeout (at most 600 s) and record limit (1–100000).")
        if not 0 < ollama_timeout <= 3600:
            raise ConfigurationError("OLLAMA_TIMEOUT must be positive and at most 3600 seconds.")
        return cls(
            neo4j_uri=uri,
            neo4j_user=user,
            neo4j_password=password,
            neo4j_database=os.getenv("NEO4J_DATABASE", "").strip() or None,
            neo4j_timeout=timeout,
            neo4j_max_records=limit,
            ollama_host=host,
            ollama_model=llm,
            ollama_timeout=ollama_timeout,
            embedding_model=embedding,
            retrieval=retrieval_profile(profile),
        )
