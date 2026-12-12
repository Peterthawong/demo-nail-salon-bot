import os
import re
from dotenv import load_dotenv
from fastapi import HTTPException

from shop_env import shop_setting

load_dotenv()

_SHOP_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")


def _to_bool(val: str | None, default: bool = False) -> bool:
    if val is None:
        return default
    return val.strip().lower() in ("true", "1", "yes", "on")


def _first_env(*names: str) -> str:
    """Return first non-empty stripped env value; whitespace-only counts as empty."""
    for name in names:
        value = (os.getenv(name) or "").strip()
        if value:
            return value
    return ""


CLAUDE_EFFORT_VALUES = ("low", "medium", "high", "xhigh", "max")
CLAUDE_EFFORT_DEFAULT = "low"


def _model_list(shop_id: str, name: str, default: list) -> list:
    """Model names: per-shop value, then server-wide value, then the code default.

    Read on every call. A blank value counts as unset (falls back to the next
    level), as in shop_env.shop_setting.
    """
    for raw in shop_setting(shop_id, name):
        models = [m.strip() for m in raw.split(",") if m.strip()]
        if models:
            return models
    return list(default)


def _claude_effort(shop_id: str) -> str:
    """CLAUDE_EFFORT: shop -> global -> "low". A set but invalid value is not sent ("")."""
    seen_invalid = False
    for raw in shop_setting(shop_id, "CLAUDE_EFFORT"):
        value = raw.strip().lower()
        if value in CLAUDE_EFFORT_VALUES:
            return value
        if value:
            seen_invalid = True
    return "" if seen_invalid else CLAUDE_EFFORT_DEFAULT


RESERVED_SHOP_PREFIXES = ("DEFAULT", "GLOBAL")

SHOP_ENV_SUFFIXES = (
    "_LINE_CHANNEL_ACCESS_TOKEN",
    "_LINE_TOKEN",
    "_LINE_CHANNEL_SECRET",
    "_LINE_SECRET",
    "_SHOP_NAME",
    "_APPS_SCRIPT_URL",
    "_STATIC_KNOWLEDGE",
    "_ADMIN_IDS",
    "_OPENAI_API_KEY",
    "_GROQ_API_KEY",
    "_GEMINI_API_KEY",
    "_ENABLE_SHEETS",
    "_ENABLE_BOOKING",
)


def discover_shop_ids() -> dict:
    found = {}
    for key in os.environ:
        for suffix in SHOP_ENV_SUFFIXES:
            if key.endswith(suffix):
                prefix = key[: -len(suffix)]
                if prefix and prefix.upper() not in RESERVED_SHOP_PREFIXES:
                    found.setdefault(prefix, set()).add(suffix[1:])
                break
    return found


def inspect_shop_env(shop_id: str) -> dict:
    prefix = shop_id.strip().upper()
    raw_prefixes = sorted([p for p in discover_shop_ids() if p.upper() == prefix])

    fields = {}
    sources = {}
    for name in (
        "LINE_CHANNEL_ACCESS_TOKEN",
        "LINE_TOKEN",
        "LINE_CHANNEL_SECRET",
        "LINE_SECRET",
        "APPS_SCRIPT_URL",
        "STATIC_KNOWLEDGE",
        "ADMIN_IDS",
        "OPENAI_API_KEY",
        "GROQ_API_KEY",
        "GEMINI_API_KEY",
        "ANTHROPIC_API_KEY",
    ):
        candidates = [prefix, prefix.lower()] + [p for p in raw_prefixes if p not in (prefix, prefix.lower())]
        hit = ""
        for candidate in candidates:
            if _first_env(candidate + "_" + name):
                hit = candidate
                break
        fields[name] = "SET" if hit else "MISSING"
        if hit:
            sources[name] = hit

    warnings = []
    if not raw_prefixes:
        direct = any(
            _first_env(prefix + "_" + name)
            for name in (
                "LINE_CHANNEL_ACCESS_TOKEN",
                "LINE_TOKEN",
                "LINE_CHANNEL_SECRET",
                "LINE_SECRET",
                "APPS_SCRIPT_URL",
            )
        )
        if not direct:
            warnings.append("no env vars found for prefix " + prefix)
    for raw in raw_prefixes:
        if raw != raw.upper():
            warnings.append(
                "env prefix " + raw + " is not uppercase; on Linux it will not match /bot/" + shop_id.lower() + "/webhook"
            )
    if fields["LINE_CHANNEL_ACCESS_TOKEN"] == "MISSING" and fields["LINE_TOKEN"] == "MISSING":
        warnings.append("LINE token missing (shop will answer 404)")
    if fields["LINE_CHANNEL_SECRET"] == "MISSING" and fields["LINE_SECRET"] == "MISSING":
        warnings.append("LINE secret missing (shop will answer 404)")

    return {
        "prefix": prefix,
        "raw_prefixes": raw_prefixes,
        "fields": fields,
        "sources": sources,
        "warnings": warnings,
    }


def get_shop_config(shop_id: str) -> dict:
    clean_id = (shop_id or "").strip()
    if not _SHOP_ID_RE.match(clean_id):
        raise HTTPException(status_code=400, detail="Invalid shop_id")
    prefix = clean_id.upper()
    line_token = _first_env(f"{prefix}_LINE_CHANNEL_ACCESS_TOKEN", f"{prefix}_LINE_TOKEN")
    line_secret = _first_env(f"{prefix}_LINE_CHANNEL_SECRET", f"{prefix}_LINE_SECRET")

    if not line_token or not line_secret:
        raise HTTPException(status_code=404, detail=f"Shop '{shop_id}' not configured")

    # 1. ตัวหลัก: OpenAI GPT
    openai_api_key = _first_env(f"{prefix}_OPENAI_API_KEY", "OPENAI_API_KEY")
    openai_models = _model_list(clean_id, "OPENAI_MODELS", ["gpt-4o-mini"])

    # 2. สำรองด่านที่ 1: Groq
    groq_api_key = _first_env(f"{prefix}_GROQ_API_KEY", "GROQ_API_KEY")

    # 3. สำรองด่านที่ 2: Gemini
    ai_api_key = _first_env(f"{prefix}_GEMINI_API_KEY", "GLOBAL_GEMINI_API_KEY")
    models_list = _model_list(clean_id, "GEMINI_MODELS", ["gemini-3.5-flash-lite"])

    # 4. Groq models and Claude (TASK_007): per-shop -> server-wide -> default
    groq_models = _model_list(clean_id, "GROQ_MODELS", ["openai/gpt-oss-120b"])
    anthropic_api_key = _first_env(f"{prefix}_ANTHROPIC_API_KEY", "ANTHROPIC_API_KEY")
    claude_models = _model_list(clean_id, "CLAUDE_MODELS", ["claude-haiku-5-5"])

    return {
        "shop_id": shop_id.lower(),
        "shop_name": os.getenv(f"{prefix}_SHOP_NAME", shop_id),
        "line_token": line_token,
        "line_secret": line_secret,
        "openai_api_key": openai_api_key,
        "openai_models": openai_models,
        "groq_api_key": groq_api_key,
        "groq_models": groq_models,
        "anthropic_api_key": anthropic_api_key,
        "claude_models": claude_models,
        "claude_effort": _claude_effort(clean_id),
        "ai_api_key": ai_api_key,
        "models": models_list,
        "apps_script_url": _first_env(f"{prefix}_APPS_SCRIPT_URL"),
        "apps_script_secret": _first_env(f"{prefix}_APPS_SCRIPT_SECRET", "APPS_SCRIPT_SECRET"),
        "static_knowledge": os.getenv(f"{prefix}_STATIC_KNOWLEDGE", ""),
        "admin_ids": [uid.strip() for uid in os.getenv(f"{prefix}_ADMIN_IDS", "").split(",") if uid.strip()],
        "admin_api_key": _first_env(f"{prefix}_ADMIN_API_KEY"),

        # Feature Flags ตามแพ็กเกจ (4,900 / 7,900 / 11,900)
        "enable_sheets": _to_bool(os.getenv(f"{prefix}_ENABLE_SHEETS"), True),
        "enable_booking": _to_bool(os.getenv(f"{prefix}_ENABLE_BOOKING"), False),
    }