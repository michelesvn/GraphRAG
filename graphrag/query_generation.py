"""Extract model-generated Cypher and apply the original query-repair stages."""

from __future__ import annotations

import json
import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol


class QueryClient(Protocol):
    async def execute_read(
        self, query: str, parameters: dict | None = None, *, generated: bool = False
    ) -> list[dict[str, Any]]: ...


@dataclass
class QueryAttempt:
    """Outcome of an individual query execution."""

    query: str
    fallback: str
    record_count: int
    error: str | None = None


@dataclass
class QueryResult:
    """Execution result, including any query-repair strategy used."""

    query: str
    records: list[dict[str, Any]] = field(default_factory=list)
    fallback: str = "none"
    error: str | None = None
    attempts: list[QueryAttempt] = field(default_factory=list)


def strip_thinking(text: str) -> str:
    """Remove hidden model reasoning, including an incomplete trailing block."""
    cleaned = re.sub(r"<think\b[^>]*>.*?</think\s*>", "", text, flags=re.I | re.S)
    return re.sub(r"<think\b[^>]*>.*\Z", "", cleaned, flags=re.I | re.S).strip()


def _mask_non_code(query: str) -> str:
    """Blank quoted text and comments while preserving character positions.

    The mask is only used to locate candidate repairs. Query authorization is
    handled independently by the database client.
    """
    masked = list(query)
    i = 0

    def blank(start: int, end: int) -> None:
        for index in range(start, end):
            if masked[index] not in {"\n", "\r"}:
                masked[index] = " "

    while i < len(query):
        start = i
        char = query[i]
        if query.startswith("//", i):
            newline = query.find("\n", i + 2)
            i = len(query) if newline == -1 else newline
        elif query.startswith("/*", i):
            closing = query.find("*/", i + 2)
            i = len(query) if closing == -1 else closing + 2
        elif char in {"'", '"', "`"}:
            i += 1
            while i < len(query):
                if query[i] == "\\":
                    i = min(i + 2, len(query))
                elif query[i] == char:
                    if i + 1 < len(query) and query[i + 1] == char:
                        i += 2
                    else:
                        i += 1
                        break
                else:
                    i += 1
        else:
            i += 1
            continue
        blank(start, i)
    return "".join(masked)


_QUERY_START = re.compile(r"(?:OPTIONAL\s+MATCH|MATCH|WITH|UNWIND|RETURN)\b", re.I)


def extract_cypher(llm_output: str) -> str:
    """Return one Cypher block or a plausibly formatted bare read query.

    Refuse ambiguous or incomplete fenced output instead of sending prose to
    Neo4j. The database client still validates every extracted query.
    """
    cleaned = strip_thinking(llm_output)
    # Accept a language-tagged Cypher fence, or an untagged code fence.
    fences = list(re.finditer(r"```(.*?)```", cleaned, flags=re.S))
    if fences:
        if len(fences) != 1 or cleaned.count("```") != 2:
            raise ValueError("Expected exactly one complete Cypher code block.")
        content = fences[0].group(1).lstrip()
        candidate = re.sub(r"^cypher\b\s*", "", content, count=1, flags=re.I)
    elif "```" in cleaned:
        raise ValueError("The generated Cypher code block is incomplete.")
    else:
        candidate = cleaned
    candidate = candidate.strip()
    if not _QUERY_START.match(_mask_non_code(candidate).lstrip()):
        raise ValueError("The model did not return a recognizable read query.")
    return candidate


def neutralize_relationships(query: str) -> str:
    """Remove relationship direction arrows from a graph pattern.

    Repeated and untyped relationships are supported. Quoted values and
    comments are not modified.
    """
    masked = _mask_non_code(query)
    forward = re.compile(r"(?<=\))\s*-\s*(?:\[[^\[\]]*\]\s*)?-(>)(?=\s*\()")
    reverse = re.compile(r"(?<=\))\s*(<)-\s*(?:\[[^\[\]]*\]\s*)?-(?=\s*\()")
    arrows = {
        match.start(1)
        for regex in (forward, reverse)
        for match in regex.finditer(masked)
    }
    return "".join(char for index, char in enumerate(query) if index not in arrows)


# Identify complete top-level clauses without trying to interpret Cypher
# expressions. This is intentionally a small grammar subset for the repair
# heuristics; the database client validates every generated candidate separately.
_CLAUSE_OR_DELIMITER = re.compile(
    r"\b(?:OPTIONAL\s+MATCH|ORDER\s+BY|UNION(?:\s+(?:ALL|DISTINCT))?"
    r"|MATCH|WHERE|WITH|UNWIND|RETURN|SKIP|LIMIT)\b|[()\[\]{};]",
    re.I,
)


def _clause_spans(query: str) -> tuple[list[tuple[str, int, int]], int] | None:
    """Locate recognized clauses outside quotes, comments and nested expressions.

    Return the clause names and keyword offsets, plus the statement end. Skip
    unbalanced expressions, multi-statement input and unknown outer forms.
    This is not a Cypher parser.
    """
    masked = _mask_non_code(query)
    clauses: list[tuple[str, int, int]] = []
    delimiters: list[str] = []
    closing = {")": "(", "]": "[", "}": "{"}
    statement_end = len(query)

    for match in _CLAUSE_OR_DELIMITER.finditer(masked):
        token = match.group()
        if token in {"(", "[", "{"}:
            delimiters.append(token)
        elif token in closing:
            if not delimiters or delimiters.pop() != closing[token]:
                return None
        elif token == ";":
            if delimiters or masked[match.end():].strip():
                return None
            statement_end = match.start()
        elif not delimiters:
            # Words following a dot, colon or dollar sign are not clauses.
            prefix = masked[:match.start()].rstrip()
            if prefix.endswith((".", ":", "$")):
                continue
            name = " ".join(token.upper().split())
            clauses.append((name, match.start(), match.end()))

    if delimiters or not clauses or masked[:clauses[0][1]].strip():
        return None
    if clauses[0][0] not in {"MATCH", "OPTIONAL MATCH", "WITH", "UNWIND", "RETURN"}:
        return None
    return clauses, statement_end


def remove_return_properties(query: str) -> str:
    """Replace dotted property projections with their node or relation aliases.

    Work on the complete RETURN projection, including the same-line and
    multiline forms. Skip compound queries and ORDER BY (which can refer to
    projection aliases that the repair would remove).
    """
    parsed = _clause_spans(query)
    if parsed is None:
        return query
    clauses, statement_end = parsed
    returns = [index for index, clause in enumerate(clauses) if clause[0] == "RETURN"]
    if len(returns) != 1 or any(
        name.startswith("UNION") or name == "ORDER BY" for name, _, _ in clauses
    ):
        return query

    index = returns[0]
    _, start, keyword_end = clauses[index]
    following = clauses[index + 1:]
    if any(name not in {"SKIP", "LIMIT"} for name, _, _ in following):
        return query
    end = following[0][1] if following else statement_end
    mask = _mask_non_code(query)[keyword_end:end]
    aliases = list(dict.fromkeys(re.findall(r"\b([A-Za-z_]\w*)\s*\.", mask)))
    if not aliases:
        return query
    original = query[start:end]
    spacing = original[len(original.rstrip()):]
    if following and not spacing:
        spacing = " "
    return query[:start] + "RETURN " + ", ".join(aliases) + spacing + query[end:]


def retain_match_return(query: str) -> str:
    """Keep complete MATCH and RETURN clauses, including multiline patterns.

    The last-resort repair may discard useful filters and must be treated as
    less reliable than an unmodified query. Do not remove WITH, UNWIND, or
    UNION clauses: doing so can break variable bindings or compound queries.
    """
    parsed = _clause_spans(query)
    if parsed is None:
        return query
    clauses, statement_end = parsed
    keep = {"MATCH", "OPTIONAL MATCH", "RETURN"}
    discard = {"WHERE", "ORDER BY", "SKIP", "LIMIT"}
    if any(name not in keep | discard for name, _, _ in clauses):
        return query
    returns = [index for index, clause in enumerate(clauses) if clause[0] == "RETURN"]
    if len(returns) != 1:
        return query
    index = returns[0]
    if not any(name in {"MATCH", "OPTIONAL MATCH"} for name, _, _ in clauses[:index]):
        return query
    if any(name in keep or name == "WHERE" for name, _, _ in clauses[index + 1:]):
        return query
    if all(name in keep for name, _, _ in clauses):
        return query

    kept = []
    for index, (name, start, _) in enumerate(clauses):
        if name in keep:
            end = clauses[index + 1][1] if index + 1 < len(clauses) else statement_end
            kept.append(query[start:end].rstrip())
    return "\n".join(kept) + query[statement_end:]


def _json_value(value: Any) -> Any:
    """Convert returned values to JSON-compatible data without dropping fields."""
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else str(value)
    if isinstance(value, Mapping):
        return {str(key): _json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_value(item) for item in value]
    if isinstance(value, (set, frozenset)):
        return sorted(
            (_json_value(item) for item in value),
            key=lambda item: json.dumps(item, sort_keys=True, ensure_ascii=False),
        )
    if isinstance(value, bytes):
        return value.hex()
    # Temporal and other Neo4j driver types have readable string representations.
    return str(value)


def clean_records(records: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Remove empty projections and deduplicate even nested result objects.

    Top-level null fields are omitted, as in the original implementation.
    Nested nulls and array order are preserved because they may carry meaning.
    """
    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in records:
        cleaned = {str(key): _json_value(value) for key, value in row.items() if value is not None}
        if not cleaned:
            continue
        identity = json.dumps(cleaned, sort_keys=True, ensure_ascii=False, allow_nan=False)
        if identity not in seen:
            seen.add(identity)
            result.append(cleaned)
    return result


def format_context(records: Sequence[Mapping[str, Any]]) -> str:
    """Serialize retrieved graph information for the answer-generation prompt."""
    return json.dumps(clean_records(records), ensure_ascii=False, indent=2, allow_nan=False)


_REPAIRS = (
    ("relationship_direction", neutralize_relationships),
    ("return_properties", remove_return_properties),
    ("match_return_only", retain_match_return),
)

# Do not retry failed security checks, missing permissions, connection errors,
# timeouts, resource limits or other operational failures as query repairs.
_REPAIRABLE_ERRORS = frozenset({
    "Neo.ClientError.Statement.SyntaxError",
    "Neo.ClientError.Statement.SemanticError",
    "Neo.ClientError.Statement.TypeError",
})


def _error_description(error: Exception) -> str:
    """Describe errors without including raw statements or connection details."""
    code = getattr(error, "code", None)
    if isinstance(code, str) and re.fullmatch(r"Neo\.[A-Za-z0-9.]+", code):
        return f"{type(error).__name__} ({code})"
    return type(error).__name__


async def execute_with_fallback(client: QueryClient, query: str) -> QueryResult:
    """Try the generated query, then its three cumulative repairs when needed.

    Every distinct candidate goes through the client's generated-query checks.
    Only empty results and known statement errors allow repair; all other
    failures stop without attempting a weaker query. Unchanged repairs are
    skipped to avoid redundant database calls.
    """
    candidate = query.strip()
    attempts: list[QueryAttempt] = []
    visited: set[str] = set()
    final_error: str | None = None
    last_query, last_stage = candidate, "none"

    for stage, repair in (("none", lambda value: value), *_REPAIRS):
        candidate = repair(candidate).strip()
        if not candidate or candidate in visited:
            continue
        visited.add(candidate)
        last_query, last_stage = candidate, stage
        try:
            records = clean_records(await client.execute_read(candidate, generated=True))
        except Exception as error:
            final_error = _error_description(error)
            attempts.append(QueryAttempt(candidate, stage, 0, final_error))
            if getattr(error, "code", None) not in _REPAIRABLE_ERRORS:
                break
        else:
            final_error = None
            attempts.append(QueryAttempt(candidate, stage, len(records)))
            if records:
                return QueryResult(candidate, records, stage, attempts=attempts)
    if not attempts:
        final_error = "Empty query"
    return QueryResult(last_query, fallback=last_stage, error=final_error, attempts=attempts)
