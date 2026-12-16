"""Interactive graph question answering or a single question."""

import argparse
import asyncio
import sys

from graphrag.cli import (
    add_common_arguments, configure_logging, fallback_notice, open_pipeline, startup_error,
)


def display(response, verbose: bool) -> None:
    if verbose:
        print(f"Goal: {response.goal}")
        print(f"Cypher:\n{response.cypher or '(none)'}")
        print(f"Fallback: {response.fallback}")
        print(f"Retrieved records: {response.records}")
        print()
    notice = fallback_notice(response.fallback)
    if notice:
        print(notice, file=sys.stderr)
    if response.error:
        print(f"Query status: {response.error}", file=sys.stderr)
    print(f"Answer: {response.answer}")


async def run(args) -> int:
    if args.question is not None and not args.question.strip():
        print("Provide a non-empty question.", file=sys.stderr)
        return 2
    async with open_pipeline(args.retrieval_profile) as pipeline:
        if args.question is not None:
            response = await pipeline.ask(args.question)
            display(response, args.verbose)
            return 1 if response.error else 0

        print("GraphRAG ready. Ask a question or enter /quit to exit.")
        while True:
            try:
                question = input("\nQuestion: ").strip()
            except EOFError:
                print()
                return 0
            if question.lower() in {"/quit", "/exit"}:
                return 0
            if not question:
                continue
            try:
                response = await pipeline.ask(question)
            except Exception as exc:
                print(startup_error(exc), file=sys.stderr)
                continue
            display(response, args.verbose)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--question", help="Ask one question and exit.")
    add_common_arguments(parser)
    args = parser.parse_args()
    configure_logging(args.verbose)
    try:
        return asyncio.run(run(args))
    except KeyboardInterrupt:
        print("\nInterrupted.")
        return 130
    except Exception as exc:
        print(startup_error(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
