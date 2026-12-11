"""Live smoke test: เรียก Gemini จริงผ่าน `ai_agent._call_gemini_fallback`

ไม่อยู่ในชุดทดสอบปกติ (ขึ้นต้นด้วย `smoke_` ไม่ใช่ `test_`) เพราะต้องใช้ API key จริง
รันด้วยมือ:

    $env:GLOBAL_GEMINI_API_KEY = Read-Host -Prompt "GEMINI_API_KEY"
    python smoke_gemini.py
    Remove-Item Env:\\GLOBAL_GEMINI_API_KEY

- ไม่มี key → พิมพ์ `SKIP: no key` แล้ว exit 0 (รันในที่ไม่มี key ได้ ไม่ล้ม)
- ได้ข้อความกลับมา → พิมพ์ `PASS` + ความยาวคำตอบ แล้ว exit 0
- ได้ `None` → พิมพ์ `FAIL` แล้ว exit 1
- ไม่พิมพ์ key · ไม่พิมพ์คำตอบเต็ม (แสดง 40 ตัวอักษรแรกแบบ escape)
"""

import asyncio
import logging
import os
import sys
import time

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

# ต้องตรงกับค่าเริ่มต้นของ GEMINI_MODELS ใน config.get_shop_config (ใช้เมื่อไม่ได้ตั้ง env)
DEFAULT_MODEL = "gemini-3.5-flash-lite"
TIMEOUT_MS = 30000
PREVIEW_CHARS = 40


def _first_model() -> str:
    """คืนชื่อโมเดลตัวแรกจาก GEMINI_MODELS หรือค่าเริ่มต้นตาม .env.example"""
    for part in os.getenv("GEMINI_MODELS", "").split(","):
        name = part.strip()
        if name:
            return name
    return DEFAULT_MODEL


async def main() -> int:
    api_key = os.getenv("GLOBAL_GEMINI_API_KEY", "").strip()
    if not api_key:
        print("SKIP: no key")
        return 0

    model = _first_model()

    # import หลังตรวจ key แล้ว เพื่อไม่ให้เปิด/สร้างไฟล์ฐานข้อมูลตอนที่ยังไม่ได้ทดสอบจริง
    import ai_agent

    # config ต้องมีเฉพาะ key ที่ _call_gemini_fallback อ่านจริง (ai_api_key, models)
    config = {"ai_api_key": api_key, "models": [model]}

    text = await ai_agent._call_gemini_fallback(
        config=config,
        system_instruction="ตอบสั้นที่สุดเท่าที่ทำได้ตามที่ผู้ใช้สั่ง",
        history=[],
        user_message="ตอบคำว่า OK คำเดียว",
        shop_id="smoke",
        t0=time.time(),
        timeout_ms=TIMEOUT_MS,
    )

    if not text:
        print(f"FAIL model={model} returned=None")
        return 1

    preview = ascii(text[:PREVIEW_CHARS])
    print(f"PASS model={model} chars={len(text)} first{PREVIEW_CHARS}={preview}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
