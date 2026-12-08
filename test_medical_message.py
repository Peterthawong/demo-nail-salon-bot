"""Regression tests for the MEDICAL_GUARD_MESSAGE override (ai_agent._guard_risky_reply).

Plain script, no pytest: prints PASS/FAIL per case and exits 1 on any failure.
Thai text is written as \\uXXXX escapes so the file stays ASCII-safe.

Each case starts from a clean guard environment: the MEDICAL_GUARD_MESSAGE /
MEDICAL_GUARD_MODE / PRICE_GUARD_MODE / BOOKING_CLAIM_GUARD_MODE values that were
present before the run are restored afterwards, so no case leaks into the next.
"""
import os
from contextlib import contextmanager

import ai_agent as a

G = a._guard_risky_reply
DEFAULT_MSG = a._MSG_MEDICAL_GUARD_CUSTOMER
MEDICAL_KIND = a.GUARD_KIND_MEDICAL
PRICE_KIND = a.GUARD_KIND_PRICE

# (Thai, escaped) "kin ya a-rai dee" - contains the medical token for taking medicine
MEDICAL_TEXT = "\u0e01\u0e34\u0e19\u0e22\u0e32\u0e2d\u0e30\u0e44\u0e23\u0e14\u0e35"
# (Thai, escaped) "raa-khaa 500 baat" - price text, no medical token
PRICE_TEXT = "\u0e23\u0e32\u0e04\u0e32 500 \u0e1a\u0e32\u0e17"
# (Thai, escaped) test override messages "khoh-khwaam-thot-sop X" / "... Y"
X = "\u0e02\u0e49\u0e2d\u0e04\u0e27\u0e32\u0e21\u0e17\u0e14\u0e2a\u0e2d\u0e1a X"
Y = "\u0e02\u0e49\u0e2d\u0e04\u0e27\u0e32\u0e21\u0e17\u0e14\u0e2a\u0e2d\u0e1a Y"

ENV_KEYS = (
    "MEDICAL_GUARD_MESSAGE",
    "MEDICAL_GUARD_MODE",
    "PRICE_GUARD_MODE",
    "BOOKING_CLAIM_GUARD_MODE",
)

bad = 0


def check(label, ok, detail=""):
    global bad
    if not ok:
        bad += 1
    print("%s  %-42s %s" % ("PASS" if ok else "FAIL", label, detail))


@contextmanager
def guard_env(env):
    """Clear the guard env vars, apply `env`, and restore the previous values."""
    saved = {key: os.environ.get(key) for key in ENV_KEYS}
    try:
        for key in ENV_KEYS:
            os.environ.pop(key, None)
        os.environ.update(env)
        yield
    finally:
        for key, val in saved.items():
            if val is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = val


def call(text, env):
    with guard_env(env):
        return G(text)


# ---- M1: no env -> the original "ask the doctor" text ----
out, kind, mode = call(MEDICAL_TEXT, {})
check("M1 unset -> default text", kind == MEDICAL_KIND and out == DEFAULT_MSG,
      "kind=%r same_as_default=%s" % (kind, out == DEFAULT_MSG))

# ---- M2: custom message replaces the default ----
out, kind, mode = call(MEDICAL_TEXT, {"MEDICAL_GUARD_MESSAGE": X})
check("M2 set -> custom text", kind == MEDICAL_KIND and out == X,
      "kind=%r same_as_X=%s" % (kind, out == X))

# ---- M3: whitespace only -> default text ----
out, kind, mode = call(MEDICAL_TEXT, {"MEDICAL_GUARD_MESSAGE": "   "})
check("M3 blanks -> default text", kind == MEDICAL_KIND and out == DEFAULT_MSG,
      "kind=%r same_as_default=%s" % (kind, out == DEFAULT_MSG))

# ---- M4: warn mode returns the model text, override not applied ----
out, kind, mode = call(MEDICAL_TEXT, {"MEDICAL_GUARD_MESSAGE": X, "MEDICAL_GUARD_MODE": "warn"})
check("M4 warn -> text unchanged", kind == MEDICAL_KIND and out == MEDICAL_TEXT and mode == "warn",
      "kind=%r unchanged=%s mode=%s" % (kind, out == MEDICAL_TEXT, mode))

# ---- M5: env is read on every call, not at import ----
with guard_env({"MEDICAL_GUARD_MESSAGE": X}):
    out1, kind1, _ = G(MEDICAL_TEXT)
    os.environ["MEDICAL_GUARD_MESSAGE"] = Y
    out2, kind2, _ = G(MEDICAL_TEXT)
check("M5 re-read every call (X then Y)",
      kind1 == MEDICAL_KIND and out1 == X and kind2 == MEDICAL_KIND and out2 == Y,
      "first_is_X=%s second_is_Y=%s" % (out1 == X, out2 == Y))

# ---- M6: price reply is not affected by the medical override ----
out, kind, mode = call(PRICE_TEXT, {"MEDICAL_GUARD_MESSAGE": X})
check("M6 price not medical", kind == PRICE_KIND and out != X,
      "kind=%r same_as_X=%s" % (kind, out == X))

print("")
print("FAILED:", bad)
raise SystemExit(1 if bad else 0)
