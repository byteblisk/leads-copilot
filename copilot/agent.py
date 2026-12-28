"""One chat turn: the agent loop (architecture.md, Flows: chat turn, steps 3-4).

The model client is passed in, so the tests use a fake one and only evals/ call
the real model. Streaming to the browser is ticket #6; this loop returns the
final text and everything the turn did.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from copilot import settings
from copilot.tools import TOOL_SPECS, ToolBox

ROUNDS_EXHAUSTED = "לא הצלחתי לסיים את הבדיקה בכמה צעדים. נסו לשאול בצורה ממוקדת יותר."


@dataclass
class TurnResult:
    text: str
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    rounds: int = 0


def _block_get(block, key):
    return block.get(key) if isinstance(block, dict) else getattr(block, key)


def run_turn(client, system_prompt: str, history: list[dict], user_message: str, toolbox: ToolBox,
             model: str = settings.CHAT_MODEL, effort: str = settings.CHAT_EFFORT,
             max_tokens: int = settings.CHAT_MAX_TOKENS,
             max_rounds: int = settings.MAX_TOOL_ROUNDS) -> TurnResult:
    messages = list(history[-settings.HISTORY_MESSAGES:]) + [{"role": "user", "content": user_message}]
    result = TurnResult(text="")
    for _ in range(max_rounds + 1):
        response = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=[{"type": "text", "text": system_prompt, "cache_control": {"type": "ephemeral"}}],
            tools=TOOL_SPECS,
            messages=messages,
            output_config={"effort": effort},
        )
        result.input_tokens += response.usage.input_tokens
        result.output_tokens += response.usage.output_tokens
        if response.stop_reason != "tool_use":
            result.text = "".join(_block_get(b, "text") for b in response.content if _block_get(b, "type") == "text")
            return result
        if result.rounds >= max_rounds:
            break
        result.rounds += 1
        messages.append({"role": "assistant", "content": response.content})
        tool_results = []
        for block in response.content:
            if _block_get(block, "type") != "tool_use":
                continue
            name, tool_input = _block_get(block, "name"), _block_get(block, "input")
            content, is_error = toolbox.run(name, tool_input)
            result.tool_calls.append({"name": name, "input": tool_input, "is_error": is_error})
            tool_results.append({"type": "tool_result", "tool_use_id": _block_get(block, "id"),
                                 "content": content, "is_error": is_error})
        messages.append({"role": "user", "content": tool_results})
    result.text = ROUNDS_EXHAUSTED
    return result
