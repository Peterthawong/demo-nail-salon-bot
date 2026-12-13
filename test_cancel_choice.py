"""Choosing which booking to cancel when a customer has several (TASK_012).

All data is fictional. The AI, the sheet and LINE are mocked: no real API call.

Run: python test_cancel_choice.py
"""

import asyncio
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
import main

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
    return any(text in message for _, message in LOGS.records)


SHOP = "choiceshop"
CFG = {
    "shop_id": SHOP,
    "shop_name": "Choice Shop",
    "enable_booking": True,
    "apps_script_url": "https://example.invalid/exec",
    "groq_api_key": "gsk_fake",
    "static_knowledge": "ร้านตัวอย่าง",
}
TODAY = datetime.now(A.THAI_TZ).date()
CANCEL_TAG = "ได้ค่ะ [CANCEL_BOOKING]"
AI = {"calls": 0, "answer": CANCEL_TAG}
SHEET = []


def day(offset):
    return (TODAY + timedelta(days=offset)).isoformat()


def seed(user, name, offset, when="13:00", service="ทาสีเจล", shop=SHOP):
    uid, state = db.claim_booking(
        shop,
        user,
        {
            "customer_name": name,
            "phone": "0800000000",
            "service_name": service,
            "booking_date": day(offset),
            "booking_time": when,
            "note": "-",
        },
    )
    assert state == "new", (user, name, state)
    return uid


def status(uid):
    return db.get_booking(uid)["status"]


def active(*uids):
    return all(status(uid) != "cancelled" for uid in uids)


async def fake_groq(*args, **kwargs):
    AI["calls"] += 1
    return AI["answer"]


def fake_sheet(**kwargs):
    SHEET.append(kwargs.get("booking_uid"))
    return True


def ask(user, message, answer=CANCEL_TAG):
    """Send one message; returns (reply, number of AI calls it made)."""
    AI["answer"] = answer
    before = AI["calls"]
    with patch.object(A, "_call_groq", fake_groq), \
            patch.object(A, "cancel_booking_in_sheets", side_effect=fake_sheet), \
            patch.object(A, "save_booking_to_sheets", return_value=True):
        reply = asyncio.run(A.ask_shop_ai(CFG, user, message))[0]
    return reply, AI["calls"] - before


def pending(user):
    return A.PENDING_CANCELS.get((SHOP, user))


def history(user):
    return A.CHAT_HISTORIES.get((SHOP, user)) or []


def check_turn(label, user, message, reply):
    last = history(user)[-2:]
    ok = (
        len(last) == 2
        and last[0] == {"role": "user", "text": message}
        and last[1] == {"role": "model", "text": reply}
        and "CANCEL_BOOKING" not in reply
    )
    check(label + ": turn saved", ok, last)


def labels(reply):
    quick_reply = main._buttons_for(reply)
    if quick_reply is None:
        return []
    return [(item.action.label, item.action.text) for item in quick_reply.items]


DECLINE = ("↩️ ไม่ยกเลิก", "ไม่ยกเลิก")
CONFIRM_PAIRS = [("✅ ยืนยันยกเลิก", "ยืนยัน"), DECLINE]


def short(offset):
    d = TODAY + timedelta(days=offset)
    return "%d %s" % (d.day, A._THAI_MONTHS_SHORT[d.month])


# --- 1. the real bug, end to end -----------------------------------------------
print("\n# 1. two bookings, cancel the second")
u1 = seed("U1", "เอม", 10, "13:00", "ทาสีเจล")
u2 = seed("U1", "บีม", 11, "14:00", "ต่อเล็บ")
reply, calls = ask("U1", "ขอยกเลิกคิว")
print(reply)
print(labels(reply))
check("list: kind cancel_choice", A.confirm_buttons(reply) == "cancel_choice", reply)
check("list: header counts 2", reply.startswith(A._MSG_CANCEL_LIST_HEAD % 2), reply)
check("list: line 1", "1) เอม · ทาสีเจล · %s เวลา 13:00" % A._thai_date_display(day(10)) in reply, reply)
check("list: line 2", "2) บีม · ต่อเล็บ · %s เวลา 14:00" % A._thai_date_display(day(11)) in reply, reply)
check("list: no 'more' line", "ไม่ได้แสดง" not in reply, reply)
check("list: 3 buttons", [sent for _, sent in labels(reply)] == ["คิวที่ 1", "คิวที่ 2", "ไม่ยกเลิก"], labels(reply))
check("list: labels have number, date, time",
      labels(reply)[0][0].startswith("1) %s 13:00" % short(10))
      and labels(reply)[1][0].startswith("2) %s 14:00" % short(11)), labels(reply))
check("list: nothing cancelled", active(u1, u2))
check("list: pending holds both uids", pending("U1")["choices"] == [u1, u2], pending("U1"))
check("list: log shown n=2", logged("cancel choices shown n=2"), LOGS.records)
check_turn("list", "U1", "ขอยกเลิกคิว", reply)

reply, calls = ask("U1", "คิวที่ 2")
print(reply)
check("pick: AI not called", calls == 0, calls)
check("pick: confirm question of booking 2",
      reply == A._MSG_CANCEL_ASK_CONFIRM % {"summary": A._cancel_summary(db.get_booking(u2))}, reply)
check("pick: usual cancel buttons", labels(reply) == CONFIRM_PAIRS, labels(reply))
check("pick: pending holds uid 2 only",
      pending("U1").get("booking_uid") == u2 and "choices" not in pending("U1"), pending("U1"))
check("pick: nothing cancelled yet", active(u1, u2))
check("pick: log picked idx=2", logged("cancel choice picked idx=2"), LOGS.records)
check_turn("pick", "U1", "คิวที่ 2", reply)

SHEET.clear()
reply, calls = ask("U1", "ยืนยัน")
check("confirm: booking 2 cancelled", status(u2) == "cancelled", status(u2))
check("confirm: booking 1 kept", active(u1), status(u1))
check("confirm: sheet got uid 2", SHEET == [u2], SHEET)
check("confirm: AI not called", calls == 0, calls)
check("confirm: log by uid", logged("cancel by uid uid=%s" % u2[:8]), LOGS.records)
check_turn("confirm", "U1", "ยืนยัน", reply)

# --- 2. one booking: unchanged for the customer -------------------------------
print("\n# 2. one booking")
only = seed("U2", "เอม", 12)
reply, _ = ask("U2", "ขอยกเลิกคิว")
check("one: same question as before",
      reply == A._MSG_CANCEL_ASK_CONFIRM % {"summary": A._cancel_summary(db.get_booking(only))}, reply)
check("one: same buttons as before", labels(reply) == CONFIRM_PAIRS, labels(reply))
check("one: pending holds its uid", pending("U2").get("booking_uid") == only, pending("U2"))
ask("U2", "ยืนยัน")
check("one: cancelled", status(only) == "cancelled", status(only))

# --- 3. a nearer booking appears between the question and the confirm ----------
print("\n# 3. nearer booking appears")
shown = seed("U3", "เอม", 20)
ask("U3", "ขอยกเลิกคิว")
nearer = seed("U3", "บีม", 13)
ask("U3", "ยืนยัน")
check("nearer: the shown booking is cancelled", status(shown) == "cancelled", status(shown))
check("nearer: the new booking is kept", active(nearer), status(nearer))

# --- 4. every way of picking a number ------------------------------------------
print("\n# 4. choice formats")
a = seed("U4", "เอม", 14, "09:00")
b = seed("U4", "บีม", 14, "15:00")
for message in ["2", "๒", "คิวที่ 2", "คิว 2", "ข้อ 2", "ยกเลิกคิวที่ 2", "คิวที่ ๒ ค่ะ", "ข้อที่ 2"]:
    ask("U4", "ขอยกเลิกคิว")
    reply, calls = ask("U4", message)
    check("format %r -> booking 2" % message,
          calls == 0 and pending("U4").get("booking_uid") == b and A.confirm_buttons(reply) == "cancel", reply)
    check("format %r is not a confirm" % message, not A._looks_like_confirm(message))
    check("format %r cancels nothing" % message, active(a, b))

# --- 5. other messages during the choice step -----------------------------------
print("\n# 5. choice step")
listing, _ = ask("U4", "ขอยกเลิกคิว")
expires = pending("U4")["expires_at"]
for message in ["9", "0", "คิวที่ 3"]:
    reply, calls = ask("U4", message)
    check("number %r out of list: list again" % message,
          reply == A._MSG_CANCEL_BAD_CHOICE + "\n\n" + listing and calls == 0, reply)
    check("number %r: same buttons" % message, labels(reply) == labels(listing), labels(reply))
    check("number %r: pending kept, not extended" % message,
          pending("U4")["choices"] == [a, b] and pending("U4")["expires_at"] == expires, pending("U4"))
    check_turn("number %r" % message, "U4", message, reply)

for message in ["ยืนยัน", "ตกลง", "โอเคค่ะ"]:
    reply, calls = ask("U4", message)
    check("%r before picking: asked to pick first" % message,
          reply == A._MSG_CANCEL_PICK_FIRST + "\n\n" + listing and calls == 0, reply)
    check("%r before picking: nothing cancelled" % message, active(a, b))
    check("%r before picking: buttons shown" % message, labels(reply) == labels(listing), labels(reply))
    check_turn("%r before picking" % message, "U4", message, reply)

reply, calls = ask("U4", "ไม่ยกเลิก")
check("decline: fixed answer, AI not called", reply == A._MSG_CANCEL_DECLINED and calls == 0, reply)
check("decline: pending cleared", not pending("U4"), pending("U4"))
check("decline: nothing cancelled", active(a, b))
check_turn("decline", "U4", "ไม่ยกเลิก", reply)

ask("U4", "ขอยกเลิกคิว")
reply, calls = ask("U4", "ร้านเปิดกี่โมงคะ", answer="เปิด 10:00 ค่ะ")
check("other message: goes to the AI", calls == 1 and reply == "เปิด 10:00 ค่ะ", reply)
check("other message: pending cleared", not pending("U4"), pending("U4"))
reply, _ = ask("U4", "2", answer="ต้องการสอบถามอะไรคะ")
check("number after that: goes to the AI", not pending("U4") and active(a, b), reply)

A.PENDING_CANCELS[(SHOP, "U4")] = {"choices": [a, b], "list_text": listing, "expires_at": "2000-01-01 00:00:00"}
reply, calls = ask("U4", "คิวที่ 2", answer="ค่ะ")
check("expired: goes to the AI", calls == 1 and reply == "ค่ะ", reply)
check("expired: pending cleared, nothing cancelled", not pending("U4") and active(a, b), pending("U4"))

ask("U4", "ขอยกเลิกคิว")
db.cancel_booking_by_uid(SHOP, "U4", b)
reply, calls = ask("U4", "คิวที่ 2")
check("picked booking already cancelled: none reply", reply == A._MSG_CANCEL_NONE_CUSTOMER and calls == 0, reply)
check("picked booking already cancelled: pending cleared", not pending("U4"), pending("U4"))
check("picked booking already cancelled: other one kept", active(a))
check_turn("picked booking already cancelled", "U4", "คิวที่ 2", reply)

# --- 6. name match -------------------------------------------------------------
print("\n# 6. name match")
own = seed("U5", "เอม", 15, "10:00")
friend = seed("U5", "คุณ บีม ใจดี", 16, "11:00")
again = seed("U5", "เอม", 17, "12:00")
reply, _ = ask("U5", "ขอยกเลิกคิวของบีมใจดีค่ะ")
check("one match: straight to confirm",
      A.confirm_buttons(reply) == "cancel" and pending("U5").get("booking_uid") == friend, reply)
check("one match: log n=1", logged("cancel name match n=1"), LOGS.records)
check_turn("one match", "U5", "ขอยกเลิกคิวของบีมใจดีค่ะ", reply)
reply, _ = ask("U5", "ไม่ยกเลิก")
check("one match then decline: kept", active(friend) and reply == A._MSG_CANCEL_DECLINED, reply)

reply, _ = ask("U5", "ขอยกเลิกคิวของเอม")
print(reply)
check("two matches: list of those two", pending("U5")["choices"] == [own, again], pending("U5"))
check("two matches: name header", reply.startswith(A._MSG_CANCEL_LIST_HEAD_NAME % 2), reply)
check("two matches: friend not listed", "บีม" not in reply, reply)
check("two matches: 2 + decline buttons", len(labels(reply)) == 3, labels(reply))
check_turn("two matches", "U5", "ขอยกเลิกคิวของเอม", reply)

reply, _ = ask("U5", "ขอยกเลิกคิวของแนน")
check("no match: full list", pending("U5")["choices"] == [own, friend, again], pending("U5"))
check("name match is from this message only", reply.startswith(A._MSG_CANCEL_LIST_HEAD % 3), reply)
check("name log has no name", not any("cancel name match" in m and "เอม" in m for _, m in LOGS.records))

check("1-letter name never matches",
      A._bookings_named_in([{"customer_name": "ก"}], "ยกเลิกของก") == [])
check("'คุณ' alone never matches",
      A._bookings_named_in([{"customer_name": "คุณ"}], "คุณช่วยยกเลิกคิว") == [])

# --- 7. more than five bookings --------------------------------------------------
print("\n# 7. six bookings")
six = [seed("U6", "เอม", 21 + i, "%02d:00" % (10 + i)) for i in range(5)]
six.append(seed("U6", "ดาว", 30, "16:00"))
reply, _ = ask("U6", "ขอยกเลิกคิว")
print(reply)
check("six: header counts 6", reply.startswith(A._MSG_CANCEL_LIST_HEAD % 6), reply)
check("six: five nearest listed", pending("U6")["choices"] == six[:5] and "6) " not in reply, pending("U6"))
check("six: 'more' line says 1", A._MSG_CANCEL_LIST_MORE % 1 in reply, reply)
check("six: 5 buttons + decline", len(labels(reply)) == 6 and labels(reply)[-1] == DECLINE, labels(reply))
check("six: no promise of a call back", "ติดต่อกลับ" not in reply, reply)
reply, _ = ask("U6", "6")
check("six: number 6 is not offered", reply.startswith(A._MSG_CANCEL_BAD_CHOICE) and active(*six), reply)
reply, _ = ask("U6", "ขอยกเลิกคิวของดาว")
check("six: name reaches the hidden booking", pending("U6").get("booking_uid") == six[5], pending("U6"))

# --- 8. button labels -------------------------------------------------------------
print("\n# 8. labels")
seed("U7", "กอ", 40, "09:00")
seed("U7", "ณัฐธิดารัตน์ นามสมมติยาวมาก", 41, "09:30")
seed("U7", "เอ · บี\nซี", 42, "10:00", "ทำเล็บ · สปา")
reply, _ = ask("U7", "ขอยกเลิกคิว")
print(reply)
pairs = labels(reply)
print(pairs)
check("labels: every label <= 20", all(len(label) <= 20 for label, _ in pairs), [len(x) for x, _ in pairs])
check("labels: sent text never says ยกเลิก except decline",
      all("ยกเลิก" not in sent for _, sent in pairs[:-1]), pairs)
check("labels: short name shown whole", pairs[0][0] == "1) %s 09:00 กอ" % short(40), pairs[0])
check("labels: long name left out, not cut", pairs[1][0] == "2) %s 09:30" % short(41), pairs[1])
check("labels: separators in name/service do not break the list",
      len(pairs) == 4 and "3) เอ บี ซี · ทำเล็บ สปา · " in reply, reply)
check("labels: every month parses",
      all(
          len(A.cancel_choice_buttons(A._cancel_list_text(
              [{"customer_name": "เอม", "service_name": "x", "booking_date": "2030-%02d-05" % m,
                "booking_time": "10:00"}], 1, False))) == 1
          for m in range(1, 13)
      ))

# --- 9. cancel_booking_by_uid ------------------------------------------------------
print("\n# 9. cancel_booking_by_uid")
mine = seed("U8", "เอม", 50)
past = seed("U8", "เอม", -1, "09:00")
check("by uid: empty uid", db.cancel_booking_by_uid(SHOP, "U8", "") is None)
check("by uid: unknown uid", db.cancel_booking_by_uid(SHOP, "U8", "nope") is None)
check("by uid: other account", db.cancel_booking_by_uid(SHOP, "U-else", mine) is None)
check("by uid: other shop", db.cancel_booking_by_uid("othershop", "U8", mine) is None)
check("by uid: past date", db.cancel_booking_by_uid(SHOP, "U8", past) is None)
check("by uid: none of those cancelled anything", active(mine, past))
row = db.cancel_booking_by_uid(SHOP.upper(), "U8", mine)
check("by uid: own booking", bool(row) and row["status"] == "cancelled" and status(mine) == "cancelled", row)
check("by uid: already cancelled", db.cancel_booking_by_uid(SHOP, "U8", mine) is None)
check("list: past and cancelled left out", db.list_upcoming_bookings(SHOP, "U8") == [])
check("list: limit", len(db.list_upcoming_bookings(SHOP, "U6", limit=2)) == 2)

# --- 10. pending cancel without a uid ------------------------------------------------
print("\n# 10. old pending without uid")
keep = seed("U9", "เอม", 51)
A.PENDING_CANCELS[(SHOP, "U9")] = {"expires_at": A._utc_stamp_minutes(30)}
SHEET.clear()
reply, _ = ask("U9", "ยืนยัน")
check("no uid: none reply", reply == A._MSG_CANCEL_NONE_CUSTOMER, reply)
check("no uid: nothing cancelled, sheet untouched", active(keep) and SHEET == [], SHEET)

# --- 11. DB read and history failures -------------------------------------------------
print("\n# 11. failures")
x = seed("U10", "เอม", 52)
y = seed("U10", "บีม", 53)


def raises(user, message):
    try:
        ask(user, message)
    except RuntimeError:
        return True
    return False


with patch.object(db, "list_upcoming_bookings", side_effect=RuntimeError("boom")):
    check("read fails at request: error goes up as before", raises("U10", "ขอยกเลิกคิว"))
check("read fails at request: nothing pending or cancelled", not pending("U10") and active(x, y))
ask("U10", "ขอยกเลิกคิว")
with patch.object(db, "list_upcoming_bookings", side_effect=RuntimeError("boom")):
    check("read fails at pick: error goes up", raises("U10", "2"))
check("read fails at pick: nothing cancelled, choice kept",
      active(x, y) and pending("U10")["choices"] == [x, y], pending("U10"))

LOGS.records.clear()
with patch.object(A, "_save_turn_history", side_effect=RuntimeError("boom")):
    reply, _ = ask("U10", "2")
    check("history fails at pick: still answered", A.confirm_buttons(reply) == "cancel", reply)
    A.PENDING_CANCELS.pop((SHOP, "U10"), None)
    reply, _ = ask("U10", "ขอยกเลิกคิว")
    check("history fails at list: still answered", A.confirm_buttons(reply) == "cancel_choice", reply)
check("history fail: warning logged",
      any(level == logging.WARNING and "history save failed" in m for level, m in LOGS.records), LOGS.records)

# --- 12. a waiting question must not eat a later confirm ------------------------------
print("\n# 12. customer moves on, then confirms a new booking")
old = seed("U11", "เอม", 54)
ask("U11", "ขอยกเลิกคิว")
ask("U11", "ร้านเปิดกี่โมง", answer="เปิด 10:00 ค่ะ")
check("moved on: pending cancel cleared", not pending("U11"), pending("U11"))
A.PENDING_BOOKINGS[(SHOP, "U11")] = {
    "customer_name": "บีม",
    "phone": "0800000000",
    "service_name": "ทาสีเจล",
    "booking_date": day(55),
    "booking_time": "15:00",
    "note": "-",
    "expires_at": A._utc_stamp_minutes(30),
}
reply, _ = ask("U11", "ยืนยัน")
names = [r["customer_name"] for r in db.list_upcoming_bookings(SHOP, "U11")]
check("moved on: new booking saved", names == ["เอม", "บีม"], (names, reply))
check("moved on: old booking kept", active(old), status(old))

# --- 13. other replies keep their buttons ----------------------------------------------
print("\n# 13. buttons for other replies")
booking_prompt = "สรุป\n\n" + A._MSG_PROPOSE_ASK_CONFIRM
check("booking buttons unchanged",
      labels(booking_prompt) == [("✅ ยืนยันจอง", "ยืนยัน"), ("✏️ แก้ไข", "ขอแก้ไข")], labels(booking_prompt))
for text in ["ราคาเริ่มต้น 500 บาทค่ะ", A._MSG_CANCEL_DECLINED, A._MSG_CANCEL_NONE_CUSTOMER, "", None]:
    check("no buttons for %r" % (text or "")[:20], main._buttons_for(text) is None)

for suffix in ("", "-wal", "-shm"):
    try:
        os.unlink(path + suffix)
    except OSError:
        pass

failed = RESULTS.count(False)
print("")
print("TOTAL: %d checks, %d failed" % (len(RESULTS), failed))
raise SystemExit(1 if failed else 0)
