"""Asynchronous database access with a conservative generated-query guard."""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from typing import Any


class UnsafeQueryError(ValueError):
    """The generated statement is outside the permitted read-query subset."""


class ResultLimitError(RuntimeError):
    """A generated query returned more records than the configured maximum."""


# Reject write clauses, database administration, procedure calls and external
# data loading. This lexical filter intentionally accepts only a subset of
# Cypher; it is not a parser or a substitute for database permissions.
_FORBIDDEN_WORDS = {
    "ALTER", "CALL", "CREATE", "DELETE", "DETACH", "DROP", "FOREACH",
    "GRANT", "REVOKE", "DENY", "LOAD", "MERGE", "REMOVE", "SET", "USE",
    "SHOW", "TERMINATE", "START", "STOP", "RENAME", "ENABLE", "DISABLE",
    "COMMIT", "TRANSACTION", "TRANSACTIONS", "DEALLOCATE", "ALLOCATE",
    "REALLOCATE", "INSERT", "FINISH", "PROFILE", "EXPLAIN", "CYPHER",
    "ROLLBACK",
}
_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def _query_tokens(query: str) -> list[str]:
    """Read code tokens while ignoring quoted values and line comments."""
    tokens: list[str] = []
    position = 0
    while position < len(query):
        character = query[position]
        if character in " \t\r\n":
            position += 1
            continue
        if query.startswith("//", position):
            position += 2
            start = position
            while position < len(query) and query[position] not in "\r\n":
                position += 1
            comment = query[start:position]
            if any(
                char == "\\" or (not char.isprintable() and char != "\t")
                for char in comment
            ):
                raise UnsafeQueryError("Unsupported escape or control character in comment.")
            continue
        if query.startswith("/*", position):
            raise UnsafeQueryError("Block comments are not supported in generated queries.")
        if character in "'\"`":
            quote = character
            position += 1
            while position < len(query):
                current = query[position]
                if current == "\\" and quote != "`":
                    position += 2
                    continue
                if current == "\\" and quote == "`":
                    raise UnsafeQueryError("Escaped identifier is not supported.")
                if current == quote:
                    if (
                        quote == "`"
                        and position + 1 < len(query)
                        and query[position + 1] == "`"
                    ):
                        position += 2
                        continue
                    position += 1
                    break
                position += 1
            else:
                raise UnsafeQueryError("Unterminated quoted value or identifier.")
            tokens.append("@identifier" if quote == "`" else "@literal")
            continue
        word = _WORD.match(query, position)
        if word:
            tokens.append(word.group().upper())
            position = word.end()
            continue
        if character == "\\" or not character.isascii() or not character.isprintable():
            raise UnsafeQueryError("Unsupported character outside a quoted value.")
        tokens.append(character)
        position += 1
    return tokens


def validate_read_query(query: str) -> str:
    """Reject generated statements outside the conservative read-only subset.

    The query may contain one optional trailing semicolon. Names containing
    reserved words can be quoted with backticks. Use a disposable demo database
    or a database account with strictly read-only privileges independently of
    this check.
    """
    if not isinstance(query, str) or not query.strip():
        raise UnsafeQueryError("Expected a non-empty Cypher query.")

    tokens = _query_tokens(query)
    if tokens and tokens[-1] == ";":
        tokens.pop()
    if not tokens or ";" in tokens:
        raise UnsafeQueryError("Expected exactly one Cypher statement.")
    if tokens[0] == "OPTIONAL":
        valid_start = tokens[:2] == ["OPTIONAL", "MATCH"]
    else:
        valid_start = tokens[0] in {"MATCH", "WITH", "UNWIND", "RETURN"}
    if not valid_start or "RETURN" not in tokens:
        raise UnsafeQueryError("The generated statement must be a read query with RETURN.")

    prohibited = _FORBIDDEN_WORDS.intersection(tokens)
    if prohibited:
        raise UnsafeQueryError(f"Unsupported Cypher keyword: {sorted(prohibited)[0]}.")
    # Qualified calls include third-party and administrative functions that
    # should never be selected automatically by the language model.
    for index in range(len(tokens) - 2):
        if tokens[index] == "." and tokens[index + 2] == "(":
            raise UnsafeQueryError("Qualified function calls are not supported.")

    return query.strip()


async def _collect_records(result: Any, maximum: int | None) -> list[dict[str, Any]]:
    """Collect records, rejecting rather than silently truncating excess rows."""
    records: list[dict[str, Any]] = []
    async for record in result:
        if maximum is not None and len(records) >= maximum:
            raise ResultLimitError(f"Query exceeded the {maximum}-record limit.")
        records.append(record.data())
    return records


class Neo4jClient:
    """Reuse one asynchronous Neo4j driver for a graph question-answering run."""

    def __init__(
        self,
        uri: str,
        user: str,
        password: str,
        database: str | None = None,
        timeout: float = 30,
        max_records: int = 1000,
    ) -> None:
        from neo4j import AsyncGraphDatabase

        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("Query timeout must be a positive finite number.")
        if not isinstance(max_records, int) or isinstance(max_records, bool) or max_records <= 0:
            raise ValueError("The maximum record count must be a positive integer.")
        self._driver = AsyncGraphDatabase.driver(uri, auth=(user, password))
        self.database = database
        self.timeout = timeout
        self.max_records = max_records

    async def __aenter__(self) -> Neo4jClient:
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        await self.close()

    async def close(self) -> None:
        """Release the driver and its connection pool."""
        await self._driver.close()

    async def verify_connectivity(self) -> None:
        """Check that the configured server is reachable."""
        await self._driver.verify_connectivity()

    async def execute_read(
        self,
        query: str,
        parameters: Mapping[str, Any] | None = None,
        *,
        generated: bool = False,
    ) -> list[dict[str, Any]]:
        """Run a managed read transaction, propagating database errors.

        Internal schema and traversal statements are authored by the application.
        LLM-generated statements must pass the lexical guard on every execution
        attempt, including fallbacks.
        """
        from neo4j import unit_of_work

        if generated:
            query = validate_read_query(query)

        @unit_of_work(timeout=self.timeout)
        async def run(transaction: Any) -> list[dict[str, Any]]:
            result = await transaction.run(query, dict(parameters or {}))
            return await _collect_records(result, self.max_records if generated else None)

        # READ is a transaction-routing mode, not a complete authorization
        # system. Configure a separate database account with read permissions.
        async with self._driver.session(
            database=self.database, default_access_mode="READ"
        ) as session:
            return await session.execute_read(run)
