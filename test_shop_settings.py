"""Per-shop settings (TASK_003): shop value > server-wide value > code default.

Plain script, no pytest: prints PASS/FAIL and exits 1 on any failure.
Every case saves the env keys it touches and restores them afterwards, so the
developer's shell (or .env) does not leak into other test files.
"""

import asyncio
import os
import subprocess
import sys
import tempfile
from contextlib import contextmanager

fd, path = tempfile.mkstemp(suffix=".db")
os.close(fd)
os.environ["BOOKING_DB_PATH"] = path

import db
from shop_env import shop_setting
import ai_agent as A

db.init_db()

RESULTS = []

# (Thai, escaped) "raa-khaa 500 baat" / "kin ya a-rai"
PRICE_TEXT = "\u0e23\u0e32\u0e04\u0e32 500 \u0e1a\u0e32\u0e17"
MEDICAL_TEXT = "\u0e01\u0e34\u0e19\u0e22\u0e32\u0e2d\u0e30\u0e44\u0e23"

SETTINGS = (
    "PRICE_GUARD_MODE",
    "MEDICAL_GUARD_MODE",
    "BOOKING_CLAIM_GUARD_MODE",
    "MEDICAL_GUARD_MESSAGE",
    "KNOWLEDGE_CACHE_TTL",
    "SHOP_CAPACITY",
    "DEFAULT_SERVICE_MINUTES",
)

SHOP_PREFIXES = ("NAILLY", "SHOPA", "SHOPB", "DEFAULT", "TTL0", "TTL60", "TTLBAD")


def check(label, ok, detail=""):
    RESULTS.append(bool(ok))
    line = ("PASS  " if ok else "FAIL  ") + label
    if not ok:
        line += "   <- " + repr(detail)[:120]
    print(line)


@contextmanager
def env(**values):
    """Apply env values for one case and restore the previous values after."""
    saved = {key: os.environ.get(key) for key in values}
    try:
        for key, value in values.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        yield
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def blank(prefixes=SHOP_PREFIXES):
    """Every setting key unset (global and per-shop) for an isolated case."""
    keys = list(SETTINGS)
    for prefix in prefixes:
        keys.extend(prefix + "_" + name for name in SETTINGS)
    return {key: None for key in keys}


# --- 1) shop_env.shop_setting: the raw candidate pair ------------------------
with env(**dict(blank(), SHOP_CAPACITY="2", NAILLY_SHOP_CAPACITY="  3  ")):
    check("helper: shop value wins", shop_setting("nailly", "SHOP_CAPACITY") == ("3", "2"),
          shop_setting("nailly", "SHOP_CAPACITY"))
    check("helper: shop id is upper-cased and stripped",
          shop_setting("  NaiLLY ", "SHOP_CAPACITY") == ("3", "2"))
    check("helper: empty shop skips the shop step",
          shop_setting("", "SHOP_CAPACITY") == ("", "2"))
    check("helper: blank shop id skips the shop step",
          shop_setting("   ", "SHOP_CAPACITY") == ("", "2"))

with env(**dict(blank(), SHOP_CAPACITY="2", NAILLY_SHOP_CAPACITY="   ")):
    check("helper: whitespace-only shop value counts as unset",
          shop_setting("nailly", "SHOP_CAPACITY") == ("", "2"))

# --- 2) guard modes: shop > global > code default ---------------------------
with env(**dict(
    blank(),
    PRICE_GUARD_MODE="warn",
    NAILLY_PRICE_GUARD_MODE="block",
    MEDICAL_GUARD_MODE="block",
    NAILLY_MEDICAL_GUARD_MODE="off",
    BOOKING_CLAIM_GUARD_MODE="block",
    NAILLY_BOOKING_CLAIM_GUARD_MODE="warn",
)):
    check("mode: price shop wins",
          A._guard_mode("PRICE_GUARD_MODE", "warn", "nailly") == "block")
    check("mode: medical shop wins",
          A._guard_mode("MEDICAL_GUARD_MODE", "block", "nailly") == "off")
    check("mode: claim shop wins",
          A._guard_mode("BOOKING_CLAIM_GUARD_MODE", "block", "nailly") == "warn")
    check("mode: other shop gets global",
          A._guard_mode("PRICE_GUARD_MODE", "warn", "other") == "warn")
    check("mode: empty shop gets global",
          A._guard_mode("PRICE_GUARD_MODE", "warn", "") == "warn")

with env(**dict(blank(), PRICE_GUARD_MODE="off", NAILLY_PRICE_GUARD_MODE="xyz")):
    check("mode: invalid shop value falls back to global, not default",
          A._guard_mode("PRICE_GUARD_MODE", "warn", "nailly") == "off")

with env(**dict(blank(), NAILLY_PRICE_GUARD_MODE="xyz")):
    check("mode: invalid shop value with no global falls back to default",
          A._guard_mode("PRICE_GUARD_MODE", "warn", "nailly") == "warn")

with env(**blank()):
    check("mode: nothing set falls back to default",
          A._guard_mode("PRICE_GUARD_MODE", "warn", "nailly") == "warn")

# --- 3) two shops in one server do not leak into each other -----------------
with env(**dict(blank(), SHOPA_PRICE_GUARD_MODE="block", SHOPB_PRICE_GUARD_MODE="warn")):
    out_a, kind_a, mode_a = A._guard_risky_reply(PRICE_TEXT, "shopa")
    out_b, kind_b, mode_b = A._guard_risky_reply(PRICE_TEXT, "shopb")
    check("two shops: A block replaces the text",
          kind_a == A.GUARD_KIND_PRICE and out_a == A._MSG_PRICE_GUARD_CUSTOMER
          and mode_a == "block")
    check("two shops: B warn keeps the text",
          kind_b == A.GUARD_KIND_PRICE and out_b == PRICE_TEXT and mode_b == "warn")
    check("two shops: same reply text, different outcome", out_a != out_b)

with env(**dict(blank(), PRICE_GUARD_MODE="block")):
    old = A._guard_risky_reply(PRICE_TEXT)
    empty = A._guard_risky_reply(PRICE_TEXT, "")
    check("empty shop id equals the pre-TASK_003 call",
          old == empty and old[0] == A._MSG_PRICE_GUARD_CUSTOMER)

# --- 4) medical guard message ----------------------------------------------
SHOP_MSG = "shop message X"
GLOBAL_MSG = "global message Y"
with env(**dict(blank(), MEDICAL_GUARD_MESSAGE=GLOBAL_MSG,
                NAILLY_MEDICAL_GUARD_MESSAGE=SHOP_MSG)):
    check("message: shop wins", A._medical_guard_message("nailly") == SHOP_MSG)
    check("message: other shop gets global", A._medical_guard_message("other") == GLOBAL_MSG)

with env(**dict(blank(), NAILLY_MEDICAL_GUARD_MESSAGE="   ")):
    check("message: whitespace-only shop value falls back to default",
          A._medical_guard_message("nailly") == A._MSG_MEDICAL_GUARD_CUSTOMER)

with env(**dict(blank(), NAILLY_MEDICAL_GUARD_MESSAGE=SHOP_MSG,
                NAILLY_MEDICAL_GUARD_MODE="block")):
    out, kind, mode = A._guard_risky_reply(MEDICAL_TEXT, "nailly")
    check("message: guard uses the shop text",
          kind == A.GUARD_KIND_MEDICAL and out == SHOP_MSG and mode == "block")

# --- 5) shop capacity -------------------------------------------------------
with env(**dict(blank(), SHOP_CAPACITY="1", NAILLY_SHOP_CAPACITY="2")):
    check("capacity: shop wins", db._shop_capacity("nailly") == 2)
    check("capacity: other shop gets global", db._shop_capacity("other") == 1)
    check("capacity: empty shop gets global", db._shop_capacity() == 1)

with env(**dict(blank(), SHOP_CAPACITY="2", NAILLY_SHOP_CAPACITY="abc")):
    check("capacity: invalid shop value falls back to global",
          db._shop_capacity("nailly") == 2)

with env(**dict(blank(), SHOP_CAPACITY="2", NAILLY_SHOP_CAPACITY="0")):
    check("capacity: zero shop value falls back to global",
          db._shop_capacity("nailly") == 2)

with env(**blank()):
    check("capacity: nothing set falls back to one room", db._shop_capacity("nailly") == 1)

# --- 6) default service minutes + the DEFAULT_ prefix trap ------------------
with env(**dict(blank(), DEFAULT_SERVICE_MINUTES="45")):
    check("duration: global value applies to a shop", db._service_minutes(None, "nailly", "") == 45)
    check("duration: DEFAULT_SERVICE_MINUTES is global, not shop default's",
          db._service_minutes(None, "default", "") == 45)

with env(**dict(blank(), DEFAULT_SERVICE_MINUTES="45", DEFAULT_DEFAULT_SERVICE_MINUTES="30")):
    check("duration: shop 'default' can set its own value",
          db._service_minutes(None, "default", "") == 30)
    check("duration: another shop still gets the global 45",
          db._service_minutes(None, "nailly", "") == 45)

with env(**dict(blank(), DEFAULT_SERVICE_MINUTES="45", NAILLY_DEFAULT_SERVICE_MINUTES="90")):
    check("duration: shop value 90 wins over global 45",
          db._service_minutes(None, "nailly", "") == 90)
    check("duration: an unset shop keeps the global", db._service_minutes(None, "other", "") == 45)

with env(**blank()):
    check("duration: nothing set falls back to 60", db._service_minutes(None, "nailly", "") == 60)

# --- 7) _slot_taken uses the capacity of the shop that books ---------------
DATE = "2027-01-15"


def booking_state(shop, when, user):
    _, state = db.claim_booking(
        shop,
        user,
        {
            "customer_name": "Ann",
            "phone": "0812345678",
            "service_name": "cleaning",
            "booking_date": DATE,
            "booking_time": when,
        },
    )
    return state


with env(**dict(blank(), SHOPA_SHOP_CAPACITY="1", SHOPB_SHOP_CAPACITY="2")):
    check("slot: shop A first booking", booking_state("shopa", "10:00", "U-A1") == "new")
    check("slot: shop A second overlapping booking is taken",
          booking_state("shopa", "10:30", "U-A2") == "slot_taken")
    check("slot: shop B first booking", booking_state("shopb", "10:00", "U-B1") == "new")
    check("slot: shop B second overlapping booking still fits",
          booking_state("shopb", "10:30", "U-B2") == "new")
    check("slot: shop B third overlapping booking is taken",
          booking_state("shopb", "10:15", "U-B3") == "slot_taken")


# --- 8) knowledge cache ttl per shop ---------------------------------------
async def _ttl_cases():
    calls = {"n": 0}

    async def fake_get_shop_knowledge(shop_id, apps_script_url):
        calls["n"] += 1
        return "knowledge #%d for %s" % (calls["n"], shop_id)

    original = A.get_shop_knowledge
    A.get_shop_knowledge = fake_get_shop_knowledge
    try:
        A.KNOWLEDGE_CACHE.clear()
        with env(**dict(blank(), KNOWLEDGE_CACHE_TTL="60", TTL0_KNOWLEDGE_CACHE_TTL="0")):
            first = await A._get_cached_knowledge("ttl0", "url-zero")
            second = await A._get_cached_knowledge("ttl0", "url-zero")
            check("ttl: shop 0 fetches every call",
                  calls["n"] == 2 and first != second, (calls["n"], first, second))

            calls["n"] = 0
            first = await A._get_cached_knowledge("ttl60", "url-sixty")
            second = await A._get_cached_knowledge("ttl60", "url-sixty")
            check("ttl: global 60 caches",
                  calls["n"] == 1 and first == second, (calls["n"], first, second))

        A.KNOWLEDGE_CACHE.clear()
        calls["n"] = 0
        with env(**dict(blank(), KNOWLEDGE_CACHE_TTL="banana")):
            await A._get_cached_knowledge("ttlbad", "url-bad")
            await A._get_cached_knowledge("ttlbad", "url-bad")
            check("ttl: invalid value falls back to 60 (cached)", calls["n"] == 1)

        A.KNOWLEDGE_CACHE.clear()
        calls["n"] = 0
        with env(**blank()):
            await A._get_cached_knowledge("ttlnone", "url-none")
            await A._get_cached_knowledge("ttlnone", "url-none")
            check("ttl: nothing set falls back to 60 (cached)", calls["n"] == 1)
    finally:
        A.get_shop_knowledge = original
        A.KNOWLEDGE_CACHE.clear()


asyncio.run(_ttl_cases())

# --- 9) GEMINI_MODELS default (checked in a child process: needs config) ----
CHILD_GEMINI = (
    "import os, config;"
    "os.environ.pop('GEMINI_MODELS', None);"
    "os.environ['T_LINE_CHANNEL_ACCESS_TOKEN'] = 'tok';"
    "os.environ['T_LINE_CHANNEL_SECRET'] = 'sec';"
    "print(','.join(config.get_shop_config('T')['models']))"
)
child = subprocess.run([sys.executable, "-c", CHILD_GEMINI],
                       capture_output=True, text=True, timeout=120)
check("gemini: unset GEMINI_MODELS defaults to gemini-3.5-flash-lite",
      child.returncode == 0 and child.stdout.strip() == "gemini-3.5-flash-lite",
      (child.returncode, child.stdout.strip(), child.stderr.strip()[-200:]))

# --- 10) importing db/ai_agent must not import config (and thus .env) ------
CHILD_NO_CONFIG = (
    "import sys, db, ai_agent;"
    "sys.exit(0 if 'config' not in sys.modules else 1)"
)
child = subprocess.run([sys.executable, "-c", CHILD_NO_CONFIG],
                       capture_output=True, text=True, timeout=120)
check("fresh process: importing db and ai_agent does not import config",
      child.returncode == 0, (child.returncode, child.stderr.strip()[-200:]))

src = open("shop_env.py", encoding="utf-8").read()
check("shop_env: no dotenv / config import",
      "dotenv" not in src and "import config" not in src)

# --- results ---------------------------------------------------------------
for suffix in ("", "-wal", "-shm"):
    try:
        os.unlink(path + suffix)
    except OSError:
        pass

failed = RESULTS.count(False)
print("")
print("TOTAL: %d checks, %d failed" % (len(RESULTS), failed))
raise SystemExit(1 if failed else 0)
