"""Run a question dataset and compare answers with reference responses."""

import argparse
import asyncio
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

from graphrag.cli import (
    add_common_arguments, configure_logging, fallback_notice, open_pipeline, startup_error,
)

DEFAULT_DATASET = Path(__file__).resolve().parent / "examples" / "sample_queries.json"


class DatasetError(ValueError):
    """A missing or invalid evaluation dataset."""


def load_dataset(path: Path) -> list[dict]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise DatasetError("Cannot read the dataset. Specify an existing UTF-8 JSON file.") from exc
    if not isinstance(data, list) or not data:
        raise DatasetError("The dataset must be a non-empty list of question/reference pairs.")
    for item in data:
        if (not isinstance(item, dict)
                or not isinstance(item.get("query"), str)
                or not item["query"].strip()
                or not isinstance(item.get("output"), str)):
            raise DatasetError("Every dataset entry must contain query and output strings.")
    return data


async def run(args) -> int:
    dataset = load_dataset(args.dataset)
    started = time.perf_counter()
    results = []
    failures = 0
    async with open_pipeline(args.retrieval_profile) as pipeline:
        for i, item in enumerate(dataset, start=1):
            print(f"\n[{i}/{len(dataset)}] {item['query']}")
            try:
                response = await pipeline.ask(item["query"])
                row = asdict(response)
                if response.error:
                    failures += 1
            except Exception as exc:
                # A failed question should not invalidate the entire evaluation.
                failures += 1
                row = {
                    "question": item["query"],
                    "answer": "Can't answer",
                    "error": type(exc).__name__,
                }
            row["id"] = item.get("id", i)
            row["expected_answer"] = item["output"]
            results.append(row)
            print(f"Generated: {row['answer']}")
            print(f"Reference: {row['expected_answer']}")
            notice = fallback_notice(row.get("fallback"))
            if notice:
                print(notice, file=sys.stderr)
            if row.get("error"):
                print(f"Query status: {row['error']}")
            if args.verbose:
                print(f"Cypher: {row.get('cypher')}")
                print(f"Fallback: {row.get('fallback')}")
                print(f"Records: {row.get('records')}")

    elapsed = time.perf_counter() - started
    print(f"\nCompleted {len(results)} questions in {elapsed:.2f} seconds; {failures} execution/generation errors.")
    print("Compare answers manually; no automatic accuracy score is computed.")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(
                {
                    "retrieval_profile": args.retrieval_profile,
                    "question_count": len(results),
                    "elapsed_seconds": elapsed,
                    "execution_errors": failures,
                    "results": results,
                },
                indent=2,
                ensure_ascii=False,
                default=str,
            ) + "\n",
            encoding="utf-8",
        )
        print(f"Saved evaluation: {args.output}")
    return 1 if failures else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--output", type=Path, help="Optional JSON export (contains query results).")
    add_common_arguments(parser)
    args = parser.parse_args()
    configure_logging(args.verbose)
    try:
        return asyncio.run(run(args))
    except KeyboardInterrupt:
        print("\nInterrupted.")
        return 130
    except DatasetError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except Exception as exc:
        print(startup_error(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
