import asyncio
import importlib
import logging
import os
import sys
import tempfile
import time
import types
from datetime import date, datetime, timedelta

# config.py calls load_dotenv() on import: stub it so this test never reads .env
_dotenv = types.ModuleType("dotenv")
_dotenv.load_dotenv = lambda *args, **kwargs: False
sys.modules["dotenv"] = _dotenv

fd, path = tempfile.mkstemp(suffix=".db")
os.close(fd)
os.environ["BOOKING_DB_PATH"] = path
os.environ["SHADOW_COMMITS"] = "0"
os.environ["BOOKING_SINK"] = "sheets"
os.environ["MESSAGE_COALESCE_SEC"] = "0.05"
os.environ["DAILY_SUMMARY_INTERVAL_SEC"] = "0"
os.environ["AI_PROVIDER_ORDER"] = "claude,groq"
for key in list(os.environ):
    if key.endswith(("DAILY_SUMMARY_TIME", "_ADMIN_IDS", "_LINE_TOKEN", "_LINE_CHANNEL_ACCESS_TOKEN")):
        del os.environ[key]

ADMIN = "Uadmin000111222333"
ADMIN2 = "Uadmin999888777666"
CUSTOMER = "Ucustomer444555666"

os.environ["DEFAULT_LINE_TOKEN"] = "tok-default"
os.environ["DEFAULT_LINE_SECRET"] = "sec-default"
os.environ["DEFAULT_ADMIN_IDS"] = ADMIN
os.environ["DEFAULT_ANTHROPIC_API_KEY"] = "fake-claude"
os.environ["DEFAULT_GROQ_API_KEY"] = "fake-groq"
os.environ["DEFAULT_ENABLE_BOOKING"] = "true"
os.environ["DEFAULT_ENABLE_SHEETS"] = "false"
os.environ["DEFAULT_APPS_SCRIPT_URL"] = "https://example.invalid/exec"
os.environ["ALPHA_LINE_TOKEN"] = "tok-alpha"
os.environ["ALPHA_LINE_SECRET"] = "sec-alpha"
os.environ["ALPHA_ADMIN_IDS"] = ADMIN + "," + ADMIN2
# GLOBAL is the prefix of server-wide values, never a shop
os.environ["GLOBAL_LINE_TOKEN"] = "tok-global"
os.environ["GLOBAL_LINE_SECRET"] = "sec-global"
os.environ["GLOBAL_ADMIN_IDS"] = "Uglobal"

import admin_mode
import ai_agent
import db
import main
import smoke_admin_intent
from config import get_shop_config

assert str(db.DB_PATH) == str(db.Path(path)), db.DB_PATH
db.init_db()

RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append(bool(ok))
    line = ("PASS  " if ok else "FAIL  ") + label
    if not ok:
        line += "   <- " + ascii(detail)[:300]
    print(line)


class Capture(logging.Handler):
    def __init__(self):
        super().__init__()
        self.records = []

    def emit(self, record):
        self.records.append((record.name, record.getMessage()))

    def lines(self):
        return [message for name, message in self.records if name in ("admin_mode", "main")]


LOG = Capture()
logging.getLogger().handlers = [LOG]
logging.getLogger().setLevel(logging.INFO)

# ---------------------------------------------------------------- fake LINE

REPLIES = []
PUSHES = []
PUSH_FAILS = [False]


class FakeClient:
    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False


class FakeApi:
    def __init__(self, client):
        pass

    async def reply_message(self, request):
        message = request.messages[0]
        buttons = []
        if message.quick_reply:
            buttons = [(item.action.label, item.action.text) for item in message.quick_reply.items]
        REPLIES.append((message.text, buttons))

    async def push_message(self, request):
        if PUSH_FAILS[0]:
            raise RuntimeError("push down")
        PUSHES.append((request.to, request.messages[0].text))


main.AsyncApiClient = FakeClient
main.AsyncMessagingApi = FakeApi

# ---------------------------------------------------------------- fake AI and sheet

AI_CALLS = []
AI_ANSWER = {"claude": None, "groq": None}


async def fake_claude(**kwargs):
    AI_CALLS.append(("claude", kwargs))
    return AI_ANSWER["claude"]


async def fake_groq(**kwargs):
    AI_CALLS.append(("groq", kwargs))
    return AI_ANSWER["groq"]


ai_agent._call_claude = fake_claude
ai_agent._call_groq = fake_groq

SHEET_CALLS = []


def fake_sheet(*args, **kwargs):
    SHEET_CALLS.append(kwargs)
    return True


ai_agent.save_booking_to_sheets = fake_sheet
ai_agent.cancel_booking_in_sheets = fake_sheet
main.save_booking_to_sheets = fake_sheet

CUSTOMER_CALLS = []
REAL_ASK = main.ask_shop_ai


async def fake_ask(config, user_id, text):
    CUSTOMER_CALLS.append((user_id, text))
    return "customer reply", None, None


main.ask_shop_ai = fake_ask

# ---------------------------------------------------------------- helpers

SHOP = get_shop_config("default")
TODAY = datetime.now(ai_agent.THAI_TZ).date()


def state(user=ADMIN, shop="default"):
    return admin_mode.STATES.get((shop, user))


def set_idle(seconds, user=ADMIN):
    admin_mode.STATES[("default", user)] = {"last_at": time.time() - seconds}


def reset(user=ADMIN):
    admin_mode.STATES.pop(("default", user), None)


async def say(text, user=ADMIN, config=None):
    """One message through main's text path. Returns (reply_text, buttons)."""
    before = len(REPLIES)
    await main._process_user_text(config or SHOP, user, text, "rt")
    return REPLIES[-1] if len(REPLIES) > before else (None, [])


def add_booking(uid, day, at, name="ทดสอบ", shop="default", status="synced", service="ทาสีเจล", phone="0800000000"):
    with db._connect() as conn:
        conn.execute(
            "INSERT INTO bookings (booking_uid, shop_id, user_id, customer_name, phone, service_name,"
            " booking_date, booking_time, note, status, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (uid, shop, CUSTOMER, name, phone, service, day.isoformat(), at, "-", status, "x"),
        )


def bookings_snapshot():
    with db._connect() as conn:
        return [tuple(row) for row in conn.execute("SELECT * FROM bookings ORDER BY booking_uid")]


def clear_bookings():
    with db._connect() as conn:
        conn.execute("DELETE FROM bookings")


def history_turns(user=ADMIN):
    return ai_agent.CHAT_HISTORIES.get(("default", user)) or []


BUTTON_PAIRS = [(text, text) for text in admin_mode.BUTTONS]


# ---------------------------------------------------------------- tests

async def test_entry_and_routing():
    reset()
    reply, _ = await say("จัดการร้าน", user=CUSTOMER)
    check("non-admin: menu word goes to ask_shop_ai", CUSTOMER_CALLS[-1] == (CUSTOMER, "จัดการร้าน") and reply == "customer reply", reply)
    check("non-admin: no admin_mode state", state(CUSTOMER) is None)

    real_get = admin_mode.STATES.get
    admin_mode.STATES.get = lambda *a, **k: 1 / 0
    reply, _ = await say("คิววันนี้", user=CUSTOMER)
    check("non-admin: admin_mode reads nothing from the DB", reply == "customer reply", reply)
    reply, _ = await say("ราคาเท่าไหร่")
    check("admin with unreadable state: fixed text, not the customer AI",
          reply == admin_mode.MSG_DB_DOWN and CUSTOMER_CALLS[-1][0] == CUSTOMER, reply)
    admin_mode.STATES.get = real_get

    calls = len(CUSTOMER_CALLS)
    reply, buttons = await say("  จัดการร้าน ")
    check("admin: menu word shows the menu", reply == admin_mode.MSG_MENU, reply)
    check("menu has the 3 buttons, label = sent text", buttons == BUTTON_PAIRS, buttons)
    check("labels within 20 UTF-16 units", all(len(b.encode("utf-16-le")) // 2 <= 20 for b in admin_mode.BUTTONS))
    check("admin: state stored, keyed shop|user", state() is not None and "default|" + ADMIN in admin_mode.STATES.keys())
    check("admin: no chat_history turn, no ask_shop_ai", not history_turns() and len(CUSTOMER_CALLS) == calls)
    check("admin: no customer_profile", ai_agent.CUSTOMER_PROFILES.get(("default", ADMIN)) is None)
    reply, _ = await say("จัดการร้าน")
    check("menu word again in the mode shows the menu again", reply == admin_mode.MSG_MENU, reply)


async def test_code_commands():
    table = [
        ("📅 คิววันนี้", 0), ("คิววันนี้", 0), ("ดูคิววันนี้", 0),
        ("📅 คิวพรุ่งนี้", 1), ("คิวพรุ่งนี้", 1), ("คิววันพรุ่งนี้", 1), ("คิวมะรืน", 2),
    ]
    reset()
    await say("จัดการร้าน")
    for text, offset in table:
        before = len(AI_CALLS)
        reply, buttons = await say(text)
        label = admin_mode._day_label(TODAY + timedelta(days=offset))
        check("code view +%d: %s" % (offset, ascii(text)),
              len(AI_CALLS) == before and label in reply and buttons == BUTTON_PAIRS, reply)
    for text in ("ออก", "ออกจากโหมดร้าน", "🚪 ออกจากโหมดร้าน"):
        await say("จัดการร้าน")
        before = len(AI_CALLS)
        reply, buttons = await say(text)
        check("code exit: " + ascii(text),
              reply == admin_mode.MSG_EXIT and not buttons and state() is None and len(AI_CALLS) == before, reply)
    await say("จัดการร้าน")
    AI_ANSWER["claude"] = '{"intent":"help"}'
    for text in ("ยืนยัน", "คิววันศุกร์", "คิว 20 ธ.ค."):
        before = len(AI_CALLS)
        reply, _ = await say(text)
        check("goes to AI: " + ascii(text), len(AI_CALLS) == before + 1 and reply == admin_mode.MSG_HELP, reply)
    reset()


async def test_coalesced():
    reset()
    reply, _ = await say("จัดการร้าน\nคิวพรุ่งนี้")
    check("coalesced menu + view enters and runs the last command",
          admin_mode._day_label(TODAY + timedelta(days=1)) in reply and state() is not None, reply)
    reply, _ = await say("📅 คิววันนี้\n📅 คิวพรุ่งนี้")
    check("in the mode: last of two commands", admin_mode._day_label(TODAY + timedelta(days=1)) in reply, reply)
    AI_ANSWER["claude"] = '{"intent":"help"}'
    before = len(AI_CALLS)
    reply, _ = await say("คิววันนี้\nปิดร้าน")
    check("in the mode: a non-command line sends the whole text to AI",
          len(AI_CALLS) == before + 1 and AI_CALLS[-1][1]["user_message"] == "คิววันนี้\nปิดร้าน", reply)
    reply, _ = await say("จัดการร้าน\nออก")
    check("menu + exit ends outside the mode", reply == admin_mode.MSG_EXIT and state() is None, reply)

    for text in ("จัดการร้าน\nราคาเท่าไหร่", "📅 คิววันนี้\nราคาเท่าไหร่", "คิววันนี้\n📅 คิวพรุ่งนี้", "ออก"):
        reply, _ = await say(text)
        check("outside the mode stays a customer message: " + ascii(text),
              reply == "customer reply" and state() is None, reply)

    before = len(REPLIES)
    main._enqueue_user_message(SHOP, ADMIN, "จัดการร้าน", "rt1")
    main._enqueue_user_message(SHOP, ADMIN, "คิววันนี้", "rt2")
    await asyncio.sleep(0.6)
    check("through the coalescing buffer: one admin reply",
          len(REPLIES) == before + 1 and admin_mode._day_label(TODAY) in REPLIES[-1][0], REPLIES[before:])
    reset()


async def test_stale_buttons():
    for idle in (None, 11 * 60, 3 * 3600):
        for text, offset in (("📅 คิววันนี้", 0), ("📅 คิวพรุ่งนี้", 1)):
            reset()
            if idle:
                set_idle(idle)
            reply, buttons = await say(text)
            check("button outside the mode enters (idle=%s): %s" % (idle, ascii(text)),
                  admin_mode._day_label(TODAY + timedelta(days=offset)) in reply
                  and state() is not None and buttons == BUTTON_PAIRS, reply)
        reset()
        if idle:
            set_idle(idle)
        reply, buttons = await say("🚪 ออกจากโหมดร้าน")
        check("stale exit button answers the exit text (idle=%s)" % idle,
              reply == admin_mode.MSG_EXIT and not buttons and state() is None, reply)
    reset()
    reply, _ = await say("คิววันนี้")
    check("typed view word outside the mode is a customer message", reply == "customer reply" and state() is None, reply)
    reply, _ = await say("📅 คิววันนี้", user=CUSTOMER)
    check("non-admin tapping the text stays a customer", reply == "customer reply" and state(CUSTOMER) is None, reply)


async def test_queue_view():
    clear_bookings()
    day = date(2026, 12, 18)
    now = datetime(2026, 12, 15, 9, 0, tzinfo=ai_agent.THAI_TZ)
    add_booking("v1", day, "14:30", name="คุณสมมติ สอง")
    add_booking("v2", day, "10:00", name="คุณสมมติ หนึ่ง", status="pending_sync")
    add_booking("v3", day, "11:00", name="คุณยกเลิก", status="cancelled")
    add_booking("v4", day, "09:00", name="คุณร้านอื่น", shop="alpha")
    reset()
    await admin_mode.handle(SHOP, ADMIN, "จัดการร้าน", now)
    AI_ANSWER["claude"] = '{"intent":"view_queue","date":"2026-12-18"}'
    reply = (await admin_mode.handle(SHOP, ADMIN, "คิววันศุกร์", now)).text
    print(reply)
    expected = (
        "📅 คิววันศุกร์ที่ 18 ธ.ค. 2569 · 2 คิว\n"
        "10:00 · คุณสมมติ หนึ่ง · ทาสีเจล · 0800000000\n"
        "14:30 · คุณสมมติ สอง · ทาสีเจล · 0800000000"
    )
    check("2 of 4 rows, by time, weekday in the header", reply == expected, reply)
    check("no LINE userId in the reply", CUSTOMER not in reply)
    AI_ANSWER["claude"] = '{"intent":"view_queue","date":"2026-12-19"}'
    reply = (await admin_mode.handle(SHOP, ADMIN, "คิววันเสาร์", now)).text
    check("empty day", reply == "ยังไม่มีคิวในวันเสาร์ที่ 19 ธ.ค. 2569 ค่ะ", reply)

    clear_bookings()
    for i in range(31):
        add_booking("m%02d" % i, day, "%02d:%02d" % (9 + i // 3, (i % 3) * 20), name="ก" * 60, service="ข" * 80)
    AI_ANSWER["claude"] = '{"intent":"view_queue","date":"2026-12-18"}'
    reply = (await admin_mode.handle(SHOP, ADMIN, "คิววันศุกร์", now)).text
    lines = reply.split("\n")
    check("31 bookings: header says 31, 30 listed, 1 more",
          "31 คิว" in lines[0] and len(lines) == 32 and lines[-1] == "…และอีก 1 คิว", lines[-2:])
    check("name and service clipped to 40", "ก" * 39 + "… · " + "ข" * 39 + "…" in lines[1], lines[1])
    check("longest reply under 5000 UTF-16 units", len(reply.encode("utf-16-le")) // 2 < 5000, len(reply))
    emoji = admin_mode.summary_text(day, [{"booking_time": "10:00", "customer_name": "💅" * 60,
                                           "service_name": "💅" * 80, "phone": "0800000000"}] * 31)
    check("all-emoji names still under 5000", len(emoji.encode("utf-16-le")) // 2 < 5000, len(emoji))
    check("newlines in a field are collapsed", admin_mode._clip("ก\n\n ข") == "ก ข")
    clear_bookings()
    reset()


async def test_ai_answers():
    now = datetime(2026, 12, 15, 9, 0, tzinfo=ai_agent.THAI_TZ)
    reset()
    await admin_mode.handle(SHOP, ADMIN, "จัดการร้าน", now)
    marker = "SECRET-AI-TEXT"
    view = '{"intent":"view_queue","date":"2026-12-18"}'
    header = "ยังไม่มีคิวในวันศุกร์ที่ 18"
    out_of_range = "ดูคิวได้เฉพาะ 15 พ.ย. 2569 ถึง 15 มี.ค. 2570 ค่ะ"
    table = [
        ("good", view, header),
        ("fenced", "```json\n" + view + "\n```", header),
        ("fence with text outside", marker + "\n```json\n" + view + "\n```", admin_mode.MSG_HELP),
        ("broken json", '{"intent":"view_queue",', admin_mode.MSG_HELP),
        ("plain text", marker, admin_mode.MSG_HELP),
        ("text after json", view + " " + marker, admin_mode.MSG_HELP),
        ("extra key", '{"intent":"help","say":"%s"}' % marker, admin_mode.MSG_HELP),
        ("unknown intent", '{"intent":"delete_all"}', admin_mode.MSG_HELP),
        ("not an object", '["help"]', admin_mode.MSG_HELP),
        ("nested value", '{"intent":"view_queue","date":{"x":"y"}}', admin_mode.MSG_HELP),
        ("bad topic", '{"intent":"not_supported","topic":"%s"}' % marker, admin_mode.MSG_HELP),
        ("feb 30", '{"intent":"view_queue","date":"2026-02-30"}', admin_mode.MSG_HELP),
        ("basic iso form", '{"intent":"view_queue","date":"20261218"}', admin_mode.MSG_HELP),
        ("too early", '{"intent":"view_queue","date":"2026-11-14"}', out_of_range),
        ("too late", '{"intent":"view_queue","date":"2027-03-16"}', out_of_range),
        ("first day in range", '{"intent":"view_queue","date":"2026-11-15"}', "15 พ.ย. 2569 ค่ะ"),
        ("last day in range", '{"intent":"view_queue","date":"2027-03-15"}', "15 มี.ค. 2570 ค่ะ"),
        ("help", '{"intent":"help"}', admin_mode.MSG_HELP),
    ] + [
        (topic, '{"intent":"not_supported","topic":"%s"}' % topic, admin_mode.MSG_NOT_SUPPORTED[topic])
        for topic in ("block_slot", "cancel_booking", "edit_price", "other")
    ]
    for label, raw, expected in table:
        AI_ANSWER["claude"] = raw
        reply = await admin_mode.handle(SHOP, ADMIN, "ข้อความสมมติ " + label, now)
        check("AI answer: " + label, expected in reply.text and marker not in reply.text and reply.buttons, reply.text)

    call = AI_CALLS[-1][1]
    check("call: booking tool off, no history, server timeout and effort",
          call["enable_booking_tool"] is False and call["history"] == [] and call["timeout_sec"] == 15.0
          and call["effort"] == "low", {k: v for k, v in call.items() if k != "system_instruction"})

    add_booking("p1", date(2026, 12, 18), "10:00", name="ชื่อลับ", phone="0899999999")
    AI_ANSWER["claude"] = view
    await admin_mode.handle(SHOP, ADMIN, "คิววันศุกร์", now)
    sent = AI_CALLS[-1][1]["system_instruction"] + AI_CALLS[-1][1]["user_message"]
    check("no booking data is sent to the AI", "ชื่อลับ" not in sent and "0899999999" not in sent)
    clear_bookings()

    AI_ANSWER["claude"] = None
    AI_ANSWER["groq"] = '{"intent":"help"}'
    reply = await admin_mode.handle(SHOP, ADMIN, "อะไรสักอย่าง", now)
    check("first provider empty: next provider answers", reply.text == admin_mode.MSG_HELP and AI_CALLS[-1][0] == "groq")
    AI_ANSWER["groq"] = None
    reply = await admin_mode.handle(SHOP, ADMIN, "อะไรสักอย่าง", now)
    check("all providers fail: fixed text with buttons", reply.text == admin_mode.MSG_AI_DOWN and reply.buttons, reply.text)
    reply = await admin_mode.handle(SHOP, ADMIN, "📅 คิววันนี้", now)
    check("buttons still work with every AI down", "ยังไม่มีคิว" in reply.text, reply.text)
    AI_ANSWER["claude"] = '{"intent":"exit"}'
    reply = await admin_mode.handle(SHOP, ADMIN, "พอแล้วจ้า", now)
    check("AI exit intent leaves the mode", reply.text == admin_mode.MSG_EXIT and state() is None, reply.text)


def test_prompt_dates():
    tuesday = date(2026, 12, 15)
    prompt = admin_mode.build_prompt(tuesday, "NOW")
    check("prompt example: next Saturday is next week's", 'วันเสาร์หน้ามีใครบ้าง -> {"intent":"view_queue","date":"2026-12-26"}' in prompt)
    check("prompt example: Friday is the coming one", 'คิววันศุกร์ -> {"intent":"view_queue","date":"2026-12-18"}' in prompt)
    check("prompt table: 14 days with next week marked",
          "วันจันทร์ 2026-12-28" in prompt and "วันจันทร์ 2026-12-21 (สัปดาห์หน้า)" in prompt
          and "วันอาทิตย์ 2026-12-20\n" in prompt and "2026-12-29" not in prompt)
    sunday = date(2026, 12, 20)
    prompt = admin_mode.build_prompt(sunday, "NOW")
    check("Sunday: next week starts tomorrow",
          "วันจันทร์ 2026-12-21 (พรุ่งนี้ · สัปดาห์หน้า)" in prompt
          and 'วันเสาร์หน้ามีใครบ้าง -> {"intent":"view_queue","date":"2026-12-26"}' in prompt)
    check("smoke expectation: Tuesday", smoke_admin_intent.next_week(tuesday, 5) == date(2026, 12, 26))
    check("smoke expectation: Sunday", smoke_admin_intent.next_week(sunday, 5) == date(2026, 12, 26)
          and smoke_admin_intent.this_or_next(sunday, 4) == date(2026, 12, 25))
    check("smoke expectation: Monday", smoke_admin_intent.next_week(date(2026, 12, 14), 4) == date(2026, 12, 25))
    check("year of a date without one is the closest", smoke_admin_intent.closest(tuesday, 1, 3) == date(2027, 1, 3))


async def test_timeout():
    reset()
    await say("จัดการร้าน")
    set_idle(9 * 60)
    before = state()["last_at"]
    reply, _ = await say("คิววันนี้")
    check("9 minutes: still in the mode and renewed", "ยังไม่มีคิว" in reply and state()["last_at"] > before + 500, reply)

    set_idle(11 * 60)
    calls = len(CUSTOMER_CALLS)
    reply, buttons = await say("คิวพรุ่งนี้")
    check("11 minutes: timeout notice, not sent to the customer AI",
          reply == admin_mode.MSG_TIMEOUT and not buttons and len(CUSTOMER_CALLS) == calls and state() is None, reply)
    reply, _ = await say("คิวพรุ่งนี้")
    check("the message after the notice is a customer message", reply == "customer reply", reply)

    set_idle(61 * 60)
    reply, _ = await say("ราคาเท่าไหร่")
    check("61 minutes: ordinary customer message, state removed", reply == "customer reply" and state() is None, reply)

    set_idle(11 * 60)
    reply, _ = await say("จัดการร้าน")
    check("menu word as first message after a timeout enters directly", reply == admin_mode.MSG_MENU, reply)

    removed = dict(SHOP, admin_ids=[])
    reply, _ = await say("คิววันนี้", config=removed)
    check("removed from ADMIN_IDS mid-mode: customer message", reply == "customer reply", reply)
    reset()


async def test_pending_draft_and_read_only():
    main.ask_shop_ai = REAL_ASK
    clear_bookings()
    add_booking("keep", TODAY + timedelta(days=1), "09:00")
    draft = {
        "customer_name": "คุณสมมติ ร่าง", "phone": "0800000009", "service_name": "ทาสีเจล",
        "booking_date": (TODAY + timedelta(days=5)).isoformat(), "booking_time": "13:00", "note": "-",
        "expires_at": ai_agent._utc_stamp_minutes(30),
    }
    ai_agent.PENDING_BOOKINGS[("default", ADMIN)] = dict(draft)
    reset()
    snapshot, sheet_calls = bookings_snapshot(), len(SHEET_CALLS)
    AI_ANSWER["claude"] = '{"intent":"help"}'
    for text in ("จัดการร้าน", "ยืนยัน", "📅 คิววันนี้", "คิวพรุ่งนี้", "ยกเลิกคิวคุณทดสอบ", "ออก",
                 "📅 คิวพรุ่งนี้", "🚪 ออกจากโหมดร้าน"):
        if text == "ยกเลิกคิวคุณทดสอบ":
            AI_ANSWER["claude"] = '{"intent":"not_supported","topic":"cancel_booking"}'
        await say(text)
    check("read only: bookings identical after every admin path", bookings_snapshot() == snapshot)
    check("read only: Apps Script called 0 times", len(SHEET_CALLS) == sheet_calls, SHEET_CALLS)
    check("pending draft survives the mode", ai_agent.PENDING_BOOKINGS.get(("default", ADMIN)) == draft)
    check("no chat_history turn from the mode", not history_turns(), history_turns())
    reply, _ = await say("ยืนยัน")
    check("after leaving, ยืนยัน books as usual",
          len(bookings_snapshot()) == len(snapshot) + 1 and len(SHEET_CALLS) == sheet_calls + 1, reply)
    main.ask_shop_ai = fake_ask
    clear_bookings()


async def test_daily_summary():
    def at(hhmm, day=date(2030, 5, 6)):
        return datetime.fromisoformat("%sT%s:30+07:00" % (day.isoformat(), hhmm))

    def restart():
        importlib.reload(admin_mode)
        main._SUMMARY_MISSED_LOGGED.clear()

    async def run(now):
        before = len(PUSHES)
        await main._daily_summary_once(now)
        return PUSHES[before:]

    clear_bookings()
    day = date(2030, 5, 6)
    add_booking("s1", day, "14:00", name="คุณสมมติ สอง")
    add_booking("s2", day, "10:00", name="คุณสมมติ หนึ่ง")
    snapshot, sheet_calls = bookings_snapshot(), len(SHEET_CALLS)

    check("shops: discovered plus default, never global", main._summary_shop_ids() == ["alpha", "default"], main._summary_shop_ids())
    check("env not set: nothing", not await run(at("08:00")))
    for bad in ("8:00", "25:00", "0800", "morning", "๐๘:๐๐"):
        os.environ["DEFAULT_DAILY_SUMMARY_TIME"] = bad
        check("bad value is off: " + ascii(bad), not await run(at("08:00")))
    os.environ["DEFAULT_DAILY_SUMMARY_TIME"] = "08:00"
    check("07:59 nothing", not await run(at("07:59")))

    counter = main.PUSH_COUNTER.get("default", 0)
    sent = await run(at("08:00"))
    print(sent[0][1] if sent else "")
    check("08:00: shop default gets one push, outside the mode",
          len(sent) == 1 and sent[0][0] == ADMIN
          and sent[0][1].startswith("☀️ สรุปคิววันนี้\n📅 คิววันจันทร์ที่ 6 พ.ค. 2573 · 2 คิว\n10:00"), sent)
    check("push counted", main.PUSH_COUNTER.get("default", 0) == counter + 1)
    check("claimed in kv_state under shop|last_sent",
          admin_mode.SUMMARIES.get(("default", "last_sent")) == "2030-05-06"
          and "default|last_sent" in admin_mode.SUMMARIES.keys())
    check("same day, next round: nothing", not await run(at("08:01")))
    restart()
    check("same day after a restart: nothing", not await run(at("08:02")))
    check("next day 08:00 sends again", len(await run(at("08:00", date(2030, 5, 7)))) == 1)
    check("empty day text", PUSHES[-1][1] == "☀️ สรุปคิววันนี้\nวันอังคารที่ 7 พ.ค. 2573\nวันนี้ยังไม่มีคิวค่ะ", PUSHES[-1][1])

    check("10:01 is past the window: nothing", not await run(at("10:01", date(2030, 5, 8))))
    await run(at("10:02", date(2030, 5, 8)))
    skipped = [line for line in LOG.lines() if line.startswith("daily summary skipped shop=default")]
    check("skip logged once", len(skipped) == 1, skipped)
    check("10:00 is still inside the window", len(await run(at("10:00", date(2030, 5, 9)))) == 1)

    os.environ["ALPHA_DAILY_SUMMARY_TIME"] = "09:00"
    del os.environ["DEFAULT_DAILY_SUMMARY_TIME"]
    sent = await run(at("09:00", date(2030, 5, 10)))
    check("2 admins: 2 pushes", [to for to, _ in sent] == [ADMIN, ADMIN2], sent)

    PUSH_FAILS[0] = True
    await run(at("09:00", date(2030, 5, 11)))
    PUSH_FAILS[0] = False
    check("push failure is logged", any(line.startswith("daily summary failed shop=alpha") for line in LOG.lines()))
    check("and not retried", not await run(at("09:01", date(2030, 5, 11))))

    real = db.list_bookings_on_date
    db.list_bookings_on_date = lambda *a: 1 / 0
    check("DB failure: nothing sent", not await run(at("09:00", date(2030, 5, 12))))
    db.list_bookings_on_date = real
    check("DB failure was not marked as sent: next round sends", len(await run(at("09:01", date(2030, 5, 12)))) == 2)

    os.environ["DAILY_SUMMARY_TIME"] = "07:00"
    os.environ["DEFAULT_DAILY_SUMMARY_TIME"] = "bad"
    check("invalid shop value falls back to the server-wide one", admin_mode.summary_time("default") == (7, 0))
    for name in ("DAILY_SUMMARY_TIME", "DEFAULT_DAILY_SUMMARY_TIME", "ALPHA_DAILY_SUMMARY_TIME"):
        del os.environ[name]
    check("nothing ever pushed to a GLOBAL admin", all(to != "Uglobal" for to, _ in PUSHES))
    check("summary changes no booking and calls no sheet",
          bookings_snapshot() == snapshot and len(SHEET_CALLS) == sheet_calls)


def test_logs_and_purge():
    lines = "\n".join(LOG.lines())
    for wanted in ("admin mode enter", "admin mode exit", "admin mode timeout",
                   "admin intent=view_queue source=code", "admin intent=view_queue source=ai provider=claude",
                   "daily summary sent shop=default admins=1 bookings=2"):
        check("log has: " + wanted, wanted in lines)
    for secret in (ADMIN, "คุณสมมติ", "0800000000", "คิววันศุกร์", "ข้อความสมมติ"):
        check("log has no " + ascii(secret), secret not in lines)

    admin_mode.STATES[("default", ADMIN)] = {"last_at": 1.0}
    admin_mode.SUMMARIES[("default", "last_sent")] = "2030-05-06"
    counts = db.purge_shop("default", True)["kv_state"]
    check("purge dry-run counts both namespaces",
          counts.get("admin_mode") == 1 and counts.get("admin_daily_summary") == 1, counts)


async def run_all():
    await test_entry_and_routing()
    await test_code_commands()
    await test_coalesced()
    await test_stale_buttons()
    await test_queue_view()
    await test_ai_answers()
    test_prompt_dates()
    await test_timeout()
    await test_pending_draft_and_read_only()
    await test_daily_summary()
    test_logs_and_purge()


asyncio.run(run_all())
print("TOTAL: %d checks, %d failed" % (len(RESULTS), RESULTS.count(False)))
sys.exit(0 if all(RESULTS) else 1)
