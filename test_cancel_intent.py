"""Cancel tag sent at the wrong moment (TASK_013).

A status question must not start a cancel, and a bare number must not pick a
booking from a list the AI wrote itself.

All data is fictional. The AI, the sheet and LINE are mocked: no real API call.

Run: python test_cancel_intent.py
"""

import asyncio
import hashlib
import logging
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
os.environ.pop("DEFAULT_SERVICE_MINUTES", None)
os.environ.pop("SHOP_CAPACITY", None)

import db
import ai_agent as A

db.init_db()

RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append(bool(ok))
    line = ("PASS  " if ok else "FAIL  ") + label
    if not ok:
        line += "   <- " + repr(detail)[:200]
    print(line)


class Capture(logging.Handler):
    def __init__(self):
        super().__init__()
        self.records = []

    def emit(self, record):
        self.records.append((record.levelno, record.getMessage()))


LOGS = Capture()
logging.getLogger("ai_agent").addHandler(LOGS)
logging.getLogger("ai_agent").setLevel(logging.INFO)


def logged(text):
    return [message for _, message in LOGS.records if text in message]


SHOP = "intentshop"
CFG = {
    "shop_id": SHOP,
    "shop_name": "Intent Shop",
    "enable_booking": True,
    "apps_script_url": "https://example.invalid/exec",
    "groq_api_key": "gsk_fake",
    "static_knowledge": "ร้านตัวอย่าง",
}
TODAY = datetime.now(A.THAI_TZ).date()
CANCEL_TAG = "ได้ค่ะ [CANCEL_BOOKING]"
AI = {"calls": 0, "answer": CANCEL_TAG, "system": ""}
SHEET = []


def seed(user, name, offset, when="13:00", service="ทาสีเจล"):
    uid, state = db.claim_booking(
        SHOP,
        user,
        {
            "customer_name": name,
            "phone": "0800000000",
            "service_name": service,
            "booking_date": (TODAY + timedelta(days=offset)).isoformat(),
            "booking_time": when,
            "note": "-",
        },
    )
    assert state == "new", (user, name, state)
    return uid


def active(*uids):
    return all(db.get_booking(uid)["status"] != "cancelled" for uid in uids)


async def fake_groq(*args, **kwargs):
    AI["calls"] += 1
    AI["system"] = kwargs["system_instruction"]
    return AI["answer"]


def fake_sheet(**kwargs):
    SHEET.append(kwargs.get("booking_uid"))
    return True


def ask(user, message, answer=CANCEL_TAG, cfg=CFG):
    """Send one message; returns (reply, number of AI calls it made)."""
    AI["answer"] = answer
    before = AI["calls"]
    with patch.object(A, "_call_groq", fake_groq), \
            patch.object(A, "cancel_booking_in_sheets", side_effect=fake_sheet), \
            patch.object(A, "save_booking_to_sheets", return_value=True):
        reply = asyncio.run(A.ask_shop_ai(cfg, user, message))[0]
    return reply, AI["calls"] - before


def pending(user):
    return A.PENDING_CANCELS.get((SHOP, user))


def history(user):
    return A.CHAT_HISTORIES.get((SHOP, user)) or []


def saved_turn(user, message, reply):
    turns = history(user)[-2:]
    return (
        [t["text"] for t in turns] == [message, reply]
        and not any("CANCEL_BOOKING" in t["text"] for t in turns)
    )


# 1. The status question detector ------------------------------------------------
STATUS = [
    # the spec table
    "ยกเลิกแล้วใช่ไหมคะ", "ยกเลิกให้แล้วใช่มั้ย", "ยกเลิกหรือยังคะ", "ยกเลิกแล้วหรอ",
    "คิวยกเลิกแล้วยัง", "ยกเลิกแล้ว?",
    # added
    "คิวยังอยู่ไหมคะ", "จองแล้วหรือยังคะ", "ยกเลิกเรียบร้อยแล้วใช่ไหมครับ", "ยกเลิกแล้วใช่รึเปล่า",
    "ยกเลิกแล้วใช่ป่ะ", "ยกเลิกไปแล้วใช่มั๊ยคะ", "ยกเลิกแล้วใช่?",
]
REQUEST = [
    # the spec table
    "ขอยกเลิกคิวค่ะ", "ยกเลิกคิวได้ไหมคะ", "ขอยกเลิกได้มั้ย", "ยกเลิกคิวของมะปรางได้ไหม",
    "ไม่ไปแล้ว ยกเลิกให้หน่อย", "เปลี่ยนใจแล้วค่ะ ขอยกเลิก",
    # added
    "ไม่ไปแล้ว ยกเลิกได้ไหมคะ", "เปลี่ยนใจแล้ว ขอยกเลิกได้มั้ย", "ยกเลิกเลยแล้วกันได้ไหม",
    "ไม่ว่างแล้ว ยังไงยกเลิกให้หน่อย", "ยกเลิกยังไงคะ", "ยังไม่ยกเลิกให้อีกหรือยังไง ยกเลิกเลย",
    "ยกเลิกแล้วใช่ไหม ถ้ายังช่วยยกเลิกให้หน่อย", "ยกเลิกให้หรือยัง ถ้ายังรบกวนยกเลิกด้วย",
]
for message in STATUS:
    check("status question: " + message, A._is_cancel_status_question(message))
for message in REQUEST:
    check("not a status question: " + message, not A._is_cancel_status_question(message))

# 2. The real bug: cancel one of two bookings, then ask whether it is done ---------
keep = seed("U-b", "พลอย", 3, "13:00")
drop = seed("U-b", "น้ำหวาน", 4, "14:00", "สปามือ")
ask("U-b", "ขอยกเลิกคิวค่ะ")
ask("U-b", "คิวที่ 2")
ask("U-b", "ยืนยัน")
check("flow: the second booking is cancelled", not active(drop) and active(keep))

LOGS.records.clear()
SHEET.clear()
question = "ยกเลิกแล้วใช่ไหมคะ"
reply, calls = ask("U-b", question)
print("---\n" + reply + "\n---")
check("status: the AI was asked and sent the tag", calls == 1, calls)
check("status: shows the booking that is left", "นัดหมายที่ยังไม่ยกเลิก 1 คิว" in reply and "• พลอย · " in reply, reply)
check("status: the cancelled booking is not shown", "น้ำหวาน" not in reply, reply)
check("status: ends with how to cancel", reply.endswith(A._MSG_CANCEL_STATUS_TAIL), reply)
check("status: no buttons", A.confirm_buttons(reply) == "" and A.cancel_choice_buttons(reply) == ())
check("status: no pending cancel", not pending("U-b"), pending("U-b"))
check("status: turn saved without the tag", saved_turn("U-b", question, reply), history("U-b")[-2:])
check("status: log line", logged("cancel tag ignored: status question"))
check(
    "status: logs carry no name, phone or message",
    not (logged("พลอย") or logged("0800000000") or logged(question)),
    LOGS.records,
)
ask("U-b", "ยืนยัน", answer="ค่ะ")
check("status then confirm word: nothing cancelled", active(keep) and not SHEET, SHEET)

# A status question while the confirm step is waiting clears it.
uid_w = seed("U-w", "มะปราง", 5, "13:00")
ask("U-w", "ขอยกเลิกคิวค่ะ")
reply, _ = ask("U-w", question)
check("waiting confirm + status question: status text", reply.endswith(A._MSG_CANCEL_STATUS_TAIL), reply)
ask("U-w", "ยืนยัน", answer="ค่ะ")
check("waiting confirm + status question: booking kept", active(uid_w) and not pending("U-w"))

# 3. No booking, and more bookings than the list shows ----------------------------
reply, _ = ask("U-none", question)
check(
    "no booking: fixed wording",
    reply == "ระบบไม่พบนัดหมายที่ยังไม่ยกเลิกค่ะ หากเคยจองไว้ก่อนหน้านี้ แจ้งชื่อและวันที่จองมาได้เลยนะคะ",
    reply,
)
check("no booking: no buttons, no pending", A.confirm_buttons(reply) == "" and not pending("U-none"))
check("no booking: turn saved", saved_turn("U-none", question, reply), history("U-none"))

many = [seed("U-many", "ลูกค้า%d" % i, 10 + i, "15:00") for i in range(A.CANCEL_LIST_LIMIT + 2)]
reply, _ = ask("U-many", question)
check("many: count is the total", "%d คิว" % len(many) in reply, reply)
check("many: shows the limit", reply.count("• ") == A.CANCEL_LIST_LIMIT, reply)
check("many: says how many more", A._MSG_CANCEL_STATUS_MORE % 2 in reply, reply)
check("many: no buttons", A.confirm_buttons(reply) == "" and active(*many))

# 4. A request phrased as a question still starts the cancel ----------------------
ask_request = "ยกเลิกคิวได้ไหมคะ"
uid_one = seed("U-one", "แพรว", 6, "13:00")
reply, _ = ask("U-one", ask_request)
check("request, 1 booking: confirm step", A.confirm_buttons(reply) == "cancel", reply)
check("request, 1 booking: pending on that booking", (pending("U-one") or {}).get("booking_uid") == uid_one)

two = [seed("U-two", "ฝน", 7, "13:00"), seed("U-two", "ดาว", 8, "13:00")]
reply, _ = ask("U-two", ask_request)
check("request, 2 bookings: list", A.confirm_buttons(reply) == "cancel_choice", reply)
check("request, 2 bookings: no extra sentence", reply.startswith("คุณมีนัดหมาย"), reply)

# 5. A number that answers a list the AI wrote ------------------------------------
num = [seed("U-num", "เอม", 9, "10:00"), seed("U-num", "บีม", 9, "16:00")]
LOGS.records.clear()
SHEET.clear()
reply, calls = ask("U-num", "1")
print("---\n" + reply + "\n---")
check("number: the AI was asked", calls == 1, calls)
check("number: starts with choose again", reply.startswith(A._MSG_CANCEL_CHOOSE_AGAIN + "\n\n"), reply)
check("number: ends with the list tail", reply.endswith(A._MSG_CANCEL_LIST_TAIL), reply)
check("number: buttons for both", [t for _, t in A.cancel_choice_buttons(reply)] == ["คิวที่ 1", "คิวที่ 2"])
check("number: nothing picked", "booking_uid" not in (pending("U-num") or {}), pending("U-num"))
check("number: nothing cancelled", active(*num) and not SHEET, SHEET)
check("number: turn saved", saved_turn("U-num", "1", reply), history("U-num")[-2:])
check("number: log line", logged("cancel choices shown after number"))
reply, calls = ask("U-num", "9")
check(
    "number: a wrong choice repeats the list without the sentence",
    calls == 0 and reply.startswith(A._MSG_CANCEL_BAD_CHOICE) and A._MSG_CANCEL_CHOOSE_AGAIN not in reply,
    reply,
)
ask("U-num", "ยืนยัน")
check("number: confirm word cancels nothing", active(*num) and not SHEET, SHEET)

other = [seed("U-num2", "อิง", 11, "10:00"), seed("U-num2", "อ้อม", 11, "16:00")]
reply, _ = ask("U-num2", "คิวที่ ๒")
check("number: Thai digits too", reply.startswith(A._MSG_CANCEL_CHOOSE_AGAIN) and active(*other), reply)

seed("U-num1", "จูน", 12, "13:00")
reply, _ = ask("U-num1", "1")
check("number, 1 booking: the usual confirm step", reply.startswith("พบรายการนัดหมาย"), reply)

# 6. A database read failure starts nothing ---------------------------------------
uid_f = seed("U-fail", "กิ๊ฟ", 13, "13:00")


def broken(*args, **kwargs):
    raise RuntimeError("db down")


with patch.object(db, "list_upcoming_bookings", broken):
    try:
        ask("U-fail", question)
        raised = False
    except RuntimeError:
        raised = True
check("db failure: raises as the tag path does today", raised)
check("db failure: no pending, nothing cancelled", not pending("U-fail") and active(uid_f))

# 7. The prompt -------------------------------------------------------------------
RULE_CANCEL = (
    "- หากลูกค้าต้องการยกเลิกคิว (รวมถึงบอกว่าไม่ไปแล้ว) ให้ตอบรับสั้น ๆ และแนบแท็ก [CANCEL_BOOKING] "
    "ไว้บรรทัดสุดท้ายทันที แม้ลูกค้ามีหลายคิว ห้ามแสดงรายการคิวเองหรือถามว่าจะยกเลิกคิวไหน ระบบจะให้ลูกค้าเลือกเอง"
)
RULE_STATUS = (
    "- หากลูกค้าแค่ถามสถานะ (เช่น ยกเลิกแล้วใช่ไหม, คิวยังอยู่ไหม, จองแล้วหรือยัง) "
    "ห้ามใส่แท็ก [CANCEL_BOOKING] ให้ตอบจากประวัติการสนทนา"
)
OLD_RULE = "- หากลูกค้าเปลี่ยนใจหรือยกเลิกการจองคิว ให้ตอบรับอย่างสุภาพ"
# SHA-256 of the system instruction built by the code before TASK_013, with the
# cancel rule replaced by a marker. A task that changes another part of the
# prompt on purpose has to update these.
BEFORE_BOOKING_ON = "4b68c118280f2fcad4a5fe940463cc3d4678020b46c3b8426243890729fbe162"
BEFORE_BOOKING_OFF = "8005c39bbf7a33429d02b872bc6217a9e40ad558a2aa6adbf74b169968fa46ee"


def system_for(user, enabled):
    cfg = dict(CFG, shop_id="promptshop", shop_name="Prompt Shop", enable_booking=enabled)
    with patch.object(A, "_get_thai_now_text", lambda: "NOW"):
        ask(user, "สวัสดี", answer="ค่ะ", cfg=cfg)
    return AI["system"]


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


system = system_for("U-prompt-on", True)
block = RULE_CANCEL + "\n" + RULE_STATUS
check("prompt: the two new lines, once", system.count(block) == 1)
check("prompt: the old line is gone", OLD_RULE not in system)
check("prompt: nothing else changed", digest(system.replace(block, "<CANCEL RULE>")) == BEFORE_BOOKING_ON)
system = system_for("U-prompt-off", False)
check("prompt: shop without booking is unchanged", digest(system) == BEFORE_BOOKING_OFF)

print()
print("TOTAL: %d checks, %d failed" % (len(RESULTS), RESULTS.count(False)))
raise SystemExit(0 if all(RESULTS) else 1)
