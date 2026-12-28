"""Numbers from spec.md and architecture.md, in one place.

A change here is a decision: update architecture.md in the same branch.
"""

TIMEZONE = "Asia/Jerusalem"

# spec.md §6
MESSAGES_PER_USER_PER_HOUR = 30
DAILY_BUDGET_USD = 3.00
MAX_CSV_BYTES = 5 * 1024 * 1024
MAX_CSV_ROWS = 2000
HISTORY_MESSAGES = 20
MAX_TOOL_ROUNDS = 5

# architecture.md, Model
CHAT_MODEL = "claude-sonnet-5-5"
CHAT_EFFORT = "low"
CHAT_MAX_TOKENS = 1024
DIGEST_MODEL = "claude-sonnet-5-5"
DIGEST_EFFORT = "medium"
DIGEST_MAX_TOKENS = 1500
HEADERS_MODEL = "claude-haiku-5-5"

# USD per million tokens (platform.claude.com/docs/en/about-claude/pricing, checked 2026-12-28).
# Haiku 5.5 prices are for prompts up to 100,000 tokens.
PRICES = {
    "claude-sonnet-5-5": {"input": 2.00, "output": 10.00, "cache_write": 2.50, "cache_read": 0.10},
    "claude-haiku-5-5": {"input": 0.10, "output": 0.50, "cache_write": 0.125, "cache_read": 0.01},
}
