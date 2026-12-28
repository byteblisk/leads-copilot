"""CSV import rules: phone normalization and duplicate detection.

Deterministic on purpose (architecture.md, Decisions): the model only maps
the file's headers; everything below is plain code with tests.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

OPEN_STATUSES = {"new", "contacted", "qualified", "proposal"}


def normalize_phone(raw: str | None) -> str | None:
    """Return an Israeli phone as local digits (0501234567), or None.

    Accepts dashes, spaces, dots, brackets, +972 and 00972 prefixes.
    """
    if not raw:
        return None
    digits = re.sub(r"\D", "", str(raw))
    if digits.startswith("00972"):
        digits = "0" + digits[5:]
    elif digits.startswith("972"):
        digits = "0" + digits[3:]
    if not digits.startswith("0"):
        digits = "0" + digits
    # Israeli numbers: mobiles 05X + 7 digits (10), landlines 0X + 7 digits (9).
    if len(digits) not in (9, 10):
        return None
    return digits


@dataclass
class ImportRow:
    name: str
    phone: str | None
    company: str = ""
    message: str = ""


@dataclass
class ImportResult:
    to_create: list[ImportRow] = field(default_factory=list)
    duplicates: list[tuple[int, str]] = field(default_factory=list)  # (row number, reason)
    skipped: list[tuple[int, str]] = field(default_factory=list)  # (row number, reason)

    def summary(self) -> dict[str, int]:
        return {
            "created": len(self.to_create),
            "duplicates": len(self.duplicates),
            "skipped": len(self.skipped),
        }


def plan_import(rows: list[dict], existing_leads: list[dict]) -> ImportResult:
    """Decide what an import will do, before anything is written.

    rows: dicts with name, phone, company, message (headers already mapped).
    existing_leads: dicts with id, phone, status from the Leads table.
    Row numbers in the result are 1-based, as a person sees them in the file.
    """
    open_phones = {}
    for lead in existing_leads:
        phone = normalize_phone(lead.get("phone"))
        if phone and str(lead.get("status", "")).lower() in OPEN_STATUSES:
            open_phones[phone] = lead.get("id", "")

    result = ImportResult()
    seen_in_file: dict[str, int] = {}
    for number, row in enumerate(rows, start=1):
        name = (row.get("name") or "").strip()
        raw_phone = row.get("phone")
        phone = normalize_phone(raw_phone)
        if not name and not phone:
            result.skipped.append((number, "no name and no phone"))
            continue
        if raw_phone and not phone:
            result.skipped.append((number, f"phone not readable: {raw_phone}"))
            continue
        if phone and phone in open_phones:
            result.duplicates.append((number, f"same phone as open lead {open_phones[phone]}"))
            continue
        if phone and phone in seen_in_file:
            result.duplicates.append((number, f"same phone as row {seen_in_file[phone]} in this file"))
            continue
        if phone:
            seen_in_file[phone] = number
        result.to_create.append(
            ImportRow(name=name, phone=phone, company=(row.get("company") or "").strip(),
                      message=(row.get("message") or "").strip())
        )
    return result
