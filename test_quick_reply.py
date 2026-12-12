"""LINE quick reply buttons for the confirm prompts (TASK_008).

All data is fictional. LINE is mocked: no real API call is made.

Run: python test_quick_reply.py
"""

import asyncio
import os
import tempfile
from datetime import datetime, timedelta
from unittest.mock import patch

fd, path = tempfile.mkstemp(suffix=".db")
os.close(fd)
os.environ["BOOKING_DB_PATH"] = path
os.environ["SHADOW_COMMITS"] = "0"
os.environ["AI_PROVIDER_ORDER"] = "groq"
os.environ.pop("BOOKING_SINK", None)

import db
import ai_agent as A
import main

db.init_db()

RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append(bool(ok))
    line = ("PASS  " if ok else "FAIL  ") + label
    if not ok:
        line += "   <- " + repr(detail)[:90]
    print(line)


# --- 1. confirm_buttons: which reply gets which buttons ------------------------
summary = A._MSG_PROPOSE_INTRO + "\n\n" + A._booking_summary(
    {
        "customer_name": "คุณทดสอบ ใจดี",
        "phone": "0800000000",
        "service_name": "ทำเล็บเจล",
        "booking_date": "2030-01-10",
        "booking_time": "10:00",
        "note": "-",
    }
) + "\n\n" + A._MSG_PROPOSE_ASK_CONFIRM
cancel_ask = A._MSG_CANCEL_ASK_CONFIRM % {"summary": "ทำเล็บเจล 10 ม.ค. 10:00"}

check("kind: booking summary -> booking", A.confirm_buttons(summary) == "booking", A.confirm_buttons(summary))
check("kind: cancel question -> cancel", A.confirm_buttons(cancel_ask) == "cancel", A.confirm_buttons(cancel_ask))
for name in (
    "_MSG_OK_CUSTOMER", "_MSG_NO_DRAFT", "_MSG_PROPOSE_RETRY", "_MSG_NEED_CONFIRM_CUSTOMER",
    "_MSG_SLOT_TAKEN_CUSTOMER", "_MSG_BAD_TIME_CUSTOMER", "_MSG_BAD_DATE_CUSTOMER",
    "_MSG_CANCEL_NONE_CUSTOMER", "_MSG_CANCEL_DECLINED", "_MSG_FAIL_CUSTOMER", "SYSTEM_ERROR_REPLY",
):
    text = getattr(A, name)
    check("kind: %s -> empty" % name, A.confirm_buttons(text) == "", A.confirm_buttons(text))
check("kind: plain answer -> empty", A.confirm_buttons("ราคาเริ่มต้น 500 บาทค่ะ") == "")
check("kind: empty/None -> empty", A.confirm_buttons("") == "" and A.confirm_buttons(None) == "")

# --- 2. what the buttons send --------------------------------------------------
for kind in ("booking", "cancel"):
    check(
        "button %s: confirm button sends text that counts as confirm" % kind,
        main._CONFIRM_BUTTONS[kind][0][1] == "ยืนยัน" and A._looks_like_confirm(main._CONFIRM_BUTTONS[kind][0][1]),
    )
check("trap1: 'ยืนยันยกเลิก' would NOT be a confirm", A._looks_like_confirm("ยืนยันยกเลิก") is False)
check("edit button text is not a confirm", A._looks_like_confirm(main._CONFIRM_BUTTONS["booking"][1][1]) is False)
check("decline button text is not a confirm", A._looks_like_confirm(main._CONFIRM_BUTTONS["cancel"][1][1]) is False)
check(
    "decline button text is in the fast-path decline set",
    A._normalize_thai(main._CONFIRM_BUTTONS["cancel"][1][1]) in A._CANCEL_DECLINE_EXACT,
)
for kind, pairs in main._CONFIRM_BUTTONS.items():
    for label, sent in pairs:
        check("label <= 20 chars: %s" % label, len(label) <= 20, len(label))
        check("sent text <= 300 chars: %s" % sent, len(sent) <= 300, len(sent))

# --- 3. flows through ask_shop_ai ---------------------------------------------
SHOP = "qrshop"
USER = "U-qr-test"
KEY = (SHOP, USER)
CFG = {
    "shop_id": SHOP,
    "shop_name": "QR Shop",
    "enable_booking": True,
    "apps_script_url": "https://example.invalid/exec",
    "groq_api_key": "gsk_fake",
    "static_knowledge": "ร้านตัวอย่าง",
}
FUTURE = (datetime.now(A.THAI_TZ).date() + timedelta(days=20)).isoformat()
PROVIDER = {"calls": 0, "answer": "ได้ค่ะ [CANCEL_BOOKING]"}


async def fake_groq(*args, **kwargs):
    PROVIDER["calls"] += 1
    return PROVIDER["answer"]


def ask(message):
    with patch.object(A, "_call_groq", fake_groq):
        with patch.object(A, "cancel_booking_in_sheets", return_value=True) as sheet:
            out = asyncio.run(A.ask_shop_ai(CFG, USER, message))
    return out, sheet


uid, state = db.claim_booking(
    SHOP, USER,
    {
        "customer_name": "คุณทดสอบ ใจดี", "phone": "0800000000", "service_name": "ทำเล็บเจล",
        "booking_date": FUTURE, "booking_time": "10:00", "note": "-",
    },
)
check("seed: booking created", state == "new", state)


def status():
    row = db.get_booking(uid)
    return row["status"] if row else None


(reply, _, _), _ = ask("ขอยกเลิกคิว")
check("flow decline: cancel request -> question with cancel kind", A.confirm_buttons(reply) == "cancel", reply[-60:])
check("flow decline: AI called once so far", PROVIDER["calls"] == 1, PROVIDER["calls"])
check("flow decline: pending cancel stored", bool(A.PENDING_CANCELS.get(KEY)))

calls_before = PROVIDER["calls"]
(reply, alert, handover), sheet = ask("ไม่ยกเลิก")
check("flow decline: fixed answer", reply == A._MSG_CANCEL_DECLINED, reply)
check("flow decline: AI NOT called", PROVIDER["calls"] == calls_before, PROVIDER["calls"] - calls_before)
check("flow decline: no alert", alert is None and handover is None)
check("flow decline: booking still alive", status() not in ("cancelled", None), status())
check("flow decline: sheet untouched", sheet.call_count == 0, sheet.call_count)
check("flow decline: pending cancel cleared", not A.PENDING_CANCELS.get(KEY))
check("flow decline: reply has no buttons", A.confirm_buttons(reply) == "")
history = A.CHAT_HISTORIES.get(KEY, [])
check(
    "flow decline: turn saved in history",
    len(history) >= 2 and history[-1].get("text") == A._MSG_CANCEL_DECLINED and history[-2].get("text") == "ไม่ยกเลิก",
    history[-2:],
)

# polite variant
ask("ขอยกเลิกคิว")
calls_before = PROVIDER["calls"]
(reply, _, _), _ = ask("ไม่ยกเลิกค่ะ")
check("flow decline polite: fixed answer, AI not called", reply == A._MSG_CANCEL_DECLINED and PROVIDER["calls"] == calls_before, reply)
check("flow decline polite: booking alive", status() not in ("cancelled", None), status())

# other deny words keep the old behaviour: pending cleared, AI is asked
ask("ขอยกเลิกคิว")
check("flow other deny: pending stored", bool(A.PENDING_CANCELS.get(KEY)))
PROVIDER["answer"] = "ได้ค่ะ ขอทราบวันที่ต้องการเลื่อนไหมคะ"
calls_before = PROVIDER["calls"]
(reply, _, _), _ = ask("ขอเลื่อนได้ไหม")
check("flow other deny: AI called", PROVIDER["calls"] == calls_before + 1, PROVIDER["calls"] - calls_before)
check("flow other deny: pending cleared", not A.PENDING_CANCELS.get(KEY))
check("flow other deny: booking alive", status() not in ("cancelled", None), status())
check("flow other deny: not the fixed decline answer", reply != A._MSG_CANCEL_DECLINED, reply)

# "ไม่เป็นไร" is ambiguous: not in the decline set
PROVIDER["answer"] = "ได้ค่ะ [CANCEL_BOOKING]"
ask("ขอยกเลิกคิว")
PROVIDER["answer"] = "รับทราบค่ะ"
calls_before = PROVIDER["calls"]
(reply, _, _), _ = ask("ไม่เป็นไร")
check("flow ambiguous: goes to AI", PROVIDER["calls"] == calls_before + 1 and reply != A._MSG_CANCEL_DECLINED, reply)

# an expired pending cancel is dropped and the message goes to the AI
PROVIDER["answer"] = "ได้ค่ะ [CANCEL_BOOKING]"
ask("ขอยกเลิกคิว")
A.PENDING_CANCELS[KEY] = {"booking_uid": uid, "expires_at": "2000-01-01 00:00:00"}
PROVIDER["answer"] = "รับทราบค่ะ"
calls_before = PROVIDER["calls"]
(reply, _, _), _ = ask("ไม่ยกเลิก")
check("flow expired: AI called, no fixed answer", PROVIDER["calls"] == calls_before + 1 and reply != A._MSG_CANCEL_DECLINED, reply)

# confirm after the question: booking is cancelled
PROVIDER["answer"] = "ได้ค่ะ [CANCEL_BOOKING]"
(reply, _, _), _ = ask("ขอยกเลิกคิว")
check("flow confirm: question again with cancel kind", A.confirm_buttons(reply) == "cancel", reply[-60:])
calls_before = PROVIDER["calls"]
(reply, alert, _), sheet = ask("ยืนยัน")
check("flow confirm: AI not called", PROVIDER["calls"] == calls_before, PROVIDER["calls"] - calls_before)
check("flow confirm: booking cancelled", status() == "cancelled", status())
check("flow confirm: sheet helper called", sheet.call_count == 1, sheet.call_count)
check("flow confirm: reply has no buttons", A.confirm_buttons(reply) == "")

# --- 4. main.py: buttons on the outgoing LINE messages ---------------------------
class FakeApi:
    def __init__(self, fail_reply=False):
        self.replies = []
        self.pushes = []
        self.fail_reply = fail_reply

    async def reply_message(self, request):
        if self.fail_reply:
            raise RuntimeError("reply token expired")
        self.replies.append(request)

    async def push_message(self, request):
        self.pushes.append(request)


class FakeClient:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc_info):
        return False


def run_process(reply_text, fail_reply=False, token="rt-1"):
    api = FakeApi(fail_reply=fail_reply)

    async def fake_ask(config, user_id, user_message):
        return reply_text, None, None

    line_cfg = {"shop_id": "qrmain", "shop_name": "QR Main", "line_token": "tok-fake", "admin_ids": []}
    with patch.object(main, "ask_shop_ai", fake_ask), \
         patch.object(main, "AsyncApiClient", lambda cfg: FakeClient()), \
         patch.object(main, "AsyncMessagingApi", lambda client: api):
        asyncio.run(main._process_user_text(line_cfg, "U-qr-main", "สวัสดี", token))
    return api


def items_of(message):
    qr = message.quick_reply
    if qr is None:
        return None
    return [(i.action.label, i.action.text, i.action.type) for i in qr.items]


BOOKING_BUTTONS = [("✅ ยืนยันจอง", "ยืนยัน", "message"), ("✏️ แก้ไข", "ขอแก้ไข", "message")]
CANCEL_BUTTONS = [("✅ ยืนยันยกเลิก", "ยืนยัน", "message"), ("↩️ ไม่ยกเลิก", "ไม่ยกเลิก", "message")]

api = run_process(summary)
msg_sent = api.replies[0].messages[0] if api.replies else None
check("main booking: sent by reply", len(api.replies) == 1 and not api.pushes, (len(api.replies), len(api.pushes)))
check("main booking: 2 buttons per table", msg_sent is not None and items_of(msg_sent) == BOOKING_BUTTONS, msg_sent and items_of(msg_sent))
check("main booking: text unchanged", msg_sent is not None and msg_sent.text == summary.strip())

api = run_process(cancel_ask)
msg_sent = api.replies[0].messages[0] if api.replies else None
check("main cancel: 2 buttons per table", msg_sent is not None and items_of(msg_sent) == CANCEL_BUTTONS, msg_sent and items_of(msg_sent))

api = run_process(summary, fail_reply=True)
msg_sent = api.pushes[0].messages[0] if api.pushes else None
check("main fallback push: buttons kept", msg_sent is not None and items_of(msg_sent) == BOOKING_BUTTONS, msg_sent and items_of(msg_sent))

api = run_process(cancel_ask, token="")
msg_sent = api.pushes[0].messages[0] if api.pushes else None
check("main push without reply token: buttons kept", msg_sent is not None and items_of(msg_sent) == CANCEL_BUTTONS, msg_sent and items_of(msg_sent))

for label, text in (
    ("plain answer", "ราคาเริ่มต้น 500 บาทค่ะ"),
    ("saved ok", A._MSG_OK_CUSTOMER % {"summary": "x", "shop": "QR"}),
    ("decline answer", A._MSG_CANCEL_DECLINED),
    ("error reply", A.SYSTEM_ERROR_REPLY),
):
    api = run_process(text)
    msg_sent = api.replies[0].messages[0] if api.replies else None
    check("main %s: no quick_reply" % label, msg_sent is not None and msg_sent.quick_reply is None, msg_sent and items_of(msg_sent))

# a system error reply (ask_shop_ai raises) has no buttons
api = FakeApi()


async def raising_ask(config, user_id, user_message):
    raise RuntimeError("boom")


with patch.object(main, "ask_shop_ai", raising_ask), \
     patch.object(main, "AsyncApiClient", lambda cfg: FakeClient()), \
     patch.object(main, "AsyncMessagingApi", lambda client: api), \
     patch.object(main, "_notify_admins_of_failure", lambda *a, **k: asyncio.sleep(0)):
    asyncio.run(main._process_user_text(
        {"shop_id": "qrmain", "shop_name": "QR Main", "line_token": "tok-fake", "admin_ids": []},
        "U-qr-main", "x", "rt-err",
    ))
check("main exception path: reply without quick_reply", len(api.replies) == 1 and api.replies[0].messages[0].quick_reply is None)

# coalesced messages: the buttons follow the final reply
api = FakeApi()


async def booking_ask(config, user_id, user_message):
    return summary, None, None


key = ("qrmain", "U-qr-coalesce")
main._COALESCE_BUFFERS[key] = {
    "config": {"shop_id": "qrmain", "shop_name": "QR Main", "line_token": "tok-fake", "admin_ids": []},
    "texts": ["ชื่อ คุณทดสอบ", "เบอร์ 0800000000"],
    "reply_token": "rt-co",
}
with patch.object(main, "ask_shop_ai", booking_ask), \
     patch.object(main, "AsyncApiClient", lambda cfg: FakeClient()), \
     patch.object(main, "AsyncMessagingApi", lambda client: api):
    asyncio.run(main._flush_coalesce_buffer(key, 0))
check(
    "main coalesce: buttons on the combined reply",
    len(api.replies) == 1 and items_of(api.replies[0].messages[0]) == BOOKING_BUTTONS,
    api.replies and items_of(api.replies[0].messages[0]),
)

# other senders never attach buttons
api = FakeApi()
asyncio.run(main._reply_or_push(api, "qrmain", "U-x", "rt-x", "รหัสของคุณคือ U-x"))
check("main _reply_or_push default: no quick_reply", api.replies[0].messages[0].quick_reply is None)

os.unlink(path)
failed = RESULTS.count(False)
print("")
print("TOTAL: %d checks, %d failed" % (len(RESULTS), failed))
raise SystemExit(1 if failed else 0)
