"""No second recap for a booking that is already saved (TASK_009).

After a booking is saved the model may call propose_booking again with the same
data. The customer must not get the recap and buttons a second time, and a draft
rebuilt from chat history must not create a second row. All data is made up.

Run: python test_repropose_guard.py
"""

import asyncio
import json
import logging
import os
import tempfile
from datetime import datetime, timedelta
from unittest.mock import patch

fd, path = tempfile.mkstemp(suffix=".db")
os.close(fd)
os.environ["BOOKING_DB_PATH"] = path
os.environ.pop("BOOKING_SINK", None)
os.environ["SHADOW_COMMITS"] = "0"
os.environ["AI_PROVIDER_ORDER"] = "groq"
os.environ["SHOP_CAPACITY"] = "2"
os.environ["BOOKING_DATE_GUARD"] = "1"
for name in ("AI_BOOKING_TOOL", "AI_MAX_TOKENS", "BOOKING_CLAIM_GUARD_MODE",
             "MEDICAL_GUARD_MODE", "PRICE_GUARD_MODE", "SHOP_OPEN_TIME", "SHOP_CLOSE_TIME"):
    os.environ.pop(name, None)

import db
import ai_agent as A

db.init_db()

RESULTS = []
NEXT_PAYLOAD = {}
AI_CALLS = []


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class FakeAsyncClient:
    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc_info):
        return False

    async def post(self, url, headers=None, json=None):
        AI_CALLS.append(url)
        return FakeResponse(NEXT_PAYLOAD["payload"])


class LogCapture(logging.Handler):
    def __init__(self):
        super().__init__()
        self.records = []

    def emit(self, record):
        self.records.append((record.levelno, record.getMessage()))

    def has(self, text, level=None):
        return any(text in message and (level is None or levelno == level)
                   for levelno, message in self.records)


LOGS = LogCapture()
A.logger.addHandler(LOGS)
A.logger.setLevel(logging.INFO)


def safe(value, limit=220):
    text = repr(value)
    if len(text) > limit:
        text = text[:limit] + "..."
    return text.encode("ascii", "backslashreplace").decode("ascii")


def check(label, ok, detail=""):
    ok = bool(ok)
    RESULTS.append(ok)
    line = ("PASS  " if ok else "FAIL  ") + label
    if not ok:
        line += "   <- " + safe(detail)
    print(line)


SHOP = "reproposeshop"
CFG = {
    "shop_id": SHOP,
    "shop_name": "ReproposeShop",
    "apps_script_url": "https://example.invalid/exec",
    "enable_booking": True,
    "groq_api_key": "test-groq-key",
}
TODAY = datetime.now(A.THAI_TZ).date()
DAY = TODAY + timedelta(days=20)


def draft(**over):
    data = {
        "customer_name": "สมมติ ทดสอบ",
        "phone": "0000000000",
        "service_name": "สปาเท้า",
        "booking_date": DAY.isoformat(),
        "booking_time": "14:00",
    }
    data.update(over)
    return data


def payload(content, args=None):
    message = {"content": content}
    if args is not None:
        message["tool_calls"] = [{
            "id": "call_1",
            "type": "function",
            "function": {"name": "propose_booking", "arguments": json.dumps(args, ensure_ascii=False)},
        }]
    return {"choices": [{"message": message, "finish_reason": "stop"}]}


def tag(args):
    return "[BOOKING_DRAFT:%s]" % json.dumps(args, ensure_ascii=False)


def say(user, message, ai=None):
    """One customer turn. Returns (reply, handover_alert, sheet_calls)."""
    NEXT_PAYLOAD["payload"] = ai or payload("ค่ะ")
    with patch("httpx.AsyncClient", FakeAsyncClient):
        with patch.object(A, "save_booking_to_sheets", return_value=True) as sheet:
            reply, _alert, handover = asyncio.run(A.ask_shop_ai(CFG, user, message))
    return reply, handover, sheet.call_count


def book(user, args):
    say(user, "จอง", payload("", args))
    return say(user, "ยืนยัน")


def rows(user):
    return [r for r in db.list_bookings(SHOP, include_cancelled=True) if r["user_id"] == user]


def key(user):
    return (SHOP, user)


def history_text(user):
    return "\n".join(str(e.get("text") or "") for e in A.CHAT_HISTORIES.get(key(user), []))


def last_reply(user):
    return A.CHAT_HISTORIES.get(key(user), [])[-1]["text"]


def check_skipped(label, user, reply, expected):
    check(label + ": reply", reply == expected, reply)
    check(label + ": no buttons", A.confirm_buttons(reply) == "", reply)
    check(label + ": no pending draft", key(user) not in A.PENDING_BOOKINGS, A.PENDING_BOOKINGS.get(key(user)))
    check(label + ": history keeps the sent text", last_reply(user) == reply, last_reply(user))


# 1. the bug seen on LINE: propose, confirm, save, thanks, same tool call again
reply, _, _ = say("u_bug", "จอง", payload("", draft()))
check("bug: first proposal has buttons", A.confirm_buttons(reply) == "booking", reply)
reply, _, sheets = say("u_bug", "ยืนยัน")
check("bug: booking saved", sheets == 1 and rows("u_bug")[0]["status"] == "synced", reply)
LOGS.records.clear()
reply, _, _ = say("u_bug", "ขอบคุณมากเลยน้อง", payload("", draft()))
check_skipped("bug: tool call again", "u_bug", reply, A._MSG_ALREADY_BOOKED)
check("bug: skip logged", LOGS.has("repropose skipped: booking already saved uid="), LOGS.records)
check("bug: no draft stored", not LOGS.has("draft stored"), LOGS.records)
check("bug: history has no draft tag", "BOOKING_DRAFT" not in last_reply("u_bug"), last_reply("u_bug"))

# 1b. same with a printed tag instead of a tool call
book("u_tag", draft(booking_time="09:00"))
reply, _, _ = say("u_tag", "ขอบคุณค่ะ", payload(tag(draft(booking_time="09:00"))))
check_skipped("tag again", "u_tag", reply, A._MSG_ALREADY_BOOKED)

# 2. which AI text may be sent: (label, AI text, used as is)
CASES = [
    ("empty", "", False),
    ("friendly", "ยินดีค่ะ", True),
    ("asks to confirm", "รบกวนพิมพ์ยืนยันอีกครั้งนะคะ", False),
    ("claims saved (guard token)", "คิวถูกบันทึกแล้วนะคะ", False),
    ("claims booked", "จองไว้ให้แล้วนะคะ", False),
    ("claims done", "ดำเนินการเรียบร้อยค่ะ", False),
    ("phone", "ติดต่อกลับที่เบอร์ 0000000000 นะคะ", False),
    ("phone with dashes", "เบอร์ 000-000-0000 ค่ะ", False),
    ("landline", "เบอร์ 02-000-0000 ค่ะ", False),
    ("thai digits", "เบอร์ ๐๐๐๐๐๐๐๐๐๐ ค่ะ", False),
]
for label, text, used in CASES:
    expected = text if used else A._MSG_ALREADY_BOOKED
    got = A._reply_when_already_saved(text)
    check("text/%s: decision" % label, got == expected, got)
for text in ("ราคา 1,290 บาทค่ะ", "เจอกันวันที่ 20 นะคะ เวลา 14:00", "ถ้าต้องการจองคิวเพิ่มแจ้งได้ค่ะ"):
    check("text/harmless kept", A._reply_when_already_saved(text) == text, text)

# the same cases through the whole chat flow
for index, (label, text, used) in enumerate(CASES):
    user = "u_text%d" % index
    args = draft(booking_date=(DAY + timedelta(days=index + 1)).isoformat())
    book(user, args)
    reply, _, _ = say(user, "ขอบคุณค่ะ", payload(text, args))
    check_skipped("flow/" + label, user, reply, text if used else A._MSG_ALREADY_BOOKED)
    check("flow/%s: history has no draft tag" % label, "BOOKING_DRAFT" not in last_reply(user), last_reply(user))

# 3. a second booking at another time is proposed as usual
book("u_second", draft(booking_time="15:00"))
reply, _, _ = say("u_second", "จองอีกคิว", payload("", draft(booking_time="16:00")))
check("second time: recap with buttons", A.confirm_buttons(reply) == "booking", reply)
check("second time: draft stored", (A.PENDING_BOOKINGS.get(key("u_second")) or {}).get("booking_time") == "16:00")

# 4. a cancelled booking can be proposed and saved again
book("u_cancel", draft(booking_time="17:00"))
db.cancel_booking(SHOP, "u_cancel")
reply, _, _ = say("u_cancel", "จองใหม่", payload("", draft(booking_time="17:00")))
check("cancelled: recap with buttons", A.confirm_buttons(reply) == "booking", reply)
say("u_cancel", "ยืนยัน")
check("cancelled: row re-opened", [r["status"] for r in rows("u_cancel")] == ["synced"], rows("u_cancel"))

# 5. empty database (fresh container)
reply, _, _ = say("u_empty", "จอง", payload("", draft(booking_time="18:00")))
check("no row: recap with buttons", A.confirm_buttons(reply) == "booking", reply)

# 6. reading the database fails: behave as before
book("u_dberr", draft(booking_time="19:00"))
LOGS.records.clear()
with patch.object(db, "get_booking", side_effect=RuntimeError("boom")):
    reply, _, _ = say("u_dberr", "ขอบคุณค่ะ", payload("", draft(booking_time="19:00")))
check("db error: recap with buttons", A.confirm_buttons(reply) == "booking", reply)
check("db error: draft stored", key("u_dberr") in A.PENDING_BOOKINGS)
check("db error: warning logged", LOGS.has("saved booking check failed", logging.WARNING), LOGS.records)

# 7. handover tag next to the repeated call still alerts the admin
book("u_hand", draft(booking_time="20:00"))
reply, handover, _ = say("u_hand", "ขอคุยกับแอดมิน",
                         payload("ได้เลยค่ะ [HANDOVER:ลูกค้าขอคุยกับแอดมิน]", draft(booking_time="20:00")))
check("handover: alert sent", handover and "ลูกค้าขอคุยกับแอดมิน" in handover, handover)
check("handover: tag hidden", reply == "ได้เลยค่ะ", reply)

# 8. BOOKING_CONFIRM together with the repeated draft
book("u_conf", draft(booking_time="08:00"))
reply, _, sheets = say("u_conf", "ขอบคุณค่ะ", payload("[BOOKING_CONFIRM]", draft(booking_time="08:00")))
check_skipped("confirm tag", "u_conf", reply, A._MSG_ALREADY_BOOKED)
check("confirm tag: no second save", sheets == 0 and len(rows("u_conf")) == 1, rows("u_conf"))

# 9. draft rebuilt from history must hit the duplicate check, not add a row.
# The raw tag is written differently from the stored, normalized draft.
VARIANTS = [
    ("dashed phone", {"phone": "000-000-0000"}),
    ("other date and time format", {"booking_date": DAY.strftime("%d/%m/%Y"), "booking_time": "10.00 น."}),
    ("all of them", {"phone": "000 000 0000", "booking_date": DAY.strftime("%d/%m/%Y"),
                     "booking_time": "11.00", "customer_name": "  สมมติ ทดสอบ  "}),
]
for index, (label, over) in enumerate(VARIANTS):
    user = "u_hist%d" % index
    args = draft(booking_time="%02d:00" % (9 + index))
    args.update(over)
    # Simulate a failed history save: the raw tag stays the latest reply, so the draft is rebuilt from it.
    with patch.object(A, "_record_commit_turn"):
        book(user, args)
    check("history/%s: raw tag in history" % label, "BOOKING_DRAFT" in history_text(user), history_text(user))
    AI_CALLS.clear()
    reply, _, sheets = say(user, "ยืนยัน")
    check("history/%s: duplicate reply" % label, reply == A._MSG_DUPLICATE_CUSTOMER, reply)
    check("history/%s: one row" % label, len(rows(user)) == 1, rows(user))
    check("history/%s: sheet not called, no AI call" % label, sheets == 0 and not AI_CALLS, sheets)

# 10. a recovered draft that does not normalize is stored as before
A.CHAT_HISTORIES[key("u_bad")] = [{"role": "model", "text": tag(draft(booking_time="บ่ายๆ"))}]
LOGS.records.clear()
check("bad recovery: still recovered", A._ensure_draft(key("u_bad")) is True)
check("bad recovery: kept as is", (A.PENDING_BOOKINGS.get(key("u_bad")) or {}).get("booking_time") == "บ่ายๆ")
check("bad recovery: warning logged", LOGS.has("recovered draft not normalized", logging.WARNING), LOGS.records)

passed = sum(RESULTS)
print("TOTAL: %d checks, %d failed" % (len(RESULTS), len(RESULTS) - passed))
try:
    os.remove(path)
except OSError:
    pass
raise SystemExit(0 if passed == len(RESULTS) else 1)
