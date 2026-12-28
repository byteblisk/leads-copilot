"""Ticket #10: normalize phones and skip duplicates in a CSV import."""
import pytest

from copilot.importer import normalize_phone, plan_import


@pytest.mark.parametrize("raw", ["050-123-4567", "+972 50 123 4567", "0501234567", "00972501234567", "(050) 123.4567"])
def test_same_number_in_every_format(raw):
    assert normalize_phone(raw) == "0501234567"


def test_landline_keeps_nine_digits():
    assert normalize_phone("03-5551234") == "035551234"


@pytest.mark.parametrize("raw", [None, "", "12", "abc", "050-123-45678901"])
def test_unreadable_phone_is_none(raw):
    assert normalize_phone(raw) is None


EXISTING = [
    {"id": "L-1262", "phone": "050-111-2222", "status": "contacted"},
    {"id": "L-1100", "phone": "052-333-4444", "status": "won"},
]


def test_open_lead_phone_is_a_duplicate():
    result = plan_import([{"name": "Dana", "phone": "+972 50 111 2222"}], EXISTING)
    assert result.summary() == {"created": 0, "duplicates": 1, "skipped": 0}
    assert "L-1262" in result.duplicates[0][1]


def test_closed_lead_phone_is_a_returning_customer_not_a_duplicate():
    result = plan_import([{"name": "Ron", "phone": "0523334444"}], EXISTING)
    assert result.summary()["created"] == 1


def test_same_phone_twice_in_one_file_creates_one_lead():
    rows = [{"name": "A", "phone": "054-000-1111"}, {"name": "A again", "phone": "0540001111"}]
    result = plan_import(rows, [])
    assert result.summary() == {"created": 1, "duplicates": 1, "skipped": 0}
    assert result.duplicates[0] == (2, "same phone as row 1 in this file")


def test_row_without_name_and_phone_is_skipped_with_a_reason():
    result = plan_import([{"name": " ", "phone": ""}], [])
    assert result.skipped == [(1, "no name and no phone")]


def test_unreadable_phone_is_skipped_not_created():
    result = plan_import([{"name": "Noa", "phone": "12"}], [])
    assert result.summary() == {"created": 0, "duplicates": 0, "skipped": 1}


def test_name_without_phone_is_still_created():
    result = plan_import([{"name": "Card with no phone", "phone": ""}], [])
    assert result.summary()["created"] == 1
    assert result.to_create[0].phone is None


def test_summary_counts_add_up_to_the_rows():
    rows = [
        {"name": "New", "phone": "058-765-4321"},
        {"name": "Dup", "phone": "050-111-2222"},
        {"name": "", "phone": ""},
    ]
    result = plan_import(rows, EXISTING)
    assert sum(result.summary().values()) == len(rows)
