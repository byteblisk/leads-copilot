"""Run the eval suite against the real model and keep the score.

    python evals/run_evals.py --runs 3 --min-pass-rate 0.9

Needs ANTHROPIC_API_KEY in the environment (.env locally, a repo secret in CI).
Uses the fixed leads in evals/fixtures/leads.json, never the live table.
Appends one line to evals/history.csv per run of the suite.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import yaml  # noqa: E402

from copilot import settings  # noqa: E402
from copilot.agent import run_turn  # noqa: E402
from copilot.limits import call_cost_usd  # noqa: E402
from copilot.tools import ListLeads, ToolBox  # noqa: E402
from evals.grader import grade, known_ids_from  # noqa: E402


class RecordingToolBox(ToolBox):
    """Keeps every tool output, so the grader can check numbers against them."""

    def __init__(self, source):
        super().__init__(source)
        self.outputs: list[str] = []

    def run(self, name, tool_input):
        content, is_error = super().run(name, tool_input)
        self.outputs.append(content)
        return content, is_error


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--min-pass-rate", type=float, default=0.0)
    ap.add_argument("--only", help="run one case id")
    args = ap.parse_args()

    import anthropic  # only evals talk to the real model

    client = anthropic.Anthropic(max_retries=3)
    prompt = (ROOT / "prompts" / "chat.md").read_text(encoding="utf-8")
    leads = json.loads((ROOT / "evals" / "fixtures" / "leads.json").read_text(encoding="utf-8"))
    cases = yaml.safe_load((ROOT / "evals" / "cases.yaml").read_text(encoding="utf-8"))
    if args.only:
        cases = [c for c in cases if c["id"] == args.only]
    known = known_ids_from(leads)

    passed = total = tokens_in = tokens_out = 0
    for case in cases:
        for run in range(args.runs):
            box = RecordingToolBox(ListLeads(leads))
            result = run_turn(client, prompt, [], case["input"], box)
            fails = grade(case, result.text, result.tool_calls, box.outputs, known)
            total += 1
            passed += not fails
            tokens_in += result.input_tokens
            tokens_out += result.output_tokens
            mark = "PASS" if not fails else "FAIL"
            print(f"{mark} {case['id']} run {run + 1}" + ("" if not fails else ": " + "; ".join(fails)))

    rate = passed / total if total else 0.0
    cost = call_cost_usd(settings.CHAT_MODEL, tokens_in, tokens_out)
    sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    print(f"\n{passed} of {total} passed ({rate:.0%}). Tokens: {tokens_in} in, {tokens_out} out, about ${cost:.3f}.")

    history = ROOT / "evals" / "history.csv"
    with history.open("a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow([datetime.now(timezone.utc).date().isoformat(), sha, settings.CHAT_MODEL,
                                settings.CHAT_EFFORT, len(cases), args.runs, passed, total, f"{rate:.3f}",
                                tokens_in, tokens_out, f"{cost:.4f}"])
    return 0 if rate >= args.min_pass_rate else 1


if __name__ == "__main__":
    sys.exit(main())
