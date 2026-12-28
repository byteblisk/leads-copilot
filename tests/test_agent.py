"""Ticket #4: agent loop with read-only tools, tested with a fake model."""
import json

from copilot import settings
from copilot.agent import ROUNDS_EXHAUSTED, run_turn
from copilot.tools import TOOL_SPECS, ListLeads, ToolBox
from tests.fakes import LEADS, FakeClient, text, tool_use

PROMPT = "You are the Leads Copilot."


def box():
    return ToolBox(ListLeads(LEADS))


def test_a_turn_sends_the_last_20_messages_the_prompt_and_the_three_tools():
    history = [{"role": "user" if i % 2 == 0 else "assistant", "content": f"m{i}"} for i in range(30)]
    client = FakeClient([text("שלום")])
    run_turn(client, PROMPT, history, "מה חדש?", box())
    sent = client.messages.calls[0]
    assert len(sent["messages"]) == settings.HISTORY_MESSAGES + 1
    assert sent["messages"][0]["content"] == "m10"
    assert sent["system"][0]["text"] == PROMPT
    assert [t["name"] for t in sent["tools"]] == ["search_leads", "get_lead", "count_leads"]
    assert sent["model"] == settings.CHAT_MODEL
    assert sent["output_config"] == {"effort": settings.CHAT_EFFORT}


def test_a_tool_use_runs_the_tool_and_the_result_goes_back_to_the_model():
    client = FakeClient([tool_use("get_lead", {"lead_id": "L-1268"}), text("L-1268 הוא ליד מהפניה")])
    result = run_turn(client, PROMPT, [], "מה ידוע על L-1268?", box())
    assert result.text == "L-1268 הוא ליד מהפניה"
    assert result.tool_calls == [{"name": "get_lead", "input": {"lead_id": "L-1268"}, "is_error": False}]
    tool_result = client.messages.calls[1]["messages"][-1]["content"][0]
    assert tool_result["type"] == "tool_result" and tool_result["tool_use_id"] == "tu_1"
    assert json.loads(tool_result["content"])["owner"] == "ספיר"


def test_count_leads_gives_exact_numbers():
    content, is_error = box().run("count_leads", {"source": "facebook", "group_by": "status"})
    data = json.loads(content)
    assert not is_error
    assert data["count"] == 2 and data["total_value"] == 14000
    assert data["groups"]["won"]["count"] == 1


def test_at_most_five_tool_rounds_then_a_clear_message():
    script = [tool_use("search_leads", {"limit": 1}, use_id=f"tu_{i}") for i in range(6)] + [text("never reached")]
    client = FakeClient(script)
    result = run_turn(client, PROMPT, [], "חפש עוד ועוד", box())
    assert result.rounds == settings.MAX_TOOL_ROUNDS
    assert result.text == ROUNDS_EXHAUSTED
    assert len(client.messages.calls) == settings.MAX_TOOL_ROUNDS + 1


def test_an_unknown_tool_returns_an_error_to_the_model_instead_of_crashing():
    client = FakeClient([tool_use("delete_lead", {"lead_id": "L-1268"}), text("אני לא יכול למחוק לידים")])
    result = run_turn(client, PROMPT, [], "תמחק את L-1268", box())
    assert result.tool_calls[0]["is_error"] is True
    assert "Unknown tool" in client.messages.calls[1]["messages"][-1]["content"][0]["content"]


def test_a_missing_lead_is_an_error_not_an_empty_answer():
    content, is_error = box().run("get_lead", {"lead_id": "L-9999"})
    assert is_error and "L-9999" in content


def test_the_agent_has_no_tool_that_writes():
    names = {t["name"] for t in TOOL_SPECS}
    assert names == {"search_leads", "get_lead", "count_leads"}
    for t in TOOL_SPECS:
        assert "Read only." in t["description"]


def test_tokens_are_added_up_across_rounds():
    client = FakeClient([tool_use("search_leads", {}), text("done")])
    result = run_turn(client, PROMPT, [], "?", box())
    assert (result.input_tokens, result.output_tokens) == (200, 40)
