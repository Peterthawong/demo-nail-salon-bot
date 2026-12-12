import asyncio
import logging
import os
import tempfile

fd, path = tempfile.mkstemp(suffix=".db")
os.close(fd)
os.environ["BOOKING_DB_PATH"] = path
os.environ["SHADOW_COMMITS"] = "1"

import db
import ai_agent

db.init_db()
db.append_commit("sV", "ai", "U1", "CREATE", {"a": 1})
db.append_commit("sV", "ai", "U1", "RESCHEDULE", {"a": 2}, prev_state={"a": 1})
ai_agent._SHADOW_COMMITS_COUNTER["ok"] = 3
ai_agent._SHADOW_COMMITS_COUNTER["error"] = 1

from starlette.requests import Request
import main

RESULTS = []


def make_req(key=""):
    headers = [(b"x-admin-key", key.encode("utf-8"))] if key else []
    return Request({"type": "http", "method": "GET", "path": "/health/default", "headers": headers, "client": ("testclient", 1), "query_string": b""})


def check(label, ok, detail=""):
    RESULTS.append(bool(ok))
    line = ("PASS  " if ok else "FAIL  ") + label
    if not ok:
        line += "   <- " + repr(detail)[:60]
    print(line)


class _Grab(logging.Handler):
    def __init__(self):
        super().__init__()
        self.lines = []

    def emit(self, record):
        self.lines.append(record.getMessage())


grab = _Grab()
root = logging.getLogger()
root.addHandler(grab)
root.setLevel(logging.INFO)

unauth_res = asyncio.run(main.shop_health("default", ping=True, request=make_req()))
check("health: unauthenticated returns minimal ok only", unauth_res == {"status": "ok", "shop_id": "default"}, unauth_res)

res = asyncio.run(main.shop_health("default"))
check("health: shadow enabled", res.get("shadow_commits_enabled") == 1, res.get("shadow_commits_enabled"))
check("health: shadow ok", res.get("shadow_commits_ok") == 3, res.get("shadow_commits_ok"))
check("health: shadow error", res.get("shadow_commits_error") == 1, res.get("shadow_commits_error"))
check("health: commits total", res.get("commits_total") == 2, res.get("commits_total"))
check("health: push_sent kept", res.get("push_sent") == 0, res.get("push_sent"))
check("health: pending_sync kept", res.get("pending_sync") == 0, res.get("pending_sync"))

# --- TASK_003: effective per-shop settings ---------------------------------
MSG = "\u0e02\u0e49\u0e2d\u0e04\u0e27\u0e32\u0e21\u0e17\u0e14\u0e2a\u0e2d\u0e1a health"
os.environ["SHOP_CAPACITY"] = "2"
os.environ["DEFAULT_SHOP_CAPACITY"] = "3"
os.environ["PRICE_GUARD_MODE"] = "warn"
os.environ["DEFAULT_PRICE_GUARD_MODE"] = "block"
os.environ["KNOWLEDGE_CACHE_TTL"] = "60"
os.environ["DEFAULT_KNOWLEDGE_CACHE_TTL"] = "0"
os.environ["DEFAULT_SERVICE_MINUTES"] = "45"
os.environ["MEDICAL_GUARD_MESSAGE"] = MSG

unauth_res = asyncio.run(main.shop_health("default", ping=True, request=make_req()))
check("health: unauthenticated returns minimal ok only", unauth_res == {"status": "ok", "shop_id": "default"}, unauth_res)

res = asyncio.run(main.shop_health("default"))
st = res.get("settings") or {}
check("health: settings has 7 entries", len(st) == 7, sorted(st))
check("health: capacity comes from the shop",
      st.get("shop_capacity") == {"value": 3, "source": "shop"}, st.get("shop_capacity"))
check("health: price mode comes from the shop",
      st.get("price_guard_mode") == {"value": "block", "source": "shop"}, st.get("price_guard_mode"))
check("health: ttl comes from the shop",
      st.get("knowledge_cache_ttl") == {"value": 0, "source": "shop"},
      st.get("knowledge_cache_ttl"))
check("health: medical mode falls back to the default",
      st.get("medical_guard_mode") == {"value": "block", "source": "default"},
      st.get("medical_guard_mode"))
check("health: medical message is a length and a source only",
      st.get("medical_guard_message") == {"chars": len(MSG), "source": "global"},
      st.get("medical_guard_message"))
check("health: DEFAULT_SERVICE_MINUTES stays global for shop default",
      st.get("default_service_minutes") == {"value": 45, "source": "global"},
      st.get("default_service_minutes"))
check("health: the configured message text is not echoed", MSG not in str(res), "")

for _key in ("SHOP_CAPACITY", "DEFAULT_SHOP_CAPACITY", "PRICE_GUARD_MODE",
             "DEFAULT_PRICE_GUARD_MODE", "KNOWLEDGE_CACHE_TTL",
             "DEFAULT_KNOWLEDGE_CACHE_TTL", "DEFAULT_SERVICE_MINUTES",
             "MEDICAL_GUARD_MESSAGE"):
    os.environ.pop(_key, None)

grab.lines.clear()
asyncio.run(main.log_shops_on_startup())
joined = "\n".join(grab.lines)
check("startup: flag on logged", "shadow commits enabled=1" in joined, grab.lines[-3:])
check("startup: rows logged", "appointment_commits rows: 2" in joined, grab.lines[-3:])

os.environ["SHADOW_COMMITS"] = "0"
grab.lines.clear()
asyncio.run(main.log_shops_on_startup())
check("startup: flag off logged", "shadow commits enabled=0" in "\n".join(grab.lines), grab.lines[-3:])

root.removeHandler(grab)
os.unlink(path)

failed = RESULTS.count(False)
print("")
print("TOTAL: %d checks, %d failed" % (len(RESULTS), failed))
raise SystemExit(1 if failed else 0)
