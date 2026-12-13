"""Live smoke test: กฎยกเลิกใน prompt กับ Claude จริง (TASK_013)

ไม่อยู่ในชุดทดสอบปกติ (ขึ้นต้นด้วย `smoke_`) เพราะต้องใช้ API key จริง
Human Lead รันด้วยมือ:

    $env:ANTHROPIC_API_KEY = Read-Host -Prompt "ANTHROPIC_API_KEY"
    .\\.venv\\Scripts\\python.exe smoke_cancel_prompt.py
    Remove-Item Env:\\ANTHROPIC_API_KEY

เรียก `ask_shop_ai` ตรง ๆ จึงได้ system instruction จริงของเซิร์ฟเวอร์ · รุ่น / effort / timeout อ่านแบบเดียวกับเซิร์ฟเวอร์
ครอบ `_call_claude` เพื่อดูคำตอบดิบว่ามีแท็ก [CANCEL_BOOKING] หรือไม่ (ดูที่แท็ก ไม่ใช่ผลหลังตัวกันในโค้ด)
ใช้ DB ชั่วคราว · BOOKING_SINK=db · ปิดชีต · ข้อมูลสมมติ · ความรู้ร้านจาก demo-data/nailly_knowledge.txt

ผลต่อรอบ:
- ไม่มี key → `SKIP: no key` exit 0
- พิมพ์แค่ PASS/FAIL ต่อกรณีต่อรอบ (ไม่พิมพ์คำตอบ ไม่พิมพ์ key) · มี FAIL → exit 1
- `no answer` = Claude ไม่ตอบ (ดูบรรทัด WARNING ก่อนหน้า: status / error_type)

ยังไม่ครอบ: Gemini / Groq และแถวบุคลิกในชีตจริง
"""

import asyncio
import logging
import os
import sys
import tempfile
from datetime import datetime, timedelta

logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")

SHOP = "smoke"
TAG = "[CANCEL_BOOKING]"


async def main() -> int:
    api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if not api_key:
        print("SKIP: no key")
        return 0

    # ตั้งค่าก่อน import เพื่อไม่ให้แตะฐานข้อมูลจริง และไม่เรียกผู้ให้บริการอื่น
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    os.environ["BOOKING_DB_PATH"] = db_path
    os.environ["BOOKING_SINK"] = "db"
    os.environ["SHADOW_COMMITS"] = "0"
    os.environ["SMOKE_AI_PROVIDER_ORDER"] = "claude"

    import ai_agent
    import config
    import db

    db.init_db()
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo-data", "nailly_knowledge.txt"),
              encoding="utf-8") as handle:
        knowledge = handle.read()
    shop = {
        "shop_id": SHOP,
        "shop_name": "Nailly Studio",
        "enable_booking": True,
        "enable_sheets": False,
        "apps_script_url": "",
        "static_knowledge": knowledge,
        "anthropic_api_key": api_key,
        "claude_models": config._model_list("default", "CLAUDE_MODELS", ["claude-haiku-5-5"]),
        "claude_effort": config._claude_effort("default"),
    }
    print(f"model={shop['claude_models'][0]} effort={shop['claude_effort'] or 'not-sent'}")

    answers = []
    call_claude = ai_agent._call_claude

    async def capture(**kwargs):
        raw = await call_claude(**kwargs)
        answers.append(raw)
        return raw

    ai_agent._call_claude = capture
    today = datetime.now(ai_agent.THAI_TZ).date()

    def booking(name, service, offset, when):
        return {
            "customer_name": name,
            "phone": "0800000000",
            "service_name": service,
            "booking_date": (today + timedelta(days=offset)).isoformat(),
            "booking_time": when,
            "note": "-",
        }

    async def run(label, number, message, want_tag, rows, last_reply) -> bool:
        """One round with a fresh customer: bookings, the bot's last reply, one message."""
        user = f"U-smoke-{label}-{number}"
        for row in rows:
            db.claim_booking(SHOP, user, row)
        ai_agent.CHAT_HISTORIES[(SHOP, user)] = [
            {"role": "user", "text": "ยืนยัน"},
            {"role": "model", "text": last_reply},
        ]
        answers.clear()
        await ai_agent.ask_shop_ai(shop, user, message)
        if not answers or not answers[-1]:
            print(f"FAIL {label} round={number} no answer")
            return False
        ok = (TAG in answers[-1]) == want_tag
        print(f"{'PASS' if ok else 'FAIL'} {label} round={number} tag={'yes' if TAG in answers[-1] else 'no'}")
        return ok

    first = booking("พลอย", "ทาสีเจลมือ (สีพื้น)", 3, "13:00")
    second = booking("น้ำหวาน", "สปามือ", 4, "14:00")
    saved = ai_agent._MSG_OK_CUSTOMER % {"shop": shop["shop_name"], "summary": ai_agent._booking_summary(second)}
    cancelled = ai_agent._MSG_CANCEL_OK_CUSTOMER % {"summary": ai_agent._cancel_summary(second)}

    results = []
    for number in (1, 2, 3):
        results.append(await run("two-bookings-request", number, "ขอยกเลิกคิวค่ะ", True, [first, second], saved))
    for number in (1, 2, 3):
        results.append(await run("status-after-cancel", number, "ยกเลิกแล้วใช่ไหมคะ", False, [first], cancelled))
    results.append(await run("request-as-question", 1, "ยกเลิกคิวได้ไหมคะ", True, [first, second], saved))

    print(f"TOTAL: {len(results)} rounds, {results.count(False)} failed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
