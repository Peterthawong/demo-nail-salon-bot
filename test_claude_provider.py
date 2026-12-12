"""Claude provider + per-shop AI settings (TASK_007). httpx is mocked: no network.

Run: python test_claude_provider.py
"""

import asyncio
import logging
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta
from unittest.mock import patch

import httpx

fd, path = tempfile.mkstemp(suffix=".db")
os.close(fd)
os.environ["BOOKING_DB_PATH"] = path
os.environ.pop("BOOKING_SINK", None)
os.environ["SHADOW_COMMITS"] = "0"
os.environ["AI_PROVIDER_ORDER"] = "groq"
for name in (
    "AI_BOOKING_TOOL", "AI_MAX_TOKENS", "CLAUDE_MODELS", "CLAUDE_EFFORT", "CLAUDE_TIMEOUT",
    "ANTHROPIC_API_KEY", "GROQ_MODELS", "GEMINI_MODELS", "OPENAI_MODELS",
):
    os.environ.pop(name, None)

import db
import ai_agent as A

db.init_db()

RESULTS = []
REQUESTS = []
QUEUES = {"anthropic": [], "groq": []}
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
KEY = "sk-ant-TESTKEY-do-not-log-12345"
SECRET_TEXT = "ข้อความลับของลูกค้า-ZZZ"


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
    print(line.encode("ascii", "backslashreplace").decode("ascii"))


def resp(status, payload, url=ANTHROPIC_URL):
    return httpx.Response(status, json=payload, request=httpx.Request("POST", url))


def claude_ok(blocks, stop="end_turn"):
    return resp(200, {"content": blocks, "stop_reason": stop})


def text_block(text):
    return {"type": "text", "text": text}


def groq_ok(text):
    return resp(
        200,
        {"choices": [{"message": {"content": text}, "finish_reason": "stop"}]},
        "https://api.groq.com/openai/v1/chat/completions",
    )


class FakeAsyncClient:
    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc_info):
        return False

    async def post(self, url, headers=None, json=None):
        REQUESTS.append({"url": url, "json": json, "headers": headers})
        queue = QUEUES["anthropic"] if "anthropic.com" in url else QUEUES["groq"]
        if not queue:
            raise RuntimeError("no queued response for " + url)
        item = queue.pop(0)
        if isinstance(item, BaseException):
            raise item
        item.raise_for_status()
        return item


def reset():
    A._PROVIDER_COOLDOWN.clear()
    REQUESTS.clear()
    QUEUES["anthropic"].clear()
    QUEUES["groq"].clear()


def call_claude(history=None, user="สวัสดี", **kwargs):
    kwargs.setdefault("api_key", KEY)
    kwargs.setdefault("models", ["claude-haiku-5-5"])
    with patch("httpx.AsyncClient", FakeAsyncClient):
        return asyncio.run(
            A._call_claude(
                system_instruction="SYSTEM-PROMPT",
                history=history or [],
                user_message=user,
                shop_id="claudeshop",
                **kwargs,
            )
        )


def cooldown_seconds(name="claude", key=KEY):
    import time

    until = A._PROVIDER_COOLDOWN.get(A._cooldown_key(name, key), 0)
    return until - time.time()


# --- 1. request body and headers ---------------------------------------------
reset()
QUEUES["anthropic"].append(claude_ok([text_block("ok")]))
history = [{"role": "user", "text": "สวัสดี"}, {"role": "model", "text": "สวัสดีค่ะ"}]
out = call_claude(history=history, user="ราคาเท่าไหร่", enable_booking_tool=True, effort="low")
req = REQUESTS[-1]
body, headers = req["json"], req["headers"]
check("C1: returns text", out == "ok", out)
check("C1: url", req["url"] == ANTHROPIC_URL, req["url"])
check("C1: system is top-level", body.get("system") == "SYSTEM-PROMPT", body.get("system"))
check("C1: roles only user/assistant", {m["role"] for m in body["messages"]} <= {"user", "assistant"}, body["messages"])
check("C1: no system role in messages", all(m["role"] != "system" for m in body["messages"]), body["messages"])
check("C1: last message is the new user text", body["messages"][-1] == {"role": "user", "content": "ราคาเท่าไหร่"}, body["messages"][-1])
check("C1: no temperature/top_p/top_k", not ({"temperature", "top_p", "top_k"} & set(body)), sorted(body))
check("C1: anthropic-version", headers.get("anthropic-version") == "2026-10-21", headers)
check("C1: x-api-key sent", headers.get("x-api-key") == KEY, "x-api-key" in headers)
check("C1: effort in output_config", body.get("output_config") == {"effort": "low"}, body.get("output_config"))
check("C1: max_tokens >= 2048", body.get("max_tokens", 0) >= 2048, body.get("max_tokens"))
check("C1: tool in Claude schema", body["tools"][0].get("name") == "propose_booking" and "input_schema" in body["tools"][0] and "tool_choice" not in body, body.get("tools"))
check("C1: tool input_schema is object", body["tools"][0]["input_schema"].get("type") == "object", body["tools"][0])

reset()
QUEUES["anthropic"].append(claude_ok([text_block("ok")]))
call_claude(effort="bogus")
check("C1b: invalid effort -> no output_config", "output_config" not in REQUESTS[-1]["json"], REQUESTS[-1]["json"])
reset()
QUEUES["anthropic"].append(claude_ok([text_block("ok")]))
call_claude(effort="")
check("C1c: empty effort -> no output_config", "output_config" not in REQUESTS[-1]["json"], REQUESTS[-1]["json"])
reset()
os.environ["AI_MAX_TOKENS"] = "5000"
QUEUES["anthropic"].append(claude_ok([text_block("ok")]))
call_claude()
check("C1d: max_tokens follows AI_MAX_TOKENS when larger", REQUESTS[-1]["json"]["max_tokens"] == 5000, REQUESTS[-1]["json"]["max_tokens"])
os.environ.pop("AI_MAX_TOKENS")
reset()
QUEUES["anthropic"].append(claude_ok([text_block("ok")]))
call_claude()
check("C1e: no tools unless enabled", "tools" not in REQUESTS[-1]["json"], REQUESTS[-1]["json"])

# --- 2. history conversion ---------------------------------------------------
m = A._claude_messages(
    [{"role": "model", "text": "a0"}, {"role": "model", "text": "a1"}, {"role": "user", "text": "u1"}, {"role": "user", "text": "u2"}, {"role": "model", "text": "a2"}],
    "u3",
)
check("C2: leading assistant turns dropped, starts with user", m[0]["role"] == "user", m)
check("C2: same-role turns joined with newline", m[0]["content"] == "u1\nu2", m)
check("C2: strict alternation", [x["role"] for x in m] == ["user", "assistant", "user"], m)
m2 = A._claude_messages([{"role": "user", "text": "x"}, {"role": "user", "text": "y"}], "z")
check("C2: trailing user merged with new message", m2 == [{"role": "user", "content": "x\ny\nz"}], m2)
m3 = A._claude_messages([{"role": "model", "text": "only"}], "hi")
check("C2: only assistant history -> just new message", m3 == [{"role": "user", "content": "hi"}], m3)

# --- 3. thinking + text ------------------------------------------------------
reset()
QUEUES["anthropic"].append(
    claude_ok(
        [
            {"type": "thinking", "thinking": "THINK-SECRET", "signature": "sig"},
            text_block("คำตอบจริง"),
        ]
    )
)
out = call_claude()
check("C3: thinking skipped, text returned", out == "คำตอบจริง", out)

# --- 4. tool_use -> draft tag; full path stores the draft ---------------------
TODAY = datetime.now(A.THAI_TZ).date()
FUTURE_ISO = (TODAY + timedelta(days=20)).isoformat()
ARGS = {
    "customer_name": "คุณทดสอบ ใจดี",
    "phone": "0812345678",
    "service_name": "ทำเล็บเจล",
    "booking_date": FUTURE_ISO,
    "booking_time": "10:30",
}
reset()
QUEUES["anthropic"].append(
    claude_ok(
        [
            {"type": "thinking", "thinking": "t", "signature": "s"},
            text_block("ได้ข้อมูลครบแล้วค่ะ"),
            {"type": "tool_use", "id": "toolu_1", "name": "propose_booking", "input": ARGS},
        ],
        stop="tool_use",
    )
)
out = call_claude(enable_booking_tool=True)
check("C4: tag appended", out.startswith("ได้ข้อมูลครบแล้วค่ะ\n[BOOKING_DRAFT:") and out.endswith("]"), out)
check("C4: tag carries the args", "0812345678" in out and "ทำเล็บเจล" in out, out)
reset()
QUEUES["anthropic"].append(claude_ok([{"type": "tool_use", "id": "t", "name": "other_tool", "input": {"a": 1}}], stop="tool_use"))
out = call_claude(enable_booking_tool=True)
check("C4b: unexpected tool name ignored, no text -> None", out is None, out)
reset()
QUEUES["anthropic"].append(claude_ok([{"type": "tool_use", "id": "t", "name": "propose_booking", "input": ARGS}], stop="tool_use"))
out = call_claude(enable_booking_tool=False)
check("C4c: tool_use ignored when tool not enabled", out is None, out)

SHOP = "claudeshop"
CFG = {
    "shop_id": SHOP,
    "shop_name": "ClaudeShop",
    "apps_script_url": "https://example.invalid/exec",
    "enable_booking": True,
    "anthropic_api_key": KEY,
    "claude_models": ["claude-haiku-5-5"],
    "claude_effort": "low",
    "groq_api_key": "gsk_test",
}


def ask(cfg, user, message):
    with patch("httpx.AsyncClient", FakeAsyncClient):
        with patch.object(A, "save_booking_to_sheets", return_value=True):
            return asyncio.run(A.ask_shop_ai(cfg, user, message))


os.environ["AI_PROVIDER_ORDER"] = "claude,groq"
reset()
user = "U-claude-1"
key = (SHOP, user)
A.PENDING_BOOKINGS.pop(key, None)
QUEUES["anthropic"].append(
    claude_ok([text_block("ครบแล้วค่ะ"), {"type": "tool_use", "id": "t", "name": "propose_booking", "input": ARGS}], stop="tool_use")
)
reply, alert, handover = ask(CFG, user, "จองคิวทำเล็บเจลค่ะ")
stored = A.PENDING_BOOKINGS.get(key)
check("C4d: draft stored via claude tool call", isinstance(stored, dict) and stored.get("phone") == "0812345678", stored)
check("C4d: customer gets the code-built recap", A._MSG_PROPOSE_INTRO in reply and "ทำเล็บเจล" in reply, reply)
check("C4d: answered by claude only (no groq call)", [r["url"] for r in REQUESTS if "anthropic" not in r["url"]] == [], [r["url"] for r in REQUESTS])

# --- 5. errors: cooldown / no cooldown / next provider ---------------------------
def status_err(status, error_type="x_error", url=ANTHROPIC_URL):
    return resp(status, {"type": "error", "error": {"type": error_type, "message": "m"}}, url)


for status, expect_label, low, high in (
    (429, "429 cools short", 1, A.COOLDOWN_RATE + 1),
    (401, "401 cools long", A.COOLDOWN_RATE + 1, A.COOLDOWN_AUTH + 1),
    (403, "403 cools long", A.COOLDOWN_RATE + 1, A.COOLDOWN_AUTH + 1),
    (402, "402 cools long", A.COOLDOWN_RATE + 1, A.COOLDOWN_AUTH + 1),
):
    reset()
    QUEUES["anthropic"].append(status_err(status))
    out = call_claude()
    left = cooldown_seconds()
    check("C5: %s" % expect_label, out is None and low <= left <= high, (out, left))
    check("C5: %d -> provider not ready" % status, not A._provider_ready("claude", KEY))

for status in (400, 500, 503, 529):
    reset()
    QUEUES["anthropic"].append(status_err(status, "overloaded_error"))
    out = call_claude()
    check("C5: %d does not cool" % status, out is None and A._provider_ready("claude", KEY), cooldown_seconds())

reset()
QUEUES["anthropic"].append(httpx.ReadTimeout("timeout"))
out = call_claude()
check("C5: timeout does not cool", out is None and A._provider_ready("claude", KEY))

reset()
bad = httpx.Response(500, text="error 402 billing 429 401", request=httpx.Request("POST", ANTHROPIC_URL))
QUEUES["anthropic"].append(bad)
call_claude()
check("C5: 402/429/401 in the text of a 500 does not cool (status code only)", A._provider_ready("claude", KEY))

# next model in the list is still tried after a failure
reset()
QUEUES["anthropic"].extend([status_err(529), claude_ok([text_block("from second model")])])
out = call_claude(models=["m1", "m2"])
check("C5: 529 on model 1 -> model 2 answers", out == "from second model" and [r["json"]["model"] for r in REQUESTS] == ["m1", "m2"], (out, REQUESTS))

# 402 on another provider cools it too; 400 does not
for name in ("groq", "openai", "gemini"):
    A._PROVIDER_COOLDOWN.clear()
    A._cool_if_fatal(name, httpx.HTTPStatusError("x", request=httpx.Request("POST", "https://x"), response=status_err(402)), "k")
    check("C5: 402 cools %s" % name, not A._provider_ready(name, "k"))
A._PROVIDER_COOLDOWN.clear()
A._cool_if_fatal("groq", httpx.HTTPStatusError("x", request=httpx.Request("POST", "https://x"), response=status_err(400)), "k")
check("C5: 400 does not cool groq", A._provider_ready("groq", "k"))

# 529 -> next provider answers, claude not cooled
os.environ["AI_PROVIDER_ORDER"] = "claude,groq"
reset()
QUEUES["anthropic"].append(status_err(529, "overloaded_error"))
QUEUES["groq"].append(groq_ok("ตอบโดยกร็อก"))
reply, _, _ = ask(dict(CFG, enable_booking=False), "U-claude-2", "สวัสดีค่ะ")
check("C5: 529 -> groq answers", "ตอบโดยกร็อก" in reply, reply)
check("C5: 529 -> claude not cooled", A._provider_ready("claude", KEY))

# 401 -> next provider answers, claude cooled; next message skips claude
reset()
QUEUES["anthropic"].append(status_err(401, "authentication_error"))
QUEUES["groq"].extend([groq_ok("ตอบโดยกร็อก 1"), groq_ok("ตอบโดยกร็อก 2")])
ask(dict(CFG, enable_booking=False), "U-claude-3", "สวัสดีค่ะ")
n_claude_before = sum(1 for r in REQUESTS if "anthropic" in r["url"])
ask(dict(CFG, enable_booking=False), "U-claude-3", "ขอบคุณค่ะ")
n_claude_after = sum(1 for r in REQUESTS if "anthropic" in r["url"])
check("C5: after 401 the next message skips claude", n_claude_before == 1 and n_claude_after == 1, (n_claude_before, n_claude_after))

# --- 6. no ANTHROPIC key -> skipped ----------------------------------------------
reset()
QUEUES["groq"].append(groq_ok("ตอบโดยกร็อก"))
reply, _, _ = ask(dict(CFG, anthropic_api_key="", enable_booking=False), "U-claude-4", "สวัสดีค่ะ")
check("C6: no key -> claude skipped, groq answers", "ตอบโดยกร็อก" in reply and not any("anthropic" in r["url"] for r in REQUESTS), [r["url"] for r in REQUESTS])

# --- 7. per-shop provider order in one server ----------------------------------------
os.environ["AI_PROVIDER_ORDER"] = "groq"
os.environ["SHOPA_AI_PROVIDER_ORDER"] = "claude,groq"
os.environ.pop("SHOPB_AI_PROVIDER_ORDER", None)
reset()
QUEUES["anthropic"].append(claude_ok([text_block("ตอบโดยคล็อด")]))
QUEUES["groq"].append(groq_ok("ตอบโดยกร็อก"))
cfg_a = dict(CFG, shop_id="shopa", shop_name="A", enable_booking=False)
cfg_b = dict(CFG, shop_id="shopb", shop_name="B", enable_booking=False)
reply_a, _, _ = ask(cfg_a, "U-a", "สวัสดีค่ะ")
urls_after_a = [r["url"] for r in REQUESTS]
reply_b, _, _ = ask(cfg_b, "U-b", "สวัสดีค่ะ")
urls_after_b = [r["url"] for r in REQUESTS]
check("C7: shop A (claude,groq) -> claude", "ตอบโดยคล็อด" in reply_a and urls_after_a == [ANTHROPIC_URL], (reply_a, urls_after_a))
check("C7: shop B (global groq) -> groq", "ตอบโดยกร็อก" in reply_b and "anthropic" not in urls_after_b[-1], (reply_b, urls_after_b))
check("C7: _provider_order per shop", A._provider_order("shopa") == ["claude", "groq"] and A._provider_order("shopb") == ["groq"], (A._provider_order("shopa"), A._provider_order("shopb")))
os.environ["SHOPA_AI_PROVIDER_ORDER"] = "nonsense,typo"
check("C7: per-shop value with no known provider -> global", A._provider_order("shopa") == ["groq"], A._provider_order("shopa"))
os.environ.pop("SHOPA_AI_PROVIDER_ORDER")

# --- 8. log never carries the key, headers, request or customer text ----------------------
class Collect(logging.Handler):
    def __init__(self):
        super().__init__(logging.DEBUG)
        self.lines = []

    def emit(self, record):
        self.lines.append(record.getMessage())


collector = Collect()
root = logging.getLogger()
old_level = root.level
root.addHandler(collector)
root.setLevel(logging.DEBUG)
try:
    for item in (
        status_err(401, "authentication_error"),
        status_err(429, "rate_limit_error"),
        status_err(529, "overloaded_error"),
        status_err(400, "invalid_request_error"),
        httpx.ReadTimeout("timeout"),
    ):
        reset()
        QUEUES["anthropic"].append(item)
        call_claude(user=SECRET_TEXT)
finally:
    root.removeHandler(collector)
    root.setLevel(old_level)
joined = "\n".join(collector.lines)
check("C8: logs exist", "Claude (claude-haiku-5-5) failed" in joined, joined[:200])
check("C8: no api key in logs", KEY not in joined and "sk-ant" not in joined, joined)
check("C8: no customer text in logs", SECRET_TEXT not in joined, joined)
check("C8: no system prompt / headers in logs", "SYSTEM-PROMPT" not in joined and "x-api-key" not in joined.lower(), joined)
check("C8: status and error.type are logged", "status=401" in joined and "error_type=overloaded_error" in joined and "error_type=invalid_request_error" in joined, joined)

# --- 9. per-shop models / defaults (config) ------------------------------------------------
import config

for var in ("DEFAULT_LINE_TOKEN", "DEFAULT_LINE_SECRET", "OTHER_LINE_TOKEN", "OTHER_LINE_SECRET"):
    os.environ[var] = "x"
cfg_default = config.get_shop_config("default")
cfg_other = config.get_shop_config("other")
check("C9: unset -> claude model default haiku", cfg_default["claude_models"] == ["claude-haiku-5-5"] and cfg_other["claude_models"] == ["claude-haiku-5-5"], cfg_default["claude_models"])
check("C9: unset -> effort low", cfg_default["claude_effort"] == "low", cfg_default["claude_effort"])
check("C9: unset -> groq/gemini/openai models unchanged", cfg_default["groq_models"] == ["openai/gpt-oss-120b"] and cfg_default["models"] == ["gemini-3.5-flash-lite"] and cfg_default["openai_models"] == ["gpt-4o-mini"], cfg_default)
check("C9: unset -> no anthropic key", cfg_default["anthropic_api_key"] == "", cfg_default["anthropic_api_key"])

os.environ["DEFAULT_CLAUDE_MODELS"] = "claude-sonnet-5-5"
check("C9: DEFAULT_CLAUDE_MODELS applies to shop default", config.get_shop_config("default")["claude_models"] == ["claude-sonnet-5-5"])
check("C9: ... and not to another shop", config.get_shop_config("other")["claude_models"] == ["claude-haiku-5-5"])
os.environ["CLAUDE_MODELS"] = "claude-haiku-5-5, claude-sonnet-5-5"
check("C9: server-wide CLAUDE_MODELS is the fallback for others", config.get_shop_config("other")["claude_models"] == ["claude-haiku-5-5", "claude-sonnet-5-5"])
check("C9: per-shop wins over server-wide", config.get_shop_config("default")["claude_models"] == ["claude-sonnet-5-5"])
os.environ["DEFAULT_GROQ_MODELS"] = "groq-model-x"
os.environ["DEFAULT_GEMINI_MODELS"] = "gemini-x"
cfg_default = config.get_shop_config("default")
check("C9: per-shop groq/gemini models", cfg_default["groq_models"] == ["groq-model-x"] and cfg_default["models"] == ["gemini-x"], cfg_default)
check("C9: other shop keeps default groq/gemini", config.get_shop_config("other")["groq_models"] == ["openai/gpt-oss-120b"])

os.environ["DEFAULT_CLAUDE_EFFORT"] = "medium"
check("C9: per-shop effort", config.get_shop_config("default")["claude_effort"] == "medium")
os.environ["DEFAULT_CLAUDE_EFFORT"] = "turbo"
check("C9: invalid per-shop effort falls back to server-wide, then not sent", config.get_shop_config("default")["claude_effort"] == "", config.get_shop_config("default")["claude_effort"])
os.environ["CLAUDE_EFFORT"] = "high"
check("C9: invalid per-shop effort -> valid server-wide", config.get_shop_config("default")["claude_effort"] == "high")
os.environ["DEFAULT_ANTHROPIC_API_KEY"] = "k-shop"
os.environ["ANTHROPIC_API_KEY"] = "k-global"
check("C9: key per-shop then global", config.get_shop_config("default")["anthropic_api_key"] == "k-shop" and config.get_shop_config("other")["anthropic_api_key"] == "k-global")
check("C9: inspect_shop_env lists ANTHROPIC_API_KEY (SET/MISSING only)", config.inspect_shop_env("default")["fields"].get("ANTHROPIC_API_KEY") == "SET" and config.inspect_shop_env("other")["fields"].get("ANTHROPIC_API_KEY") == "MISSING", config.inspect_shop_env("default")["fields"])
check("C9: ANTHROPIC_API_KEY not a shop-discovery suffix", not any("ANTHROPIC" in s for s in config.SHOP_ENV_SUFFIXES))

# --- 10. defaults unchanged in a clean child process -------------------------------------
child_env = {k: v for k, v in os.environ.items() if not (k.endswith("AI_PROVIDER_ORDER") or "CLAUDE" in k or "ANTHROPIC" in k or k.endswith("_MODELS"))}
child_env["BOOKING_DB_PATH"] = path
child_env["PYTHONIOENCODING"] = "utf-8"
code = "import ai_agent as A; print(','.join(A._provider_order('x')))"
out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=child_env, cwd=os.path.dirname(os.path.abspath(__file__)))
check("C10: nothing set -> order groq,gemini", out.stdout.strip().splitlines()[-1:] == ["groq,gemini"], (out.stdout[-200:], out.stderr[-200:]))

for suffix in ("", "-wal", "-shm"):
    try:
        os.unlink(path + suffix)
    except OSError:
        pass

failed = RESULTS.count(False)
print("")
print("TOTAL: %d checks, %d failed" % (len(RESULTS), failed))
raise SystemExit(1 if failed else 0)
