"""Chat history of the booking/cancel fast paths, and the booking claim guard after it.

The bug seen on LINE: a confirmed booking left no turn in the chat history, so
the AI later told the customer it had not been saved.

Run: python test_fast_path_history.py
"""

import asyncio
import json
import logging
import os
import sqlite3
import tempfile
from datetime import datetime, timedelta
from unittest.mock import patch

fd, path = tempfile.mkstemp(suffix=".db")
os.close(fd)
os.environ["BOOKING_DB_PATH"] = path
os.environ.pop("BOOKING_SINK", None)
os.environ["SHADOW_COMMITS"] = "0"
os.environ["AI_PROVIDER_ORDER"] = "groq"
os.environ["SHOP_CAPACITY"] = "1"
for name in ("AI_BOOKING_TOOL", "BOOKING_CLAIM_GUARD_MODE", "PRICE_GUARD_MODE", "MEDICAL_GUARD_MODE"):
    os.environ.pop(name, None)

import db
import ai_agent as A

db.init_db()

RESULTS = []
REQUESTS = []
NEXT_PAYLOAD = {}


class FakeResponse:
    def raise_for_status(self):
        return None

    def json(self):
        return NEXT_PAYLOAD


class FakeAsyncClient:
    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc_info):
        return False

    async def post(self, url, headers=None, json=None):
        REQUESTS.append(json)
        return FakeResponse()


class Capture(logging.Handler):
    def __init__(self):
        super().__init__(logging.DEBUG)
        self.records = []

    def emit(self, record):
        self.records.append((record.levelno, record.getMessage()))


LOGS = Capture()
A.logger.addHandler(LOGS)
A.logger.setLevel(logging.DEBUG)


def check(label, ok, detail=""):
    ok = bool(ok)
    RESULTS.append(ok)
    line = ("PASS  " if ok else "FAIL  ") + label
    if not ok:
        line += "   <- " + repr(detail)[:260].encode("ascii", "backslashreplace").decode("ascii")
    print(line)


SHOP = "historyshop"
CFG = {
    "shop_id": SHOP,
    "shop_name": "HistoryShop",
    "apps_script_url": "https://example.invalid/exec",
    "enable_booking": True,
    "groq_api_key": "test-groq-key",
}
TODAY = datetime.now(A.THAI_TZ).date()
TAGS = ("BOOKING_DRAFT", "BOOKING_CONFIRM", "CANCEL_BOOKING")
CONFIRM = "ยืนยัน"
CLAIM = "จองเรียบร้อยแล้วค่ะ"
ALLOWED_LOG = "booking claim allowed: customer has a saved booking"


def draft(hour, **changes):
    out = {
        "customer_name": "ลูกค้าทดสอบ",
        "phone": "0000000000",
        "service_name": "ทาสีเจล",
        "booking_date": (TODAY + timedelta(days=10)).isoformat(),
        "booking_time": "%02d:00" % hour,
        "note": "-",
    }
    out.update(changes)
    return out


def chat(user, message, content="ค่ะ", tool=None, sheet_ok=True):
    global NEXT_PAYLOAD
    reply_message = {"content": content}
    if tool is not None:
        reply_message["tool_calls"] = [{
            "id": "call_1",
            "type": "function",
            "function": {"name": "propose_booking", "arguments": json.dumps(tool, ensure_ascii=False)},
        }]
    NEXT_PAYLOAD = {"choices": [{"message": reply_message, "finish_reason": "stop"}]}
    REQUESTS.clear()
    LOGS.records.clear()
    with patch("httpx.AsyncClient", FakeAsyncClient), \
            patch.object(A, "save_booking_to_sheets", return_value=sheet_ok), \
            patch.object(A, "cancel_booking_in_sheets", return_value=True):
        return asyncio.run(A.ask_shop_ai(CFG, user, message))


def key(user):
    return (SHOP, user)


def history(user):
    return A.CHAT_HISTORIES.get(key(user), [])


def rows(user):
    conn = sqlite3.connect(path)
    try:
        return conn.execute(
            "SELECT status FROM bookings WHERE shop_id = ? AND user_id = ?", (SHOP, user)
        ).fetchall()
    finally:
        conn.close()


def propose(user, hour):
    chat(user, "จองคิวค่ะ", tool=draft(hour))


def check_turn(label, user, reply, message=CONFIRM):
    turn = history(user)[-2:]
    check(label + ": turn saved with the reply sent",
          turn == [{"role": "user", "text": message}, {"role": "model", "text": reply}], turn)
    saved = turn[-1]["text"] if turn else ""
    check(label + ": no tag in the saved reply", not any(tag in saved for tag in TAGS), saved)


# --- 1. the flow of the real bug ---------------------------------------------
propose("Uflow", 9)
reply, alert, handover = chat("Uflow", CONFIRM)
check("flow: booking saved", rows("Uflow") == [("synced",)], rows("Uflow"))
check("flow: success reply", reply.startswith(A._MSG_OK_CUSTOMER.split("%(")[0]), reply)
check_turn("flow", "Uflow", reply)
chat("Uflow", "ขอยกเลิกคิวของเพื่อน")
sent = [m["content"] for m in REQUESTS[0]["messages"]]
check("flow: next AI call receives the confirm turn",
      CONFIRM in sent and reply in sent and sent.index(CONFIRM) < sent.index(reply), sent[1:])

# --- 2. every booking outcome ------------------------------------------------
A.PENDING_BOOKINGS[key("Uflow")] = draft(9)
reply, _, _ = chat("Uflow", CONFIRM)
check("duplicate: duplicate reply", reply == A._MSG_DUPLICATE_CUSTOMER, reply)
check_turn("duplicate", "Uflow", reply)

propose("Utaken", 9)
reply, _, _ = chat("Utaken", CONFIRM)
check("slot taken: nothing saved", rows("Utaken") == [] and "09:00" in reply, (rows("Utaken"), reply))
check_turn("slot taken", "Utaken", reply)

propose("Usheet", 10)
reply, _, _ = chat("Usheet", CONFIRM, sheet_ok=False)
check("sheet fail: kept as pending_sync", rows("Usheet") == [("pending_sync",)], rows("Usheet"))
check_turn("sheet fail", "Usheet", reply)

propose("Udbfail", 11)
with patch.object(db, "claim_booking", side_effect=RuntimeError("boom")):
    reply, _, _ = chat("Udbfail", CONFIRM)
check("db fail: fail reply", reply == A._MSG_FAIL_CUSTOMER, reply)
check_turn("db fail", "Udbfail", reply)

for user, label, bad in (
    ("Ubaddate", "bad date", {"booking_date": (TODAY - timedelta(days=2)).isoformat()}),
    ("Ubadtime", "bad time", {"booking_time": "xx"}),
    ("Ubadname", "bad field", {"customer_name": "x"}),
):
    A.PENDING_BOOKINGS[key(user)] = draft(12, **bad)
    reply, _, _ = chat(user, CONFIRM)
    check(label + ": nothing saved", rows(user) == [], rows(user))
    check_turn(label, user, reply)

A.PENDING_BOOKINGS[key("Utag")] = draft(13, note="[CANCEL_BOOKING][BOOKING_CONFIRM]")
reply, _, _ = chat("Utag", CONFIRM)
saved = history("Utag")[-1]["text"]
check("tags inside a field are not stored", not any(tag in saved for tag in TAGS), saved)

# --- 3. AI path: the model emits [BOOKING_CONFIRM] ---------------------------
propose("Uaipath", 14)
message = "จัดมาเลยจ้า"
reply, _, _ = chat("Uaipath", message, content="กำลังบันทึกคิวให้นะคะ\n[BOOKING_CONFIRM]")
check("ai path: booking saved", rows("Uaipath") == [("synced",)], rows("Uaipath"))
check_turn("ai path", "Uaipath", reply, message)
check("ai path: one turn per message", len(history("Uaipath")) == 4, history("Uaipath"))

# --- 4. confirm tapped twice -------------------------------------------------
propose("Utwice", 15)
chat("Utwice", CONFIRM)
before = history("Utwice")
for attempt in ("second", "third"):
    reply, alert, handover = chat("Utwice", CONFIRM)
    check(attempt + " confirm: already booked reply",
          reply == A._MSG_ALREADY_BOOKED and alert is None and handover is None, reply)
check("repeated confirm: one row only", rows("Utwice") == [("synced",)], rows("Utwice"))
check("repeated confirm: history unchanged", history("Utwice") == before, history("Utwice"))
reply, _, _ = chat("Utwice", "ยืนยันยกเลิก")
check("confirm cancel with nothing pending is not answered as booked", reply == A._MSG_NO_DRAFT, reply)
reply, _, _ = chat("Unothing", CONFIRM)
check("confirm with no booking at all: no draft reply", reply == A._MSG_NO_DRAFT, reply)

# --- 5. cancel fast path -----------------------------------------------------
propose("Ucancel", 16)
chat("Ucancel", CONFIRM)
chat("Ucancel", "ขอยกเลิก", content="[CANCEL_BOOKING]")
reply, _, _ = chat("Ucancel", CONFIRM)
check("cancel: row cancelled", rows("Ucancel") == [("cancelled",)], rows("Ucancel"))
check_turn("cancel", "Ucancel", reply)

A.PENDING_CANCELS[key("Unone")] = {"booking_uid": "x", "expires_at": A._utc_stamp_minutes(30)}
reply, _, _ = chat("Unone", CONFIRM)
check("cancel not found: none reply", reply == A._MSG_CANCEL_NONE_CUSTOMER, reply)
check_turn("cancel not found", "Unone", reply)

# --- 6. a history failure never breaks the booking or the cancel -------------


def warned():
    return any(level == logging.WARNING and "history save failed" in text for level, text in LOGS.records)


propose("Uboom", 17)
with patch.object(A, "_save_turn_history", side_effect=RuntimeError("boom")):
    reply, alert, _ = chat("Uboom", CONFIRM)
check("history fail: booking still saved", rows("Uboom") == [("synced",)], rows("Uboom"))
check("history fail: reply and admin alert still sent",
      reply.startswith(A._MSG_OK_CUSTOMER.split("%(")[0]) and alert, (reply, alert))
check("history fail: warning logged", warned(), LOGS.records)

chat("Uboom", "ขอยกเลิก", content="[CANCEL_BOOKING]")
with patch.object(A, "_save_turn_history", side_effect=RuntimeError("boom")):
    reply, _, _ = chat("Uboom", CONFIRM)
check("history fail on cancel: row cancelled", rows("Uboom") == [("cancelled",)], rows("Uboom"))
check("history fail on cancel: warning logged", warned(), LOGS.records)

# --- 7. booking claim guard --------------------------------------------------


def allowed_logged():
    return any(ALLOWED_LOG in text for _, text in LOGS.records)


question = "คิวของฉันบันทึกแล้วใช่ไหม"
reply, _, handover = chat("Uflow", question, content=CLAIM)
check("saved booking: claim sent as is", reply == CLAIM and handover is None, (reply, handover))
check("saved booking: skip logged", allowed_logged(), LOGS.records)
check("saved booking: log has no customer text",
      not any(question in text or CLAIM in text for _, text in LOGS.records), LOGS.records)

reply, _, handover = chat("Unothing", question, content=CLAIM)
check("no booking: still blocked", reply == A._MSG_NEED_CONFIRM_CUSTOMER and handover, reply)
check("no booking: no skip log", not allowed_logged(), LOGS.records)

reply, _, _ = chat("Ucancel", question, content=CLAIM)
check("only a cancelled booking: still blocked", reply == A._MSG_NEED_CONFIRM_CUSTOMER, reply)

with patch.object(db, "get_upcoming_booking", side_effect=RuntimeError("boom")):
    reply, _, _ = chat("Uflow", question, content=CLAIM)
check("db read fails: blocked", reply == A._MSG_NEED_CONFIRM_CUSTOMER, reply)

A.PENDING_BOOKINGS[key("Uflow")] = draft(18, expires_at=A._utc_stamp_minutes(30))
reply, _, _ = chat("Uflow", question, content=CLAIM)
check("saved booking plus a waiting draft: blocked", reply == A._MSG_NEED_CONFIRM_CUSTOMER, reply)
A.PENDING_BOOKINGS.pop(key("Uflow"), None)

medical = CLAIM + " แนะนำให้กินยาแก้อักเสบค่ะ"
check("medical sample trips the medical guard",
      A._guard_risky_reply(medical, SHOP)[1] == A.GUARD_KIND_MEDICAL, A._guard_risky_reply(medical, SHOP))
reply, _, _ = chat("Uflow", question, content=medical)
check("saved booking: medical guard still blocks", reply == A._medical_guard_message(SHOP), reply)

priced = CLAIM + " ราคา 500 บาทค่ะ"
reply, _, handover = chat("Uflow", question, content=priced)
check("saved booking: price guard warn still alerts", reply == priced and handover, (reply, handover))
with patch.dict(os.environ, {"PRICE_GUARD_MODE": "block"}):
    reply, _, _ = chat("Uflow", question, content=priced)
check("saved booking: price guard block still blocks", reply == A._MSG_PRICE_GUARD_CUSTOMER, reply)

print("TOTAL: %d checks, %d failed" % (len(RESULTS), RESULTS.count(False)))
raise SystemExit(0 if all(RESULTS) else 1)
