"""Live smoke test: เรียก Claude API จริงผ่าน `ai_agent._call_claude`

ไม่อยู่ในชุดทดสอบปกติ (ขึ้นต้นด้วย `smoke_` ไม่ใช่ `test_`) เพราะต้องใช้ API key จริง
รันด้วยมือ:

    $env:ANTHROPIC_API_KEY = Read-Host -Prompt "ANTHROPIC_API_KEY"
    python smoke_claude.py
    Remove-Item Env:\\ANTHROPIC_API_KEY

ใช้ timeout / effort / max_tokens / รุ่น ค่าเดียวกับเซิร์ฟเวอร์ (บทเรียน smoke_gemini: ใช้ค่าต่างจากเซิร์ฟเวอร์
แล้วไม่จับบั๊กที่ทำให้ล้มบน Render):
- timeout  = CLAUDE_TIMEOUT (ค่าเริ่มต้น 15 วินาที — โค้ดเดียวกับ ask_shop_ai)
- effort   = config._claude_effort("default")  (CLAUDE_EFFORT / DEFAULT_CLAUDE_EFFORT, ค่าเริ่มต้น low)
- รุ่น      = config._model_list("default", "CLAUDE_MODELS", ...) ตัวแรก
- max_tokens = คำนวณใน _call_claude เอง = max(AI_MAX_TOKENS, 2048)

ผลต่อกรณี:
- ไม่มี key → `SKIP: no key` exit 0
- ได้ข้อความ (ก) / แท็กร่างการจอง (ข) → `PASS` · ไม่ได้ → `FAIL` และ exit 1
- พิมพ์แค่ PASS/FAIL/SKIP + รุ่น + ค่าที่ใช้ + จำนวนตัวอักษร + ascii() 40 ตัวแรก (ห้ามพิมพ์คำตอบเต็ม · ไม่พิมพ์ key)

หมายเหตุ: system prompt ในสคริปต์นี้สั้นกว่าของเซิร์ฟเวอร์ จึงยังไม่พิสูจน์ว่า effort `low` เรียกเครื่องมือได้
สม่ำเสมอกับ prompt จริงที่ยาวกว่า — ต้องดู log `propose_booking tool call received` บน LINE จริง
"""

import asyncio
import logging
import os
import sys

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

PREVIEW_CHARS = 40
SHOP = "default"


def _timeout() -> float:
    try:
        return float(os.getenv("CLAUDE_TIMEOUT", "15"))
    except ValueError:
        return 15.0


def _report(label: str, ok: bool, model: str, settings: str, text) -> bool:
    if not text:
        print(f"FAIL {label} model={model} {settings} returned=None")
        return False
    status = "PASS" if ok else "FAIL"
    print(f"{status} {label} model={model} {settings} chars={len(text)} first{PREVIEW_CHARS}={ascii(text[:PREVIEW_CHARS])}")
    return ok


async def main() -> int:
    api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if not api_key:
        print("SKIP: no key")
        return 0

    # import หลังตรวจ key แล้ว เพื่อไม่ให้เปิด/สร้างไฟล์ฐานข้อมูลตอนที่ยังไม่ได้ทดสอบจริง
    import ai_agent
    import config

    models = config._model_list(SHOP, "CLAUDE_MODELS", ["claude-haiku-5-5"])
    effort = config._claude_effort(SHOP)
    timeout = _timeout()
    max_tokens = max(ai_agent._ai_max_tokens(), ai_agent.CLAUDE_MIN_MAX_TOKENS)
    model = models[0]
    settings = f"timeout={timeout:g}s effort={effort or 'not-sent'} max_tokens={max_tokens}"

    common = dict(
        api_key=api_key,
        models=[model],
        history=[],
        shop_id="smoke",
        timeout_sec=timeout,
        effort=effort,
    )
    all_ok = True

    # (ก) คำถามทั่วไป → ได้ข้อความ
    text = await ai_agent._call_claude(
        system_instruction="คุณเป็นผู้ช่วยของร้านทำเล็บ ตอบสั้น ๆ สุภาพ",
        user_message="ร้านเปิดกี่โมงคะ",
        enable_booking_tool=False,
        **common,
    )
    all_ok &= _report("general", bool(text), model, settings, text)

    # (ข) ข้อความจองข้อมูลครบ (สมมติ) + เปิดเครื่องมือ → ได้แท็กร่างการจอง
    system = (
        "คุณเป็นผู้ช่วยจองคิวของร้านทำเล็บ " + ai_agent._get_thai_now_text() + "\n"
        "เมื่อลูกค้าให้ข้อมูลครบทั้ง 5 อย่าง (ชื่อ เบอร์โทร บริการ วันที่ เวลา) "
        "ให้เรียกฟังก์ชัน propose_booking ทันที โดยไม่ต้องพิมพ์สรุปเอง"
    )
    text = await ai_agent._call_claude(
        system_instruction=system,
        user_message="จองคิวทำเล็บเจลค่ะ ชื่อ คุณทดสอบ ใจดี เบอร์ 0812345678 พรุ่งนี้ 10:30 ค่ะ",
        enable_booking_tool=True,
        **common,
    )
    all_ok &= _report("booking-tool", bool(text) and "[BOOKING_DRAFT:" in text, model, settings, text)

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
