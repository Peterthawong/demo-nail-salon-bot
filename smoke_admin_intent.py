"""Live smoke test: the admin intent prompt against a real model (TASK_015).

Not part of the normal test run (smoke_, not test_) because it needs a real key:

    $env:ANTHROPIC_API_KEY = Read-Host -Prompt "ANTHROPIC_API_KEY"
    .\\.venv\\Scripts\\python.exe smoke_admin_intent.py
    Remove-Item Env:ANTHROPIC_API_KEY

One provider is tested: the first of claude, gemini, groq, openai whose key is
set in the shell (ANTHROPIC_API_KEY, GLOBAL_GEMINI_API_KEY, GROQ_API_KEY,
OPENAI_API_KEY), with no fallback so another provider cannot hide a failure.
Prompt, call (timeout / effort / max_tokens / model) and JSON check are the ones
admin_mode uses on the server.

Prints PASS/FAIL per case only: never the model's answer and never a key.
No key = "SKIP: no key", exit 0.

Weekday and date cases are also run with a simulated Sunday as "today", the edge
of the Monday-Sunday week that "หน้า" is counted in.
"""

import asyncio
import logging
import os
import sys
from datetime import date, datetime, timedelta, timezone

PROVIDER_KEYS = (
    ("claude", "ANTHROPIC_API_KEY"),
    ("gemini", "GLOBAL_GEMINI_API_KEY"),
    ("groq", "GROQ_API_KEY"),
    ("openai", "OPENAI_API_KEY"),
)
SHOP = "default"
FRIDAY, SATURDAY, THURSDAY = 4, 5, 3


def this_or_next(today: date, weekday: int) -> date:
    """The first such weekday from today on, today included."""
    return today + timedelta(days=(weekday - today.weekday()) % 7)


def next_week(today: date, weekday: int) -> date:
    """That weekday in the following Monday-Sunday week."""
    return today - timedelta(days=today.weekday()) + timedelta(days=7 + weekday)


def closest(today: date, month: int, day: int) -> date:
    options = [date(today.year + step, month, day) for step in (-1, 0, 1)]
    return min(options, key=lambda item: abs((item - today).days))


def _view(day: date) -> dict:
    return {"intent": "view_queue", "date": day.isoformat()}


def _no(topic: str) -> dict:
    return {"intent": "not_supported", "topic": topic}


def cases(today: date) -> list:
    """(message, expected intent). The first group is also in the prompt."""
    return [
        ("คิววันศุกร์", _view(this_or_next(today, FRIDAY))),
        ("ดูคิว 20 ธ.ค.", _view(closest(today, 12, 20))),
        ("คิว 20/12", _view(closest(today, 12, 20))),
        ("วันเสาร์หน้ามีใครบ้าง", _view(next_week(today, SATURDAY))),
        ("ปิดร้านวันพรุ่งนี้", _no("block_slot")),
        ("ยกเลิกคิวคุณพลอย", _no("cancel_booking")),
        ("เปลี่ยนราคาเจลเป็น 500", _no("edit_price")),
        ("สวัสดี", {"intent": "help"}),
        # not in the prompt
        ("ขอดูคิววันพฤหัสหน่อย", _view(this_or_next(today, THURSDAY))),
        ("ศุกร์หน้าใครจองไว้บ้าง", _view(next_week(today, FRIDAY))),
        ("คิว 3 ม.ค.", _view(closest(today, 1, 3))),
        ("เลื่อนคิวบ่ายสองให้หน่อย", _no("cancel_booking")),
        ("ยืนยัน", {"intent": "help"}),
    ]


def sunday_cases(sunday: date) -> list:
    return [
        ("คิววันศุกร์", _view(this_or_next(sunday, FRIDAY))),
        ("วันเสาร์หน้ามีใครบ้าง", _view(next_week(sunday, SATURDAY))),
        ("ศุกร์หน้าใครจองไว้บ้าง", _view(next_week(sunday, FRIDAY))),
    ]


async def main() -> int:
    present = [name for name, env in PROVIDER_KEYS if os.getenv(env, "").strip()]
    if not present:
        print("SKIP: no key")
        return 0
    provider = present[0]
    keys = {name: os.getenv(env, "").strip() for name, env in PROVIDER_KEYS}

    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    # imported after the key check, as in smoke_claude.py
    import admin_mode
    import ai_agent
    import config

    os.environ["DEFAULT_AI_PROVIDER_ORDER"] = provider
    os.environ.setdefault("GEMINI_TIMEOUT_MS", "15000")  # the value on the server
    shop = {
        "shop_id": SHOP,
        "anthropic_api_key": keys["claude"],
        "ai_api_key": keys["gemini"],
        "groq_api_key": keys["groq"],
        "openai_api_key": keys["openai"],
        "claude_models": config._model_list(SHOP, "CLAUDE_MODELS", ["claude-haiku-5-5"]),
        "models": config._model_list(SHOP, "GEMINI_MODELS", ["gemini-3.5-flash-lite"]),
        "groq_models": config._model_list(SHOP, "GROQ_MODELS", ["openai/gpt-oss-120b"]),
        "openai_models": config._model_list(SHOP, "OPENAI_MODELS", ["gpt-4o-mini"]),
        "claude_effort": config._claude_effort(SHOP),
    }

    today = datetime.now(timezone(timedelta(hours=7))).date()
    sunday = this_or_next(today, 6)
    rounds = [("today", today, ai_agent._get_thai_now_text(), cases(today))]
    sunday_text = "วัน%sที่ %d %s พ.ศ. %d (ค.ศ. %d) เวลา 10:00 น." % (
        ai_agent.THAI_DAYS[6], sunday.day, ai_agent.THAI_MONTHS[sunday.month], sunday.year + 543, sunday.year,
    )
    rounds.append(("sunday", sunday, sunday_text, sunday_cases(sunday)))

    print(f"provider={provider}")
    passed = total = 0
    for label, day, now_text, group in rounds:
        for message, expected in group:
            raw, _ = await admin_mode.translate(shop, message, day, now_text)
            ok = raw is not None and admin_mode.parse_intent(raw) == expected
            total += 1
            passed += ok
            print(f"{'PASS' if ok else 'FAIL'} [{label} {day.isoformat()}] {message}")
    print(f"TOTAL: {passed}/{total} passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
