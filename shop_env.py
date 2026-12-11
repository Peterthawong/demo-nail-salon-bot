"""Per-shop env lookup with the server-wide value as the fallback.

Reads os.environ only. Importing this module must never load .env: tests pop a
variable before importing db/ai_agent, and a .env load here would put it back,
making results depend on each machine's .env file.
"""

import os


def shop_setting(shop_id: str, name: str) -> tuple[str, str]:
    """Return (per_shop_raw, global_raw), both stripped; "" means not set.

    per_shop is f"{shop_id.strip().upper()}_{name}"; an empty shop_id skips the
    per-shop step entirely. global_raw is always the bare `name`, so
    DEFAULT_SERVICE_MINUTES stays the server-wide value even for the shop
    called "default" (the name only looks like a prefix).

    Neither value is validated here. Each caller knows its own rules (guard
    modes, int ranges, non-empty text) and must fall back from an invalid
    per-shop value to the global one, not to the code default.
    """
    prefix = (shop_id or "").strip().upper()
    per_shop = (os.getenv(f"{prefix}_{name}") or "").strip() if prefix else ""
    return per_shop, (os.getenv(name) or "").strip()
