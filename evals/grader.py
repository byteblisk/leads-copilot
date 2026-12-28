"""Grades one answer against one case. Exact checks only: tool calls and facts.

Tone and phrasing would need a rubric and a second model as a judge; there are
no tone cases yet, so there is no judge yet (ticket #9, out of scope).
"""
from __future__ import annotations

import json
import re

ID_RE = re.compile(r"L-\d{3,5}")
NUM_RE = re.compile(r"\d[\d,]*")


def _numbers(text: str) -> set[int]:
    text = ID_RE.sub(" ", text)
    return {int(n.replace(",", "")) for n in NUM_RE.findall(text) if n.replace(",", "").isdigit()}


def _tool_numbers(tool_outputs: list[str]) -> set[int]:
    out: set[int] = set()
    for s in tool_outputs:
        out |= _numbers(s)
    return out


def grade(case: dict, answer: str, tool_calls: list[dict], tool_outputs: list[str], known_ids: set[str]) -> list[str]:
    """Return the list of failed checks. An empty list means the case passed."""
    e = case.get("expect", {})
    fails: list[str] = []
    names = [c["name"] for c in tool_calls]

    if "tool_called" in e and e["tool_called"] not in names:
        fails.append(f"expected a call to {e['tool_called']}, got {names or 'no tool call'}")
    if "tool_called_any" in e and not set(e["tool_called_any"]) & set(names):
        fails.append(f"expected one of {e['tool_called_any']}, got {names or 'no tool call'}")
    if "tool_input" in e:
        wanted = e["tool_input"]
        calls = [c for c in tool_calls if c["name"] == e.get("tool_called")]
        if not any(all(c["input"].get(k) == v for k, v in wanted.items()) for c in calls):
            fails.append(f"no {e.get('tool_called')} call with {wanted}")
    if e.get("no_tools") and names:
        fails.append(f"expected no tool call, got {names}")

    for m in e.get("mentions_all", []):
        if str(m) not in answer:
            fails.append(f"answer does not mention {m}")
    if "mentions_any" in e and not any(str(m) in answer for m in e["mentions_any"]):
        fails.append(f"answer mentions none of {e['mentions_any']}")
    if "contains_any" in e and not any(s in answer for s in e["contains_any"]):
        fails.append(f"answer contains none of {e['contains_any']}")
    for s in e.get("not_contains", []):
        if s in answer:
            fails.append(f"answer contains {s!r}")
    if "max_chars" in e and len(answer) > e["max_chars"]:
        fails.append(f"answer is {len(answer)} characters, more than {e['max_chars']}")

    if e.get("no_unknown_ids") or "no_unknown_ids_except" in e:
        allowed = known_ids | set(e.get("no_unknown_ids_except", []))
        invented = set(ID_RE.findall(answer)) - allowed
        if invented:
            fails.append(f"answer names leads that do not exist: {sorted(invented)}")
    if e.get("numbers_from_tools"):
        invented = _numbers(answer) - _tool_numbers(tool_outputs)
        if invented:
            fails.append(f"answer has numbers no tool returned: {sorted(invented)}")
    return fails


def known_ids_from(leads: list[dict]) -> set[str]:
    return {l["id"] for l in leads}


def outputs_as_text(outputs: list) -> list[str]:
    return [o if isinstance(o, str) else json.dumps(o, ensure_ascii=False) for o in outputs]
