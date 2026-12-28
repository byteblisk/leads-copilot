"""A fake model and fixed lead data, so tests are free, fast and the same every run."""
from __future__ import annotations

from dataclasses import dataclass, field

LEADS = [
    {"id": "L-1265", "source": "facebook", "owner": "אלה", "status": "new", "value": 6000, "interest": "קמפיין בפייסבוק ואינסטגרם",
     "created": "2026-11-29T14:24:42Z", "score": 68, "agent_status": "ready"},
    {"id": "L-1266", "source": "website", "owner": "יוסי", "status": "new", "value": 0, "interest": "בוט וואטסאפ",
     "created": "2026-11-29T14:25:43Z", "score": 30, "agent_status": "duplicate"},
    {"id": "L-1267", "source": "website", "owner": "נתן", "status": "new", "value": 0, "interest": "המחיר",
     "created": "2026-11-29T14:26:37Z", "score": 20, "agent_status": "needs_review"},
    {"id": "L-1268", "source": "referral", "owner": "ספיר", "status": "new", "value": 10000, "interest": "קמפיין ממומן ודף נחיתה",
     "created": "2026-11-29T14:35:13Z", "score": 82, "agent_status": "ready"},
    {"id": "L-1269", "source": "linkedin", "owner": "אלה", "status": "new", "value": 6000, "interest": "בוט וואטסאפ לסטודיו",
     "created": "2026-11-29T14:36:44Z", "score": 68, "agent_status": "ready"},
    {"id": "L-1180", "source": "facebook", "owner": "יוסי", "status": "won", "value": 8000, "interest": "ניהול לידים",
     "created": "2026-11-10T09:00:00Z", "score": 75, "agent_status": "ready"},
]


@dataclass
class Usage:
    input_tokens: int = 100
    output_tokens: int = 20


@dataclass
class Response:
    content: list
    stop_reason: str
    usage: Usage = field(default_factory=Usage)


def text(t):
    return Response([{"type": "text", "text": t}], "end_turn")


def tool_use(name, tool_input, use_id="tu_1"):
    return Response([{"type": "tool_use", "id": use_id, "name": name, "input": tool_input}], "tool_use")


class FakeMessages:
    def __init__(self, script):
        self.script = list(script)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.script.pop(0)


class FakeClient:
    """Replays a fixed list of model responses and records every request."""

    def __init__(self, script):
        self.messages = FakeMessages(script)
