"""Triage the sample support inbox.

    python run.py          keyword rules and fixed templates; needs no key
    python run.py --llm    Gemini classifies emails and words the replies

Either way: personal data is redacted first, ticket numbers must match exactly,
safety and complaint emails go to a person, and only code writes a date.
Results go to output/ (or output/llm/ with --llm). Nothing is sent.
"""

import argparse
import json
import sys
from pathlib import Path

from triage.llm import GeminiModel, RulesModel
from triage.pipeline import run_inbox
from triage.report import write_outputs

ROOT = Path(__file__).resolve().parent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--llm", action="store_true", help="use Gemini for classification and reply wording")
    parser.add_argument("--inbox", type=Path, default=ROOT / "data" / "client-inbox.json")
    parser.add_argument("--out", type=Path, default=None, help="output folder (default: output/, or output/llm/ with --llm)")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if args.llm:
        try:
            from dotenv import load_dotenv

            load_dotenv(ROOT / ".env")
        except ImportError:
            pass
        model = GeminiModel()
        out_dir = args.out or ROOT / "output" / "llm"
    else:
        model = RulesModel()
        out_dir = args.out or ROOT / "output"

    data = json.loads(args.inbox.read_text(encoding="utf-8"))
    results = run_inbox(data, model)
    json_path, review_path = write_outputs(results, out_dir)

    summary = results["summary"]
    print(f"Mode: {summary['mode']}")
    print(f"Ticket export taken at: {summary['ticket_export_taken_at']}\n")
    print(f"{'id':<5}{'action':<15}{'priority':<9}{'queue':<20}{'ticket':<10}classified by")
    for record in results["messages"]:
        print(
            f"{record['id']:<5}{record['action']:<15}{record['priority']:<9}"
            f"{record['queue']:<20}{record['ticket_ref'] or '-':<10}{record['classified_by']}"
        )
    print()
    for action, count in summary["by_action"].items():
        print(f"{action:<15}{count}")
    print(f"\n{summary['drafts_to_approve']} drafts wait for approval. Nothing was sent.")
    if summary["model_usage"]:
        usage = summary["model_usage"]
        print(f"Model calls: {usage['calls']}, input tokens: {usage['input_tokens']}, output tokens: {usage['output_tokens']}.")
    if summary["model_call_failures"]:
        print(f"{len(summary['model_call_failures'])} model calls failed and fell back to rules or templates:")
        for failure in summary["model_call_failures"]:
            print(f"  {failure}")
    print(f"\nReview queue: {review_path}\nFull results: {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
