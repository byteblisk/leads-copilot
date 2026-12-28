"""The agent's hands: three read-only tools over the leads (architecture.md, Components).

The model never writes an Airtable formula. It sends structured filters, and the
leads source (Airtable in ticket #5, a fixed list in tests and evals) applies them.
"""
from __future__ import annotations

import json
from typing import Any, Protocol

FILTERS = {
    "source": {"type": "string", "enum": ["website", "google_ads", "facebook", "referral", "linkedin", "event", "cold"]},
    "status": {"type": "string", "enum": ["new", "contacted", "qualified", "proposal", "won", "lost"]},
    "owner": {"type": "string", "description": "First name of the sales rep, in Hebrew: אלה, יוסי, נתן, ספיר"},
    "created_after": {"type": "string", "description": "ISO date, inclusive"},
    "created_before": {"type": "string", "description": "ISO date, exclusive"},
    "min_value": {"type": "number", "description": "Minimum estimated deal value in ILS"},
    "agent_status": {"type": "string", "enum": ["ready", "needs_review", "duplicate", "failed"]},
}

TOOL_SPECS = [
    {
        "name": "search_leads",
        "description": "Find leads that match the filters, newest first. Returns up to `limit` leads with id, "
                       "source, owner, status, value, interest, score, agent status and the follow-up agent's next step. "
                       "Read only.",
        "input_schema": {"type": "object", "properties": {**FILTERS, "limit": {"type": "integer", "minimum": 1, "maximum": 20}}},
    },
    {
        "name": "get_lead",
        "description": "Return one lead by its id, for example L-1268, with all its fields. Read only.",
        "input_schema": {"type": "object", "properties": {"lead_id": {"type": "string"}}, "required": ["lead_id"]},
    },
    {
        "name": "count_leads",
        "description": "Count leads that match the filters, optionally grouped by source, status or owner, and sum their value. "
                       "Use it for every question about how many or how much, instead of counting yourself. Read only.",
        "input_schema": {"type": "object", "properties": {**FILTERS, "group_by": {"type": "string", "enum": ["source", "status", "owner"]}}},
    },
]

READ_ONLY_TOOLS = {spec["name"] for spec in TOOL_SPECS}


class LeadsSource(Protocol):
    def search(self, filters: dict[str, Any], limit: int) -> list[dict]: ...
    def get(self, lead_id: str) -> dict | None: ...
    def count(self, filters: dict[str, Any], group_by: str | None) -> dict: ...


class ToolBox:
    def __init__(self, source: LeadsSource):
        self.source = source

    def run(self, name: str, tool_input: dict[str, Any]) -> tuple[str, bool]:
        """Run one tool. Returns (content for the model, is_error)."""
        try:
            if name == "search_leads":
                limit = int(tool_input.get("limit", 10))
                filters = {k: v for k, v in tool_input.items() if k in FILTERS}
                return json.dumps(self.source.search(filters, max(1, min(limit, 20))), ensure_ascii=False), False
            if name == "get_lead":
                lead = self.source.get(str(tool_input.get("lead_id", "")))
                if lead is None:
                    return f"No lead with id {tool_input.get('lead_id')!r}.", True
                return json.dumps(lead, ensure_ascii=False), False
            if name == "count_leads":
                filters = {k: v for k, v in tool_input.items() if k in FILTERS}
                return json.dumps(self.source.count(filters, tool_input.get("group_by")), ensure_ascii=False), False
            return f"Unknown tool {name!r}. Available tools: {', '.join(sorted(READ_ONLY_TOOLS))}.", True
        except Exception as exc:  # a tool error goes back to the model, it does not end the turn
            return f"Tool {name} failed: {exc}", True


class ListLeads:
    """A fixed list of leads, used by the tests and the evals so their results are comparable."""

    def __init__(self, leads: list[dict]):
        self.leads = leads

    def _match(self, lead: dict, f: dict[str, Any]) -> bool:
        for key in ("source", "status", "owner", "agent_status"):
            if key in f and lead.get(key) != f[key]:
                return False
        if "created_after" in f and lead["created"] < f["created_after"]:
            return False
        if "created_before" in f and lead["created"] >= f["created_before"]:
            return False
        if "min_value" in f and (lead.get("value") or 0) < f["min_value"]:
            return False
        return True

    def search(self, filters, limit):
        found = [l for l in self.leads if self._match(l, filters)]
        return sorted(found, key=lambda l: l["created"], reverse=True)[:limit]

    def get(self, lead_id):
        return next((l for l in self.leads if l["id"] == lead_id), None)

    def count(self, filters, group_by=None):
        found = [l for l in self.leads if self._match(l, filters)]
        out = {"count": len(found), "total_value": sum(l.get("value") or 0 for l in found)}
        if group_by:
            groups: dict[str, dict] = {}
            for l in found:
                g = groups.setdefault(str(l.get(group_by)), {"count": 0, "total_value": 0})
                g["count"] += 1
                g["total_value"] += l.get("value") or 0
            out["groups"] = groups
        return out
