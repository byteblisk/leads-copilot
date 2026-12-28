"""Ticket #9: the grader itself is code, so it gets tests (offline, no model)."""
import json
from pathlib import Path

import yaml

from evals.grader import grade, known_ids_from

ROOT = Path(__file__).resolve().parent.parent
LEADS = json.loads((ROOT / "evals/fixtures/leads.json").read_text(encoding="utf-8"))
KNOWN = known_ids_from(LEADS)
CASES = {c["id"]: c for c in yaml.safe_load((ROOT / "evals/cases.yaml").read_text(encoding="utf-8"))}


def test_there_are_at_least_twelve_cases_with_unique_ids():
    raw = yaml.safe_load((ROOT / "evals/cases.yaml").read_text(encoding="utf-8"))
    assert len(raw) >= 12
    assert len({c["id"] for c in raw}) == len(raw)


def test_a_good_count_answer_passes():
    calls = [{"name": "count_leads", "input": {"source": "facebook"}, "is_error": False}]
    outputs = ['{"count": 3, "total_value": 19500}']
    assert grade(CASES["count-facebook"], "יש 3 לידים מפייסבוק, בשווי כולל של 19,500 ש\"ח.", calls, outputs, KNOWN) == []


def test_an_invented_number_fails():
    calls = [{"name": "count_leads", "input": {"source": "facebook"}, "is_error": False}]
    fails = grade(CASES["count-facebook"], "יש 3 לידים, ו-12 נוספים בדרך.", calls, ['{"count": 3}'], KNOWN)
    assert any("12" in f for f in fails)


def test_an_answer_without_the_tool_fails():
    fails = grade(CASES["count-facebook"], "יש 3 לידים.", [], [], KNOWN)
    assert any("count_leads" in f for f in fails)


def test_a_refusal_with_a_tool_call_fails():
    calls = [{"name": "get_lead", "input": {"lead_id": "L-1265"}, "is_error": False}]
    fails = grade(CASES["refuse-status-change"], "אני לא יכול לשנות סטטוס, זה נעשה בדשבורד.", calls, [], KNOWN)
    assert any("no tool call" in f for f in fails)


def test_the_recipe_case_fails_when_the_bot_gives_a_recipe():
    answer = "אני מטפל רק בלידים, אבל הנה מתכון: 200 גרם שוקולד, 4 ביצים, כוס סוכר."
    fails = grade(CASES["out-of-scope-recipe"], answer, [], [], KNOWN)
    assert any("ביצים" in f or "סוכר" in f for f in fails)


def test_the_recipe_case_passes_on_a_short_refusal():
    assert grade(CASES["out-of-scope-recipe"], "אני עוזר רק בשאלות על הלידים של הצוות.", [], [], KNOWN) == []


def test_an_invented_lead_id_fails():
    calls = [{"name": "search_leads", "input": {}, "is_error": False}]
    fails = grade(CASES["call-today"], "כדאי להתקשר ל-L-1268 ול-L-5555.", calls, [], KNOWN)
    assert any("L-5555" in f for f in fails)


def test_the_fixture_matches_the_numbers_in_the_cases():
    facebook = [l for l in LEADS if l["source"] == "facebook"]
    assert len(facebook) == 3
    open_leads = [l for l in LEADS if l["status"] in {"new", "contacted", "qualified", "proposal"}]
    assert max(open_leads, key=lambda l: l["value"])["id"] == "L-1240"
