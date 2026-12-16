import asyncio
import csv
import io
import logging
import os
import secrets
import time
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, Response
from linebot.v3 import WebhookParser
from linebot.v3.exceptions import InvalidSignatureError
from linebot.v3.messaging import (
    AsyncApiClient,
    AsyncMessagingApi,
    Configuration,
    MessageAction,
    PushMessageRequest,
    QuickReply,
    QuickReplyItem,
    ReplyMessageRequest,
    TextMessage
)
from linebot.v3.webhooks import ImageMessageContent, MessageEvent, TextMessageContent
import db
import admin_mode
import ai_agent
from shop_env import shop_setting
from ai_agent import SYSTEM_ERROR_REPLY, BOOKING_SAVE_TIMEOUT
from sheets_service import save_booking_to_sheets
from config import discover_shop_ids, get_shop_config, inspect_shop_env
from logging_config import setup_logging
from ai_agent import ask_shop_ai, cancel_choice_buttons, clear_knowledge_cache, confirm_buttons

setup_logging()
logger = logging.getLogger(__name__)

MESSAGE_COALESCE_SEC = float(os.getenv("MESSAGE_COALESCE_SEC", "1.0"))
RESYNC_INTERVAL_SEC = float(os.getenv("RESYNC_INTERVAL_SEC", "60"))
PRUNE_INTERVAL_SEC = float(os.getenv("PRUNE_INTERVAL_SEC", "3600"))
DAILY_SUMMARY_INTERVAL_SEC = float(os.getenv("DAILY_SUMMARY_INTERVAL_SEC", "60"))  # 0 = off

# (shop_id, date) already logged as skipped, so the loop does not repeat it every minute
_SUMMARY_MISSED_LOGGED: set[tuple[str, str]] = set()
_BACKGROUND_TASKS: set[asyncio.Task] = set()
_USER_LOCKS: dict[tuple[str, str], asyncio.Lock] = {}
_COALESCE_BUFFERS: dict[tuple[str, str], dict] = {}
_MAINTENANCE_TASKS: list[asyncio.Task] = []


def _track_task(coro) -> asyncio.Task:
    task = asyncio.create_task(coro)
    _BACKGROUND_TASKS.add(task)
    task.add_done_callback(_BACKGROUND_TASKS.discard)
    return task


def _get_user_lock(shop_id: str, user_id: str) -> asyncio.Lock:
    key = (shop_id, user_id)
    lock = _USER_LOCKS.get(key)
    if lock is None:
        lock = asyncio.Lock()
        _USER_LOCKS[key] = lock
    return lock


async def _resync_pending_once() -> None:
    try:
        rows = await asyncio.to_thread(db.list_all_pending, 20, 10)
    except Exception as exc:
        logger.error("background resync list failed: %r", exc)
        return
    for row in rows:
        shop_id = row.get("shop_id", "")
        uid = row.get("booking_uid", "")
        try:
            shop_config = get_shop_config(shop_id)
        except Exception:
            continue
        if not shop_config.get("apps_script_url"):
            continue
        try:
            ok = await asyncio.wait_for(
                asyncio.to_thread(
                    save_booking_to_sheets,
                    apps_script_url=shop_config["apps_script_url"],
                    customer_name=row["customer_name"],
                    phone=row["phone"],
                    service_name=row["service_name"],
                    booking_date=row["booking_date"],
                    booking_time=row["booking_time"],
                    note=row["note"],
                    user_id=row["user_id"],
                    shop_id=shop_id,
                    shop_name=shop_config.get("shop_name", ""),
                    booking_uid=uid,
                ),
                timeout=BOOKING_SAVE_TIMEOUT,
            )
        except Exception as exc:
            await asyncio.to_thread(db.mark_failed, uid, f"auto-resync: {type(exc).__name__}")
            continue
        if ok:
            await asyncio.to_thread(db.mark_synced, uid)
            logger.info("[%s] background resync synced uid=%s", shop_id, uid[:8])
        else:
            await asyncio.to_thread(db.mark_failed, uid, "auto-resync returned false")


async def _resync_loop() -> None:
    while True:
        await asyncio.sleep(max(5.0, RESYNC_INTERVAL_SEC))
        await _resync_pending_once()


async def _prune_loop() -> None:
    while True:
        await asyncio.sleep(max(60.0, PRUNE_INTERVAL_SEC))
        try:
            removed = await asyncio.to_thread(db.prune_state)
            _prune_rate_buckets(time.time())
            logger.info("periodic prune removed %d stale rows", removed)
        except Exception as exc:
            logger.error("periodic prune failed: %r", exc)


def _summary_shop_ids() -> list[str]:
    # discover_shop_ids leaves out the reserved prefixes, and "default" is a real shop
    return sorted({prefix.lower() for prefix in discover_shop_ids()} | {"default"})


async def _send_daily_summary(shop_id: str, now: datetime) -> None:
    try:
        config = get_shop_config(shop_id)
    except HTTPException:
        return
    if not config.get("admin_ids"):
        return
    status, text, count = await asyncio.to_thread(admin_mode.take_daily_summary, shop_id, now)
    if status == "missed":
        key = (shop_id, now.date().isoformat())
        if key not in _SUMMARY_MISSED_LOGGED:
            _SUMMARY_MISSED_LOGGED.add(key)
            logger.info("daily summary skipped shop=%s reason=window_passed", shop_id)
        return
    if status != "due":
        return
    sent = 0
    async with AsyncApiClient(Configuration(access_token=config["line_token"])) as api_client:
        api = AsyncMessagingApi(api_client)
        for admin_id in config["admin_ids"]:
            try:
                await api.push_message(PushMessageRequest(to=admin_id, messages=[TextMessage(text=text)]))
                sent += 1
                PUSH_COUNTER[shop_id] = PUSH_COUNTER.get(shop_id, 0) + 1
            except Exception as exc:
                logger.error("daily summary failed shop=%s error=%s", shop_id, type(exc).__name__)
    if sent:
        logger.info("daily summary sent shop=%s admins=%d bookings=%d", shop_id, sent, count)


async def _daily_summary_once(now: datetime) -> None:
    for shop_id in _summary_shop_ids():
        try:
            await _send_daily_summary(shop_id, now)
        except Exception as exc:
            logger.error("daily summary failed shop=%s error=%s", shop_id, type(exc).__name__)


async def _daily_summary_loop() -> None:
    while True:
        await asyncio.sleep(max(5.0, DAILY_SUMMARY_INTERVAL_SEC))
        try:
            await _daily_summary_once(datetime.now(ai_agent.THAI_TZ))
        except Exception as exc:
            logger.error("daily summary round failed: %s", type(exc).__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await log_shops_on_startup()
    if RESYNC_INTERVAL_SEC > 0:
        _MAINTENANCE_TASKS.append(asyncio.create_task(_resync_loop()))
    if PRUNE_INTERVAL_SEC > 0:
        _MAINTENANCE_TASKS.append(asyncio.create_task(_prune_loop()))
    if DAILY_SUMMARY_INTERVAL_SEC > 0:
        _MAINTENANCE_TASKS.append(asyncio.create_task(_daily_summary_loop()))
    try:
        yield
    finally:
        for task in _MAINTENANCE_TASKS:
            task.cancel()
        _MAINTENANCE_TASKS.clear()
        if _BACKGROUND_TASKS:
            await asyncio.wait(list(_BACKGROUND_TASKS), timeout=15.0)


app = FastAPI(title="Multi-Tenant AI Chatbot Engine", lifespan=lifespan)

PUSH_COUNTER = {}
RATE_USER_PER_MIN = int(os.getenv("RATE_USER_PER_MIN", "15"))
RATE_SHOP_PER_MIN = int(os.getenv("RATE_SHOP_PER_MIN", "150"))
RATE_NOTICE_INTERVAL = float(os.getenv("RATE_NOTICE_INTERVAL", "30"))

_USER_HITS = {}
_SHOP_HITS = {}
_RATE_NOTICE_TS = {}

_MSG_RATE_LIMITED = (
    "\u0e1e\u0e34\u0e21\u0e1e\u0e4c\u0e16\u0e35\u0e48\u0e40\u0e01\u0e34\u0e19\u0e44\u0e1b\u0e19\u0e30\u0e04\u0e30 \uD83D\uDE4F\n"
    "\u0e01\u0e23\u0e38\u0e13\u0e32\u0e23\u0e2d\u0e2a\u0e31\u0e01\u0e04\u0e23\u0e39\u0e48\u0e41\u0e25\u0e49\u0e27\u0e1e\u0e34\u0e21\u0e1e\u0e4c\u0e43\u0e2b\u0e21\u0e48\u0e2d\u0e35\u0e01\u0e04\u0e23\u0e31\u0e49\u0e07\u0e19\u0e30\u0e04\u0e30"
)


def _rate_allow(bucket: dict, key: str, limit: int, now: float) -> tuple:
    """Fixed-window counter. Returns (allowed, retry_after_seconds)."""
    window = int(now // 60)
    entry = bucket.get(key)
    if entry is None or entry[0] != window:
        bucket[key] = (window, 1)
        return True, 0
    if entry[1] < limit:
        bucket[key] = (window, entry[1] + 1)
        return True, 0
    return False, int(60 - (now % 60)) + 1


def _should_notify_rate(shop_id: str, user_id: str, now: float) -> bool:
    key = shop_id + "|" + user_id
    last = _RATE_NOTICE_TS.get(key, 0.0)
    if now - last < RATE_NOTICE_INTERVAL:
        return False
    _RATE_NOTICE_TS[key] = now
    return True


def _prune_rate_buckets(now: float) -> None:
    window = int(now // 60)
    for bucket in (_USER_HITS, _SHOP_HITS):
        stale = [k for k, v in bucket.items() if v[0] != window]
        for k in stale:
            bucket.pop(k, None)
    stale_notice = [k for k, ts in _RATE_NOTICE_TS.items() if now - ts > RATE_NOTICE_INTERVAL * 2]
    for k in stale_notice:
        _RATE_NOTICE_TS.pop(k, None)


PENDING_ALERT_TS = {}
ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", "").strip()
PENDING_ALERT_INTERVAL = int(os.getenv("PENDING_ALERT_INTERVAL", "3600"))

@app.get("/")
async def health_check():
    return {"status": "ok", "service": "AI Chatbot Template Running"}

async def _notify_admins_of_failure(config, reason, exc):
    if not config.get("admin_ids") or not config.get("line_token"):
        return
    text = (
        "\u26a0\ufe0f \u0e23\u0e30\u0e1a\u0e1a\u0e02\u0e31\u0e14\u0e02\u0e49\u0e2d\u0e07 [%s]\n"
        "\u0e2a\u0e32\u0e40\u0e2b\u0e15\u0e38: %s\n"
        "\u0e1b\u0e23\u0e30\u0e40\u0e20\u0e17: %s"
    ) % (config.get("shop_name", "-"), reason[:120], type(exc).__name__)
    try:
        line_config = Configuration(access_token=config["line_token"])
        async with AsyncApiClient(line_config) as api_client:
            api = AsyncMessagingApi(api_client)
            for admin_id in config["admin_ids"]:
                await api.push_message(PushMessageRequest(to=admin_id, messages=[TextMessage(text=text)]))
                PUSH_COUNTER[config["shop_id"]] = PUSH_COUNTER.get(config["shop_id"], 0) + 1
    except Exception as notify_exc:
        logger.error("[%s] admin failure notification failed: %r", config.get("shop_id", "-"), notify_exc)


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception):
    path = request.url.path
    logger.exception("unhandled error on %s", path)

    if not getattr(request.state, "line_verified", False):
        return JSONResponse(status_code=500, content={"status": "error"})

    shop_config = getattr(request.state, "shop_config", None)
    shop_id = shop_config.get("shop_id", "") if isinstance(shop_config, dict) else ""

    if shop_config and os.getenv("ALERT_ON_ERROR", "true").strip().lower() in ("true", "1", "yes", "on"):
        await _notify_admins_of_failure(shop_config, "webhook " + path, exc)

    return JSONResponse(
        status_code=200,
        content={"status": "handled", "reply_sent": False, "shop_id": shop_id},
    )


async def _maybe_alert_pending(config, error_text: str) -> None:
    """Warn admins that bookings are stuck in DB, at most once per interval per shop."""
    shop_id = config["shop_id"]
    now = time.time()
    last = PENDING_ALERT_TS.get(shop_id, 0)
    if now - last < PENDING_ALERT_INTERVAL:
        logger.info("[%s] pending alert suppressed (interval)", shop_id)
        return

    try:
        count = await asyncio.to_thread(db.pending_count, shop_id)
    except Exception as exc:
        logger.error("[%s] cannot read pending count: %r", shop_id, exc)
        return

    if count <= 0:
        return
    if not config.get("admin_ids") or not config.get("line_token"):
        return

    text = (
        "\u26a0\ufe0f \u0e21\u0e35\u0e04\u0e34\u0e27\u0e04\u0e49\u0e32\u0e07\u0e2a\u0e48\u0e07\u0e40\u0e02\u0e49\u0e32 Google Sheets \u0e44\u0e21\u0e48\u0e2a\u0e33\u0e40\u0e23\u0e47\u0e08 %d \u0e23\u0e32\u0e22\u0e01\u0e32\u0e23 [%s]\n"
        "\u0e25\u0e48\u0e32\u0e2a\u0e38\u0e14: %s\n"
        "\u0e04\u0e34\u0e27\u0e22\u0e31\u0e07\u0e1b\u0e25\u0e2d\u0e14\u0e20\u0e31\u0e22 \u0e40\u0e1b\u0e34\u0e14 /health/%s \u0e40\u0e1e\u0e37\u0e48\u0e2d\u0e14\u0e39\u0e23\u0e32\u0e22\u0e25\u0e30\u0e40\u0e2d\u0e35\u0e22\u0e14"
    ) % (count, config.get("shop_name", "-"), (error_text or "-")[:100], shop_id)

    try:
        line_config = Configuration(access_token=config["line_token"])
        async with AsyncApiClient(line_config) as api_client:
            api = AsyncMessagingApi(api_client)
            for admin_id in config["admin_ids"]:
                await api.push_message(PushMessageRequest(to=admin_id, messages=[TextMessage(text=text)]))
                PUSH_COUNTER[shop_id] = PUSH_COUNTER.get(shop_id, 0) + 1
        PENDING_ALERT_TS[shop_id] = now
        logger.warning("[%s] pending alert sent: %d bookings", shop_id, count)
    except Exception as exc:
        logger.error("[%s] pending alert failed: %r", shop_id, exc)


def _expected_admin_keys(shop_id: str = "") -> list[str]:
    keys = []
    if ADMIN_API_KEY:
        keys.append(ADMIN_API_KEY)
    if shop_id:
        per_shop, _ = shop_setting(shop_id, "ADMIN_API_KEY")
        if per_shop and per_shop not in keys:
            keys.append(per_shop)
    return keys


def _has_admin_access(request: Request, shop_id: str = "") -> bool:
    expected = _expected_admin_keys(shop_id)
    if not expected:
        return False
    provided = request.headers.get("X-Admin-Key", "")
    return any(secrets.compare_digest(provided, key) for key in expected)


def _require_admin_key(request: Request, shop_id: str = "") -> None:
    """Reject admin calls unless ADMIN_API_KEY or <SHOP>_ADMIN_API_KEY matches. Fails closed."""
    expected = _expected_admin_keys(shop_id)
    if not expected:
        logger.warning("admin endpoint called but ADMIN_API_KEY is not set")
        raise HTTPException(status_code=403, detail="admin endpoints disabled: set ADMIN_API_KEY")
    provided = request.headers.get("X-Admin-Key", "")
    if not any(secrets.compare_digest(provided, key) for key in expected):
        logger.warning("admin endpoint rejected: bad key from %s", request.client.host if request.client else "?")
        raise HTTPException(status_code=401, detail="invalid admin key")


@app.post("/admin/{shop_id}/resync")
async def resync_pending(shop_id: str, request: Request, limit: int = 20):
    _require_admin_key(request, shop_id)
    try:
        shop_config = get_shop_config(shop_id)
    except HTTPException as exc:
        raise exc

    try:
        rows = await asyncio.to_thread(db.list_pending, shop_id.lower(), limit)
    except Exception as exc:
        logger.error("[%s] resync: cannot read pending %r", shop_id, exc)
        return JSONResponse(status_code=500, content={"error": "db unavailable"})

    synced = 0
    failed = 0
    details = []
    for row in rows:
        uid = row["booking_uid"]
        try:
            ok = await asyncio.wait_for(
                asyncio.to_thread(
                    save_booking_to_sheets,
                    apps_script_url=shop_config.get("apps_script_url", ""),
                    customer_name=row["customer_name"],
                    phone=row["phone"],
                    service_name=row["service_name"],
                    booking_date=row["booking_date"],
                    booking_time=row["booking_time"],
                    note=row["note"],
                    user_id=row["user_id"],
                    shop_id=row["shop_id"],
                    shop_name=shop_config.get("shop_name", ""),
                    booking_uid=row["booking_uid"],
                ),
                timeout=BOOKING_SAVE_TIMEOUT,
            )
        except Exception as exc:
            ok = False
            details.append({"uid": uid[:8], "error": type(exc).__name__})

        if ok:
            await asyncio.to_thread(db.mark_synced, uid)
            synced += 1
        else:
            await asyncio.to_thread(db.mark_failed, uid, "resync failed")
            failed += 1
            if len(details) < 5:
                details.append({"uid": uid[:8], "error": "save returned false"})

    remaining = await asyncio.to_thread(db.pending_count, shop_id.lower())
    logger.info("[%s] resync done: %d synced, %d failed", shop_id, synced, failed)
    return {
        "shop_id": shop_id.lower(),
        "attempted": len(rows),
        "synced": synced,
        "failed": failed,
        "remaining": remaining,
        "details": details,
    }


CSV_BOOKING_FIELDS = (
    "booking_date",
    "booking_time",
    "customer_name",
    "phone",
    "service_name",
    "status",
    "note",
)


def _safe_csv_cell(value) -> str:
    text = "" if value is None else str(value)
    if not text:
        return text
    if text[0] in ("=", "+", "@", "\t", "\r") or (text[0] == "-" and len(text) > 1):
        return "'" + text
    return text


@app.get("/admin/{shop_id}/bookings")
async def admin_bookings(
    shop_id: str,
    request: Request,
    include_cancelled: bool = False,
    limit: int = 200,
):
    _require_admin_key(request, shop_id)
    rows = await asyncio.to_thread(
        db.list_bookings, shop_id, include_cancelled, limit
    )
    return {"shop_id": shop_id.lower(), "count": len(rows), "bookings": rows}


@app.get("/admin/{shop_id}/bookings.csv")
async def admin_bookings_csv(
    shop_id: str,
    request: Request,
    include_cancelled: bool = False,
    limit: int = 200,
):
    _require_admin_key(request, shop_id)
    rows = await asyncio.to_thread(
        db.list_bookings, shop_id, include_cancelled, limit
    )
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=CSV_BOOKING_FIELDS, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow({name: _safe_csv_cell(row.get(name, "")) for name in CSV_BOOKING_FIELDS})
    return Response(
        content="\ufeff" + buffer.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="%s-bookings.csv"' % shop_id.lower()
        },
    )


@app.post("/admin/{shop_id}/purge")
async def admin_purge(shop_id: str, request: Request, confirm: str | None = None):
    """Dry run unless confirm equals shop_id. Works for a shop whose LINE env is gone."""
    _require_admin_key(request, shop_id)
    if confirm is not None and confirm != shop_id:
        logger.warning("purge rejected: confirm does not match shop_id=%r", shop_id[:64])
        raise HTTPException(status_code=400, detail="confirm must equal shop_id")
    dry_run = confirm is None
    try:
        counts = await asyncio.to_thread(db.purge_shop, shop_id, dry_run)
    except ValueError:
        logger.warning("purge rejected: invalid shop_id=%r", shop_id[:64])
        raise HTTPException(status_code=400, detail="invalid shop_id")
    except Exception as exc:
        logger.error("purge failed shop_id=%r dry_run=%s error=%r", shop_id[:64], dry_run, exc)
        return JSONResponse(status_code=500, content={"error": "purge failed, nothing deleted"})
    result = {"shop_id": shop_id.lower(), "dry_run": dry_run}
    if "vacuum" in counts:
        result["vacuum"] = counts.pop("vacuum")
    result["counts"] = counts
    return result


def _setting_source(shop_id: str, name: str, is_valid) -> str:
    """Where an effective setting comes from: shop, global, or the code default."""
    per_shop, global_value = shop_setting(shop_id, name)
    if per_shop and is_valid(per_shop):
        return "shop"
    if global_value and is_valid(global_value):
        return "global"
    return "default"


def _effective_settings(shop_id: str) -> dict:
    """The seven TASK_003 settings exactly as the bot will use them for this shop.

    The medical guard message is reported as a length only: /health is public
    and must never print the customer-facing text that was configured for it.
    """

    def guard_mode_ok(raw):
        return raw.strip().lower() in ai_agent.GUARD_MODES

    def positive_int(raw):
        try:
            return int(raw) > 0
        except (TypeError, ValueError):
            return False

    def non_negative_int(raw):
        try:
            return int(raw) >= 0
        except (TypeError, ValueError):
            return False

    def text_set(raw):
        return bool(raw)

    def entry(name, value, is_valid):
        return {"value": value, "source": _setting_source(shop_id, name, is_valid)}

    settings = {
        "price_guard_mode": entry(
            "PRICE_GUARD_MODE",
            ai_agent._guard_mode("PRICE_GUARD_MODE", "warn", shop_id),
            guard_mode_ok,
        ),
        "medical_guard_mode": entry(
            "MEDICAL_GUARD_MODE",
            ai_agent._guard_mode("MEDICAL_GUARD_MODE", "block", shop_id),
            guard_mode_ok,
        ),
        "booking_claim_guard_mode": entry(
            "BOOKING_CLAIM_GUARD_MODE",
            ai_agent._guard_mode("BOOKING_CLAIM_GUARD_MODE", "block", shop_id),
            guard_mode_ok,
        ),
        "medical_guard_message": {
            "chars": len(ai_agent._medical_guard_message(shop_id)),
            "source": _setting_source(shop_id, "MEDICAL_GUARD_MESSAGE", text_set),
        },
        "knowledge_cache_ttl": entry(
            "KNOWLEDGE_CACHE_TTL",
            ai_agent._knowledge_cache_ttl(shop_id),
            non_negative_int,
        ),
        "shop_capacity": entry(
            "SHOP_CAPACITY",
            db._shop_capacity(shop_id),
            positive_int,
        ),
    }
    try:
        with db._connect() as conn:
            minutes = db._service_minutes(conn, shop_id, "")
    except Exception:
        minutes = -1
    settings["default_service_minutes"] = entry(
        "DEFAULT_SERVICE_MINUTES", minutes, positive_int
    )
    return settings


@app.get("/health/{shop_id}")
async def shop_health(shop_id: str, ping: bool = False, request: Request = None):
    if request is not None and not _has_admin_access(request, shop_id):
        return {"status": "ok", "shop_id": shop_id.lower()}

    info = inspect_shop_env(shop_id)
    try:
        pending_sync = await asyncio.to_thread(db.pending_count, shop_id)
    except Exception:
        pending_sync = -1
    try:
        shadow_on = 1 if ai_agent._shadow_commits_enabled() else 0
        shadow_ok = int(ai_agent._SHADOW_COMMITS_COUNTER.get("ok", 0))
        shadow_err = int(ai_agent._SHADOW_COMMITS_COUNTER.get("error", 0))
    except Exception:
        shadow_on, shadow_ok, shadow_err = -1, -1, -1
    try:
        commits_total = await asyncio.to_thread(db.commit_count)
    except Exception:
        commits_total = -1
    result = {
        "shop_id": shop_id.lower(),
        "env_prefix": info["prefix"],
        "env_prefixes_found": info["raw_prefixes"],
        "fields": info["fields"],
        "env_sources": info.get("sources", {}),
        "warnings": list(info["warnings"]),
        "push_sent": PUSH_COUNTER.get(shop_id.lower(), 0),
        "pending_sync": pending_sync,
        "shadow_commits_enabled": shadow_on,
        "shadow_commits_ok": shadow_ok,
        "shadow_commits_error": shadow_err,
        "commits_total": commits_total,
        "admin_auth": "enabled" if _expected_admin_keys(shop_id) else "disabled",
        "configured": False,
    }
    result["settings"] = await asyncio.to_thread(_effective_settings, shop_id)

    shop_config = None
    try:
        shop_config = get_shop_config(shop_id)
    except HTTPException as exc:
        result["error"] = exc.detail
    except Exception as exc:
        result["error"] = type(exc).__name__

    if shop_config:
        result["configured"] = True
        result["shop_name"] = shop_config["shop_name"]
        result["enable_sheets"] = shop_config["enable_sheets"]
        result["enable_booking"] = shop_config["enable_booking"]
        result["admin_count"] = len(shop_config["admin_ids"])
        result["providers"] = {
            "openai": "SET" if shop_config["openai_api_key"] else "MISSING",
            "groq": "SET" if shop_config["groq_api_key"] else "MISSING",
            "gemini": "SET" if shop_config["ai_api_key"] else "MISSING",
        }
        if not any(v == "SET" for v in result["providers"].values()):
            result["warnings"].append("no AI provider key set; replies will fail")

        if ping and shop_config["apps_script_url"]:
            from sheets_service import get_shop_knowledge

            started = time.time()
            try:
                text = await asyncio.wait_for(
                    get_shop_knowledge(shop_id.lower(), shop_config["apps_script_url"], raise_on_error=True),
                    timeout=8.0,
                )
                result["sheets_ping"] = {
                    "ok": bool(text),
                    "chars": len(text),
                    "ms": int((time.time() - started) * 1000),
                }
                if not text:
                    result["warnings"].append("Apps Script reachable but returned empty knowledge")
            except Exception as exc:
                detail = str(exc).strip() or repr(exc)
                result["sheets_ping"] = {
                    "ok": False,
                    "error": type(exc).__name__,
                    "detail": detail[:200],
                    "ms": int((time.time() - started) * 1000),
                }
                result["warnings"].append("Apps Script unreachable: " + type(exc).__name__)
        elif ping:
            result["warnings"].append("ping requested but APPS_SCRIPT_URL is not set")

    return result


async def log_shops_on_startup():
    shops = discover_shop_ids()
    logger.info("=" * 64)
    logger.info("shop prefixes detected: %d" % len(shops))
    for prefix in sorted(shops):
        info = inspect_shop_env(prefix)
        token_ok = info["fields"]["LINE_CHANNEL_ACCESS_TOKEN"] != "MISSING" or info["fields"]["LINE_TOKEN"] != "MISSING"
        log_fn = logger.info if token_ok else logger.warning
        log_fn("  %-18s %-10s %d env vars" % (prefix, "OK" if token_ok else "INCOMPLETE", len(shops[prefix])))
        for warning in info["warnings"]:
            logger.warning("      warning: %s" % warning)
    if not shops:
        logger.info("  none. add <SHOP>_LINE_CHANNEL_ACCESS_TOKEN and <SHOP>_LINE_CHANNEL_SECRET")

    import os as _os

    reserved = [k for k in ("DEFAULT", "GLOBAL") if any(v.startswith(k + "_") for v in _os.environ)]
    if reserved:
        logger.info("  reserved prefixes present: %s (callable via /bot/<name>/webhook)", ", ".join(reserved))
    logger.info("=" * 64)

    try:
        _shadow_on = 1 if ai_agent._shadow_commits_enabled() else 0
    except Exception as exc:
        _shadow_on = -1
        logger.error("shadow flag read failed: %r", exc)
    logger.info("shadow commits enabled=%s (env SHADOW_COMMITS)", _shadow_on)
    try:
        logger.info("appointment_commits rows: %d", await asyncio.to_thread(db.commit_count))
    except Exception as exc:
        logger.error("commit count failed: %r", exc)

    try:
        removed = await asyncio.to_thread(db.prune_state)
        logger.info("state pruned: %d stale rows", removed)
    except Exception as exc:
        logger.error("state prune failed: %r", exc)


# (ป้าย, ข้อความที่ส่งเข้าแชตเมื่อกด) — ป้ายยาวไม่เกิน 20 ตัวอักษร
# ปุ่มยกเลิกต้องส่ง "ยืนยัน": "ยืนยันยกเลิก" มีคำว่า "ยกเลิก" ซึ่งอยู่ใน _DENY_WORDS
# ทำให้ _looks_like_confirm เป็น False และคิวจะไม่ถูกยกเลิก
_CONFIRM_BUTTONS = {
    "booking": (("✅ ยืนยันจอง", "ยืนยัน"), ("✏️ แก้ไข", "ขอแก้ไข")),
    "cancel": (("✅ ยืนยันยกเลิก", "ยืนยัน"), ("↩️ ไม่ยกเลิก", "ไม่ยกเลิก")),
}


def _buttons_for(reply_text: str):
    """QuickReply for a confirm or cancel choice prompt, or None for any other reply."""
    kind = confirm_buttons(reply_text)
    if kind == "cancel_choice":
        # One button per listed booking, then the same decline button as "cancel".
        spec = cancel_choice_buttons(reply_text) + (_CONFIRM_BUTTONS["cancel"][1],)
    else:
        spec = _CONFIRM_BUTTONS.get(kind)
    if not spec:
        return None
    return QuickReply(
        items=[
            QuickReplyItem(action=MessageAction(label=label, text=sent_text))
            for label, sent_text in spec
        ]
    )


async def _reply_or_push(
    line_bot_api, shop_id: str, user_id: str, reply_token: str, text: str, quick_reply=None
) -> None:
    clean_text = (text or "").strip()
    if not clean_text:
        return
    if reply_token:
        try:
            await line_bot_api.reply_message(
                ReplyMessageRequest(
                    reply_token=reply_token,
                    messages=[TextMessage(text=clean_text, quick_reply=quick_reply)],
                )
            )
            return
        except Exception as reply_exc:
            logger.warning("[%s] reply_message failed, falling back to push: %r", shop_id, reply_exc)
    if user_id:
        await line_bot_api.push_message(
            PushMessageRequest(
                to=user_id, messages=[TextMessage(text=clean_text, quick_reply=quick_reply)]
            )
        )
        PUSH_COUNTER[shop_id] = PUSH_COUNTER.get(shop_id, 0) + 1


async def _send_quick_reply(config: dict, user_id: str, reply_token: str, text: str) -> None:
    line_config = Configuration(access_token=config["line_token"])
    try:
        async with AsyncApiClient(line_config) as api_client:
            line_bot_api = AsyncMessagingApi(api_client)
            await _reply_or_push(line_bot_api, config["shop_id"], user_id, reply_token, text)
    except Exception as exc:
        logger.warning("[%s] quick reply failed: %r", config["shop_id"], exc)


async def _process_non_text_event(config: dict, user_id: str, reply_token: str, message) -> None:
    shop_id = config["shop_id"]
    is_media = isinstance(message, ImageMessageContent) or type(message).__name__ in (
        "ImageMessageContent",
        "VideoMessageContent",
        "AudioMessageContent",
        "FileMessageContent",
    )
    line_config = Configuration(access_token=config["line_token"])
    try:
        async with AsyncApiClient(line_config) as api_client:
            line_bot_api = AsyncMessagingApi(api_client)
            if is_media:
                reply_text = (
                    "ได้รับไฟล์/รูปภาพเรียบร้อยแล้วค่ะ 🙏\n"
                    "แอดมินกำลังตรวจสอบและจะรีบตอบกลับให้นะคะ หรือพิมพ์รายละเอียดที่ต้องการให้ช่วยเพิ่มเติมได้เลยค่ะ"
                )
                await _reply_or_push(line_bot_api, shop_id, user_id, reply_token, reply_text)
                if config.get("admin_ids"):
                    alert = (
                        f"🖼️ [{config['shop_name']}] ลูกค้าส่งรูป/ไฟล์เข้ามาในแชต\n"
                        f"ลูกค้า: {user_id}\n"
                        "กรุณาเข้าตรวจสอบใน LINE OA ครับ"
                    )
                    for admin_id in config["admin_ids"]:
                        try:
                            await line_bot_api.push_message(
                                PushMessageRequest(to=admin_id, messages=[TextMessage(text=alert)])
                            )
                            PUSH_COUNTER[shop_id] = PUSH_COUNTER.get(shop_id, 0) + 1
                        except Exception as exc:
                            logger.warning("[%s] non-text admin push failed: %r", shop_id, exc)
            else:
                reply_text = "สวัสดีค่ะ 🙏 หากต้องการสอบถามข้อมูลหรือจองคิว รบกวนพิมพ์เป็นข้อความได้เลยนะคะ"
                await _reply_or_push(line_bot_api, shop_id, user_id, reply_token, reply_text)
    except Exception as exc:
        logger.warning("[%s] non-text event failed: %r", shop_id, exc)


async def _handle_admin_text(config: dict, user_id: str, user_text: str, reply_token: str) -> bool:
    """True when admin mode took the message, so it must not reach the customer AI."""
    reply = await admin_mode.handle(config, user_id, user_text)
    if reply is None:
        return False
    shop_id = config["shop_id"]
    buttons = None
    if reply.buttons:
        buttons = QuickReply(
            items=[QuickReplyItem(action=MessageAction(label=text, text=text)) for text in admin_mode.BUTTONS]
        )
    try:
        async with AsyncApiClient(Configuration(access_token=config["line_token"])) as api_client:
            await _reply_or_push(
                AsyncMessagingApi(api_client), shop_id, user_id, reply_token, reply.text, quick_reply=buttons
            )
    except Exception as exc:
        logger.error("[%s] admin reply delivery failed: %s", shop_id, type(exc).__name__)
    return True


async def _process_user_text(config: dict, user_id: str, user_text: str, reply_token: str) -> None:
    shop_id = config["shop_id"]
    lock = _get_user_lock(shop_id, user_id)
    async with lock:
        if await _handle_admin_text(config, user_id, user_text, reply_token):
            return
        line_config = Configuration(access_token=config["line_token"])
        try:
            reply_text, booking_alert, handover_alert = await ask_shop_ai(config, user_id, user_text)
        except Exception as exc:
            logger.exception("[%s] background ask_shop_ai failed", shop_id)
            try:
                async with AsyncApiClient(line_config) as api_client:
                    await _reply_or_push(AsyncMessagingApi(api_client), shop_id, user_id, reply_token, SYSTEM_ERROR_REPLY)
            except Exception as send_exc:
                logger.error("[%s] failed sending error reply: %r", shop_id, send_exc)
            if os.getenv("ALERT_ON_ERROR", "true").strip().lower() in ("true", "1", "yes", "on"):
                await _notify_admins_of_failure(config, "background ask_shop_ai", exc)
            return

        try:
            async with AsyncApiClient(line_config) as api_client:
                line_bot_api = AsyncMessagingApi(api_client)
                # ส่ง quick_reply เฉพาะเมื่อมีปุ่ม — คำตอบอื่นเรียกเหมือนเดิมทุกประการ
                buttons = _buttons_for(reply_text)
                if buttons is not None:
                    await _reply_or_push(
                        line_bot_api, shop_id, user_id, reply_token, reply_text, quick_reply=buttons
                    )
                else:
                    await _reply_or_push(line_bot_api, shop_id, user_id, reply_token, reply_text)

                if booking_alert and config["admin_ids"]:
                    if isinstance(booking_alert, tuple):
                        alert_msg, pending_error = booking_alert
                    else:
                        alert_msg, pending_error = booking_alert, None
                    for admin_id in config["admin_ids"]:
                        try:
                            await line_bot_api.push_message(
                                PushMessageRequest(to=admin_id, messages=[TextMessage(text=alert_msg)])
                            )
                            PUSH_COUNTER[shop_id] = PUSH_COUNTER.get(shop_id, 0) + 1
                        except Exception as e:
                            logger.warning(f"Push booking alert failed: {e}")
                    if pending_error:
                        await _maybe_alert_pending(config, pending_error)

                if handover_alert and config["admin_ids"]:
                    handover_msg = (
                        f"🙋‍♂️ [{config['shop_name']}] ลูกค้าขอติดต่อเจ้าหน้าที่\n"
                        f"ข้อความล่าสุด: \"{user_text}\"\n"
                        f"กรุณาเข้าตอบแชตลูกค้าใน LINE OA ครับ"
                    )
                    _alert_detail = str(handover_alert or "").strip()
                    if _alert_detail:
                        handover_msg = handover_msg + "\n\n" + _alert_detail
                    for admin_id in config["admin_ids"]:
                        try:
                            await line_bot_api.push_message(
                                PushMessageRequest(to=admin_id, messages=[TextMessage(text=handover_msg)])
                            )
                            PUSH_COUNTER[shop_id] = PUSH_COUNTER.get(shop_id, 0) + 1
                        except Exception as e:
                            logger.warning(f"Push handover alert failed: {e}")
        except Exception as exc:
            logger.exception("[%s] background LINE delivery failed", shop_id)


async def _flush_coalesce_buffer(key: tuple[str, str], delay: float) -> None:
    if delay > 0:
        await asyncio.sleep(delay)
    buf = _COALESCE_BUFFERS.pop(key, None)
    if not buf:
        return
    combined_text = "\n".join(buf["texts"]).strip()
    await _process_user_text(buf["config"], key[1], combined_text, buf["reply_token"])


def _enqueue_user_message(config: dict, user_id: str, user_text: str, reply_token: str) -> None:
    key = (config["shop_id"], user_id)
    delay = max(0.0, MESSAGE_COALESCE_SEC)
    if delay <= 0:
        _track_task(_process_user_text(config, user_id, user_text, reply_token))
        return
    buf = _COALESCE_BUFFERS.get(key)
    if buf is None:
        buf = {"config": config, "texts": [user_text], "reply_token": reply_token}
        _COALESCE_BUFFERS[key] = buf
        _track_task(_flush_coalesce_buffer(key, delay))
    else:
        buf["texts"].append(user_text)
        if reply_token:
            buf["reply_token"] = reply_token


@app.post("/bot/{shop_id}/webhook")
async def line_webhook(shop_id: str, request: Request):
    config = get_shop_config(shop_id)
    signature = request.headers.get("X-Line-Signature", "")
    body = await request.body()
    try:
        body_text = body.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="Invalid UTF-8 payload")

    parser = WebhookParser(config["line_secret"])
    try:
        events = parser.parse(body_text, signature)
    except InvalidSignatureError:
        raise HTTPException(status_code=400, detail="Invalid signature")

    request.state.line_verified = True
    request.state.shop_config = config

    for event in events:
        if not isinstance(event, MessageEvent):
            continue

        source_type = getattr(event.source, "type", "")
        user_id = getattr(event.source, "user_id", None)
        if source_type != "user" or not user_id:
            logger.info("[%s] ignored non-1on1 or anonymous source type=%s", config["shop_id"], source_type)
            continue

        event_id = getattr(event, "webhook_event_id", None) or getattr(event.message, "id", None)
        if event_id:
            claimed = await asyncio.to_thread(db.claim_webhook_event, config["shop_id"], str(event_id))
            if not claimed:
                logger.info("[%s] duplicate webhook event skipped", config["shop_id"])
                continue

        if not isinstance(event.message, TextMessageContent):
            _track_task(_process_non_text_event(config, user_id, event.reply_token, event.message))
            continue

        user_text = (event.message.text or "").strip()
        if not user_text:
            continue

        if user_text.lower() == "/myid":
            _track_task(
                _send_quick_reply(
                    config,
                    user_id,
                    event.reply_token,
                    f"รหัสรับการแจ้งเตือน (User ID) ของคุณคือ:\n{user_id}\n\n(คัดลอกรหัสนี้ส่งให้ผู้ดูแลระบบเพื่อเปิดรับการแจ้งเตือนได้เลยครับ)",
                )
            )
            continue

        if user_text in ("/refresh", "/reload") and user_id in config["admin_ids"]:
            cleared = clear_knowledge_cache(config["shop_id"])
            _track_task(
                _send_quick_reply(
                    config,
                    user_id,
                    event.reply_token,
                    f"🔄 ล้างแคชข้อมูลร้านแล้ว {cleared} รายการ\nข้อความถัดไปจะดึงข้อมูลใหม่จาก Google Sheets ครับ",
                )
            )
            continue

        now_ts = time.time()
        _prune_rate_buckets(now_ts)
        allowed_user, _ = _rate_allow(_USER_HITS, f"{config['shop_id']}|{user_id}", RATE_USER_PER_MIN, now_ts)
        allowed_shop, _ = _rate_allow(_SHOP_HITS, config["shop_id"], RATE_SHOP_PER_MIN, now_ts)
        if not allowed_user or not allowed_shop:
            logger.warning(
                "[%s] rate limited user=%s user_ok=%s shop_ok=%s",
                config["shop_id"], user_id[:8], allowed_user, allowed_shop,
            )
            if _should_notify_rate(config["shop_id"], user_id, now_ts):
                _track_task(_send_quick_reply(config, user_id, event.reply_token, _MSG_RATE_LIMITED))
            continue

        _enqueue_user_message(config, user_id, user_text, event.reply_token)

    return "OK"
