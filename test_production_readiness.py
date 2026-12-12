"""Production readiness tests for Phase 1-3 fixes.

Covers:
1. Webhook signature, invalid UTF-8 handling, and unverified error handler isolation.
2. Async webhook return, webhook_event_id idempotency, and anonymous/group source rejection.
3. Non-text message handling and per-user message coalescing / lock serialization.
4. /health auth gating, per-shop admin keys, CSV formula-injection escaping, and per-shop Apps Script secret.
5. _call_groq None content safety, per-key provider cooldown, PII log redaction, and Gemini tool calling.
6. Confirm false-positive fixes, draft TTL, business hours, 2-step cancel confirmation, and background resync.

Run: python test_production_readiness.py
"""

import asyncio
import base64
import csv
import hashlib
import hmac
import io
import json
import logging
import os
import tempfile
import time
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import patch

fd, path = tempfile.mkstemp(suffix=".db")
os.close(fd)
os.environ["BOOKING_DB_PATH"] = path
os.environ["SHADOW_COMMITS"] = "0"
os.environ["AI_PROVIDER_ORDER"] = "groq"
os.environ["ADMIN_API_KEY"] = "global-admin-secret"
os.environ["MESSAGE_COALESCE_SEC"] = "0.05"

os.environ["TESTPROD_LINE_TOKEN"] = "tok-prod"
os.environ["TESTPROD_LINE_SECRET"] = "sec-prod"
os.environ["TESTPROD_GROQ_API_KEY"] = "gsk_shop_a"
os.environ["TESTPROD_ENABLE_BOOKING"] = "true"
os.environ["TESTPROD_ENABLE_SHEETS"] = "false"
os.environ["TESTPROD_ADMIN_IDS"] = "Uadmin1"
os.environ["TESTPROD_ADMIN_API_KEY"] = "shop-a-admin-key"

os.environ["SHOPB_LINE_TOKEN"] = "tok-b"
os.environ["SHOPB_LINE_SECRET"] = "sec-b"
os.environ["SHOPB_GROQ_API_KEY"] = "gsk_shop_b"

import db
import ai_agent as A
import sheets_service as S
import main
from fastapi.testclient import TestClient
from starlette.requests import Request

db.init_db()

RESULTS = []


def check(label, ok, detail=""):
    ok = bool(ok)
    RESULTS.append(ok)
    line = ("PASS  " if ok else "FAIL  ") + label
    if not ok:
        line += "   <- " + repr(detail)[:120]
    print(line.encode("ascii", "backslashreplace").decode("ascii"))


def sign_line(secret: str, body_bytes: bytes) -> str:
    digest = hmac.new(secret.encode("utf-8"), body_bytes, hashlib.sha256).digest()
    return base64.b64encode(digest).decode("utf-8")


class ListHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        self.lines = []

    def emit(self, record):
        self.lines.append(record.getMessage())


# ---------------------------------------------------------------------------
# 1. Pre-verify security: bad signature, invalid UTF-8, unverified error handler
# ---------------------------------------------------------------------------
client = TestClient(main.app, raise_server_exceptions=False)

bad_sig_resp = client.post(
    "/bot/testprod/webhook",
    content=b'{"events":[]}',
    headers={"X-Line-Signature": "invalid-sig"},
)
check("W1: invalid signature -> 400", bad_sig_resp.status_code == 400, bad_sig_resp.status_code)

bad_utf8_resp = client.post(
    "/bot/testprod/webhook",
    content=b"\xff\xfe\xfd",
    headers={"X-Line-Signature": "invalid"},
)
check("W2: invalid UTF-8 -> 400 (not 200 handled)", bad_utf8_resp.status_code == 400, bad_utf8_resp.status_code)

unverified_req = Request({"type": "http", "method": "POST", "path": "/bot/testprod/webhook", "headers": [], "client": ("1.2.3.4", 1), "query_string": b""})
err_resp = asyncio.run(main.unhandled_error_handler(unverified_req, RuntimeError("boom")))
check("W3: unverified error handler -> 500 without admin push", err_resp.status_code == 500, err_resp.status_code)


# ---------------------------------------------------------------------------
# 2. /health auth gating, per-shop admin key, CSV injection, per-shop secret
# ---------------------------------------------------------------------------
h_unauth = client.get("/health/testprod?ping=true")
check("S1: /health unauthenticated hides internals", h_unauth.status_code == 200 and h_unauth.json() == {"status": "ok", "shop_id": "testprod"}, h_unauth.json())

h_auth = client.get("/health/testprod", headers={"X-Admin-Key": "shop-a-admin-key"})
check("S2: /health with per-shop admin key returns full details", h_auth.status_code == 200 and h_auth.json().get("configured") is True and "providers" in h_auth.json(), h_auth.json())

b_wrong_shop = client.get("/admin/shopb/bookings", headers={"X-Admin-Key": "shop-a-admin-key"})
check("S3: shop A admin key rejected on shop B", b_wrong_shop.status_code == 401, b_wrong_shop.status_code)

db.claim_booking(
    "testprod",
    "Ucsv1",
    {
        "customer_name": "=CMD|' /C calc'!A0",
        "phone": "0812345678",
        "service_name": "+Formula",
        "booking_date": (datetime.now(A.THAI_TZ).date() + timedelta(days=5)).isoformat(),
        "booking_time": "11:00",
        "note": "-1+1",
    },
)
csv_resp = client.get("/admin/testprod/bookings.csv", headers={"X-Admin-Key": "shop-a-admin-key"})
csv_text = csv_resp.text.lstrip("\ufeff")
csv_rows = list(csv.reader(io.StringIO(csv_text)))
check("S4: CSV escapes =, +, - formula prefixes", len(csv_rows) >= 2 and csv_rows[1][2].startswith("'=") and csv_rows[1][4].startswith("'+") and csv_rows[1][6].startswith("'-"), csv_rows[1] if len(csv_rows) > 1 else csv_rows)

os.environ["APPS_SCRIPT_SECRET"] = "global-sec"
os.environ["TESTPROD_APPS_SCRIPT_SECRET"] = "prod-sec"
captured_secrets = []


class _FakeSheetResp:
    status_code = 200
    text = "SUCCESS"


class _FakeSheetClient:
    def __init__(self, **kw):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def post(self, url, json=None):
        captured_secrets.append((json or {}).get("secret"))
        return _FakeSheetResp()


with patch.object(S.httpx, "Client", _FakeSheetClient):
    S.save_booking_to_sheets("https://example.invalid/exec", "Ann", "0812345678", "Gel", "2026-12-20", "11:00", "-", "U1", shop_id="testprod")
    S.save_booking_to_sheets("https://example.invalid/exec", "Ann", "0812345678", "Gel", "2026-12-20", "11:00", "-", "U1", shop_id="shopb")
check("S5: per-shop APPS_SCRIPT_SECRET overrides global", captured_secrets == ["prod-sec", "global-sec"], captured_secrets)


# ---------------------------------------------------------------------------
# 3. Webhook idempotency, source isolation, coalescing & async reply
# ---------------------------------------------------------------------------
sent_replies = []
ai_calls = []


async def fake_reply_or_push(line_bot_api, shop_id, user_id, reply_token, text):
    sent_replies.append((shop_id, user_id, reply_token, text))


async def fake_ask_shop_ai(config, user_id, user_message):
    ai_calls.append((config["shop_id"], user_id, user_message))
    await asyncio.sleep(0.02)
    return "ตอบกลับ: " + user_message, None, None


async def run_webhook_tests():
    with patch.object(main, "_reply_or_push", fake_reply_or_push), patch.object(main, "ask_shop_ai", fake_ask_shop_ai):
        # Duplicate webhookEventId should run AI only once
        ev_payload = json.dumps({
            "events": [
                {
                    "type": "message",
                    "webhookEventId": "evt-dup-1",
                    "timestamp": 1700000000000,
                    "mode": "active",
                    "deliveryContext": {"isRedelivery": False},
                    "source": {"type": "user", "userId": "Udup1"},
                    "replyToken": "rt-1",
                    "message": {"type": "text", "id": "m-1", "quoteToken": "qt-1", "text": "สวัสดี"},
                }
            ]
        }).encode("utf-8")
        sig = sign_line("sec-prod", ev_payload)
        req1 = Request({"type": "http", "method": "POST", "path": "/bot/testprod/webhook", "headers": [(b"x-line-signature", sig.encode())], "client": ("127.0.0.1", 1), "query_string": b""})
        req1._body = ev_payload
        req2 = Request({"type": "http", "method": "POST", "path": "/bot/testprod/webhook", "headers": [(b"x-line-signature", sig.encode())], "client": ("127.0.0.1", 1), "query_string": b""})
        req2._body = ev_payload

        r1 = await main.line_webhook("testprod", req1)
        r2 = await main.line_webhook("testprod", req2)
        await asyncio.sleep(0.15)
        check("A1: duplicate event processed once", r1 == "OK" and r2 == "OK" and len(ai_calls) == 1, len(ai_calls))

        # Group source without user_id must be ignored
        ai_calls.clear()
        grp_payload = json.dumps({
            "events": [
                {
                    "type": "message",
                    "webhookEventId": "evt-grp-1",
                    "timestamp": 1700000000001,
                    "mode": "active",
                    "deliveryContext": {"isRedelivery": False},
                    "source": {"type": "group", "groupId": "G123"},
                    "replyToken": "rt-g",
                    "message": {"type": "text", "id": "m-g", "quoteToken": "qt-g", "text": "สวัสดี"},
                }
            ]
        }).encode("utf-8")
        sig_g = sign_line("sec-prod", grp_payload)
        req_g = Request({"type": "http", "method": "POST", "path": "/bot/testprod/webhook", "headers": [(b"x-line-signature", sig_g.encode())], "client": ("127.0.0.1", 1), "query_string": b""})
        req_g._body = grp_payload
        await main.line_webhook("testprod", req_g)
        await asyncio.sleep(0.1)
        check("A2: group/anonymous source ignored", len(ai_calls) == 0 and ("testprod", "None") not in A.CHAT_HISTORIES, len(ai_calls))

        # Rapid burst coalescing
        ai_calls.clear()
        sent_replies.clear()
        for idx, txt in enumerate(("ชื่อเอ็ม", "จองทาสีเจลพรุ่งนี้ 14:00"), 1):
            p = json.dumps({
                "events": [
                    {
                        "type": "message",
                        "webhookEventId": f"evt-burst-{idx}",
                        "timestamp": 1700000000010 + idx,
                        "mode": "active",
                        "deliveryContext": {"isRedelivery": False},
                        "source": {"type": "user", "userId": "Uburst1"},
                        "replyToken": f"rt-b-{idx}",
                        "message": {"type": "text", "id": f"m-b-{idx}", "quoteToken": f"qt-b-{idx}", "text": txt},
                    }
                ]
            }).encode("utf-8")
            s = sign_line("sec-prod", p)
            rq = Request({"type": "http", "method": "POST", "path": "/bot/testprod/webhook", "headers": [(b"x-line-signature", s.encode())], "client": ("127.0.0.1", 1), "query_string": b""})
            rq._body = p
            await main.line_webhook("testprod", rq)
        await asyncio.sleep(0.2)
        check("A3: rapid burst coalesced into single AI call with latest replyToken", len(ai_calls) == 1 and "ชื่อเอ็ม\nจองทาสีเจลพรุ่งนี้ 14:00" == ai_calls[0][2] and sent_replies[-1][2] == "rt-b-2", (ai_calls, sent_replies))


asyncio.run(run_webhook_tests())


# ---------------------------------------------------------------------------
# 4. _call_groq None content safety, per-key cooldown, PII redaction, Gemini tool
# ---------------------------------------------------------------------------
class _NoneContentResp:
    def raise_for_status(self):
        return None

    def json(self):
        return {"choices": [{"message": {"content": None}, "finish_reason": "stop"}]}


class _NoneContentClient:
    def __init__(self, *a, **kw):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def post(self, *a, **kw):
        return _NoneContentResp()


with patch("httpx.AsyncClient", _NoneContentClient):
    res_none = asyncio.run(A._call_groq("gsk_test", "sys", [], "hi", "testprod"))
check("L1: _call_groq handles content=None without crashing", res_none is None, res_none)

A._PROVIDER_COOLDOWN.clear()
A._cool_if_fatal("groq", RuntimeError("401 Unauthorized"), api_key="key-shop-a")
check("L2: per-key cooldown isolates shop A from shop B", (not A._provider_ready("groq", "key-shop-a")) and A._provider_ready("groq", "key-shop-b"), A._PROVIDER_COOLDOWN)
A._PROVIDER_COOLDOWN.clear()

# PII redaction in logs & guard history not stored as blocked hallucination
handler = ListHandler()
root = logging.getLogger()
root.addHandler(handler)
root.setLevel(logging.WARNING)
SECRET_PHONE = "0897776655"
SECRET_NAME = "คุณปราณี ทดสอบ"


class _GuardClient:
    def __init__(self, *a, **kw):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def post(self, *a, **kw):
        class _R:
            def raise_for_status(self):
                return None

            def json(self):
                return {"choices": [{"message": {"content": f"จองสำเร็จแล้วค่ะ {SECRET_NAME} {SECRET_PHONE}"}, "finish_reason": "stop"}]}

        return _R()


cfg_prod = {
    "shop_id": "testprod",
    "shop_name": "Nailly Test",
    "apps_script_url": "",
    "enable_booking": True,
    "enable_sheets": False,
    "groq_api_key": "gsk_shop_a",
    "admin_ids": ["Uadmin1"],
}
handler.lines.clear()
with patch("httpx.AsyncClient", _GuardClient):
    g_reply, _, _ = asyncio.run(A.ask_shop_ai(cfg_prod, "Upii1", "เช็กหน่อย"))
joined_logs = "\n".join(handler.lines)
root.removeHandler(handler)

check("L3: PII absent from warning logs when guard trips", SECRET_PHONE not in joined_logs and SECRET_NAME not in joined_logs, joined_logs)
hist_pii = A.CHAT_HISTORIES.get(("testprod", "Upii1"), [])
check("L4: blocked reply not stored raw in CHAT_HISTORIES", bool(hist_pii) and SECRET_PHONE not in hist_pii[-1]["text"] and hist_pii[-1]["text"] == g_reply, hist_pii)

# Gemini tool calling support
class _FakeGeminiModels:
    def generate_content(self, model=None, contents=None, config=None):
        fc = SimpleNamespace(
            name="propose_booking",
            args={
                "customer_name": "คุณนภา",
                "phone": "0811112222",
                "service_name": "ทาสีเจล",
                "booking_date": (datetime.now(A.THAI_TZ).date() + timedelta(days=3)).isoformat(),
                "booking_time": "13:00",
            },
        )
        return SimpleNamespace(text="", function_calls=[fc])


class _FakeGeminiClient:
    def __init__(self, **kw):
        self.models = _FakeGeminiModels()


with patch.object(A.genai, "Client", _FakeGeminiClient):
    gem_out = asyncio.run(
        A._call_gemini_fallback(
            config={"ai_api_key": "AIza-fake", "models": ["gemini-3.5-flash-lite"]},
            system_instruction="sys",
            history=[],
            user_message="จอง",
            shop_id="testprod",
            t0=time.time(),
            enable_booking_tool=True,
        )
    )
check("L5: Gemini tool call converts to BOOKING_DRAFT", gem_out is not None and "[BOOKING_DRAFT:" in gem_out, gem_out)


# ---------------------------------------------------------------------------
# 5. State machine: confirm false positives, draft TTL, business hours, 2-step cancel, resync
# ---------------------------------------------------------------------------
check("M1: 'สอบถามเพิ่มเติมคับ' is NOT confirm", A._looks_like_confirm("สอบถามเพิ่มเติมคับ") is False)
check("M2: 'เปลี่ยนเป็นบ่ายสาม โอเคไหม' is NOT confirm", A._looks_like_confirm("เปลี่ยนเป็นบ่ายสาม โอเคไหม") is False)
check("M3: 'เค้ก' is NOT confirm", A._looks_like_confirm("เค้ก") is False)

exp_key = ("testprod", "Uexp1")
A.PENDING_BOOKINGS[exp_key] = {
    "customer_name": "คุณหมดอายุ",
    "phone": "0812345678",
    "service_name": "ทาสีเจล",
    "booking_date": (datetime.now(A.THAI_TZ).date() + timedelta(days=5)).isoformat(),
    "booking_time": "14:00",
    "note": "-",
    "expires_at": "2020-01-01T00:00:00+00:00",
}
exp_reply, _, _ = asyncio.run(A.ask_shop_ai(cfg_prod, "Uexp1", "ยืนยัน"))
check("M4: expired draft cannot auto-confirm", exp_reply == A._MSG_NO_DRAFT and exp_key not in A.PENDING_BOOKINGS, exp_reply)

os.environ["TESTPROD_SHOP_OPEN_TIME"] = "10:00"
os.environ["TESTPROD_SHOP_CLOSE_TIME"] = "18:30"
_, bad_hr = A._validate_propose_draft(
    {
        "customer_name": "คุณดึก",
        "phone": "0812345678",
        "service_name": "ทาสีเจล",
        "booking_date": (datetime.now(A.THAI_TZ).date() + timedelta(days=5)).isoformat(),
        "booking_time": "03:00",
    },
    shop_id="testprod",
)
check("M5: outside shop open/close hours rejected", bad_hr == "เวลา", bad_hr)
os.environ.pop("TESTPROD_SHOP_OPEN_TIME", None)
os.environ.pop("TESTPROD_SHOP_CLOSE_TIME", None)

# 2-step cancel confirmation
future_day = (datetime.now(A.THAI_TZ).date() + timedelta(days=7)).isoformat()
uid_c2, _ = db.claim_booking(
    "testprod",
    "Ucan2step",
    {
        "customer_name": "คุณยกเลิก",
        "phone": "0822223333",
        "service_name": "ทาสีเจล",
        "booking_date": future_day,
        "booking_time": "15:00",
        "note": "-",
    },
)


class _CancelTagClient:
    def __init__(self, *a, **kw):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def post(self, *a, **kw):
        class _R:
            def raise_for_status(self):
                return None

            def json(self):
                return {"choices": [{"message": {"content": "ขอยกเลิกนะคะ [CANCEL_BOOKING]"}, "finish_reason": "stop"}]}

        return _R()


with patch("httpx.AsyncClient", _CancelTagClient):
    step1_reply, _, _ = asyncio.run(A.ask_shop_ai(cfg_prod, "Ucan2step", "ขอยกเลิกนัดค่ะ"))
row_mid = db.get_booking(uid_c2)
check("M6: [CANCEL_BOOKING] asks confirmation without immediate delete", row_mid["status"] != "cancelled" and "ยืนยัน" in step1_reply, (row_mid["status"], step1_reply))

with patch.object(A, "cancel_booking_in_sheets", return_value=True):
    step2_reply, _, _ = asyncio.run(A.ask_shop_ai(cfg_prod, "Ucan2step", "ยืนยัน"))
row_after = db.get_booking(uid_c2)
check("M7: confirming pending cancel cancels booking", row_after["status"] == "cancelled", row_after["status"])

# Background resync worker
os.environ["TESTPROD_APPS_SCRIPT_URL"] = "https://example.invalid/exec"
uid_resync, _ = db.claim_booking(
    "testprod",
    "Uresync1",
    {
        "customer_name": "คุณรีซิงค์",
        "phone": "0833334444",
        "service_name": "ทาสีเจล",
        "booking_date": future_day,
        "booking_time": "16:00",
        "note": "-",
    },
)
with patch.object(main, "save_booking_to_sheets", return_value=True):
    asyncio.run(main._resync_pending_once())
resynced_row = db.get_booking(uid_resync)
check("M8: background resync syncs pending row", resynced_row["status"] == "synced", resynced_row["status"])

for suffix in ("", "-wal", "-shm"):
    try:
        os.unlink(path + suffix)
    except OSError:
        pass

failed = RESULTS.count(False)
print("")
print("TOTAL: %d checks, %d failed" % (len(RESULTS), failed))
raise SystemExit(1 if failed else 0)
