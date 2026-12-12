# TASK 009 — ไม่เสนอจองซ้ำเมื่อคิวเดียวกันบันทึกไปแล้ว

อนุมัติโดย: Human Lead (12 ธ.ค. 2026) — ส่ง task นี้ = อนุญาตแก้ core **1 ไฟล์**: `ai_agent.py`
(PROJECT_CONTRACT ข้อ 5) · **ห้ามแตะ** prompt ของ AI (system instruction), `db.py`, `main.py`, `config.py`, `sheets_service.py`, `shop_env.py`, `apps_script/`
Repo: demo-nail-salon-bot · branch ใหม่: `task-009-no-repropose-saved-booking` แตกจาก `main` ล่าสุด
อ่านก่อนเริ่ม: `CLAUDE.md` · `PROJECT_CONTRACT.md` · `STATUS.md` · ไฟล์นี้ทั้งไฟล์

ทำทีละส่วน ส่งผลส่วน A แล้วหยุดรออนุมัติ

---

## บั๊กที่เจอบน LINE จริง (12 ธ.ค. 22:46–22:51 · Claude Haiku 5.5 effort low)

1. ลูกค้าจองสปาเท้า → สรุป → "ยืนยัน" → บันทึกสำเร็จ (`DB claim uid=123ba95c state=new`)
2. ลูกค้าพิมพ์ "ขอบคุณมากเลยน้อง" → AI **เรียก `propose_booking` อีกครั้งด้วยข้อมูลเดิม** → `draft stored` → บอทส่งสรุปการจองพร้อมปุ่ม "ยืนยันจอง" ซ้ำ
3. ลูกค้ากดยืนยัน → `state=duplicate_synced` → `Duplicate booking ignored` → บอทตอบ `_MSG_DUPLICATE_CUSTOMER`

ไม่มีการจองซ้ำ (ระบบกันซ้ำทำงาน) แต่ลูกค้าเห็นสรุปการจองซ้ำโดยไม่ได้ขอ = สับสน · เกิดกับ Gemini/Groq ได้เช่นกันเพราะต้นเหตุอยู่ที่โค้ดไม่เช็กก่อนเก็บร่าง

## ต้นเหตุในโค้ด (ณ วันเขียนสเปก — ยืนยันในส่วน A)

- `ai_agent.ask_shop_ai` ช่วง `draft = _draft_from_text(raw_text)` → `_validate_propose_draft` → **เก็บร่างลง `PENDING_BOOKINGS` และสร้าง `propose_reply` ทันที** โดยไม่ดูว่ามีคิวเดียวกันในตาราง `bookings` แล้ว
- `db.make_booking_uid(shop_id, user_id, booking)` สร้าง uid จาก ร้าน + ผู้ใช้ + ชื่อ + เบอร์ + บริการ + วันที่ + เวลา (ไม่รวมหมายเหตุ) และ `db.get_booking(uid)` คืนแถวพร้อม `status`

## ผลลัพธ์ที่ต้องการ

เมื่อร่างใหม่ผ่าน `_validate_propose_draft` แล้ว ให้คำนวณ uid ด้วย `db.make_booking_uid` จากร่างที่ normalize แล้ว และอ่าน `db.get_booking(uid)`:

| สถานะของ uid นี้ | ทำอะไร |
| --- | --- |
| ไม่มีแถว | **พฤติกรรมเดิมทุกอย่าง** (เก็บร่าง + สรุป + ปุ่ม) |
| มีแถว และ `status == "cancelled"` | **พฤติกรรมเดิม** — ลูกค้าจองคิวที่เคยยกเลิกกลับมาได้ (Apps Script เปิดแถวเดิมกลับมา) |
| มีแถว และ status อื่น (`pending_sync`, `synced` ฯลฯ) | **ไม่เก็บร่าง · ไม่ส่งสรุป · ไม่มีปุ่ม** · ล้างร่างค้าง (`PENDING_BOOKINGS`) ของ session นี้ · ตอบตามข้อด้านล่าง · log `[shop] repropose skipped: booking already saved uid=<8 ตัวแรก>` |

ข้อความที่ตอบเมื่อข้าม:
- ถ้าข้อความของ AI หลังตัดแท็กร่าง (`_strip_draft_tag`) **ไม่ว่าง** → ใช้ข้อความนั้น (ผ่าน guard/ขั้นตอนตัดแท็กเดิมตามปกติ)
- ถ้าว่าง (กรณีเรียกเครื่องมืออย่างเดียว) → ข้อความคงที่ใหม่ `_MSG_ALREADY_BOOKED`:
  `ยินดีค่ะ 😊 คิวของคุณบันทึกไว้เรียบร้อยแล้วนะคะ ถ้าต้องการแก้ไขหรือยกเลิก แจ้งได้เลยค่ะ`
- บันทึกประวัติแชตด้วย**ข้อความที่ส่งให้ลูกค้า** ไม่ใช่ข้อความดิบที่มีแท็กร่าง (เพื่อไม่ให้ AI เห็นแท็กของตัวเองแล้วเสนอซ้ำอีก)

## ข้อห้าม
- ห้ามแก้ `db.py` (ใช้ `make_booking_uid` / `get_booking` ที่มีอยู่) · ห้ามแก้ `_commit_booking`, `claim_booking`, ระบบกันซ้ำเดิม
- ห้ามแก้ system instruction · ห้ามแก้ `_MSG_DUPLICATE_CUSTOMER` (อยู่ใน Backlog แยก)
- ห้ามเปลี่ยนค่าที่ `ask_shop_ai` คืน (tuple 3 ค่า) · ห้ามแก้เทสต์เดิม ถ้าจำเป็น → หยุดรายงานในส่วน A
- ถ้าอ่าน DB ล้ม (exception) → **ทำพฤติกรรมเดิม** (เก็บร่าง + สรุป) และ log warning — ห้ามทำให้การจองใหม่พังเพราะการเช็กนี้
- ข้อมูลในเทสต์เป็นข้อมูลสมมติ

---

## ส่วน A — สำรวจ (ห้ามแก้ไฟล์)

1. `git status -sb` + `git log --oneline -3` — อยู่บน `main` ล่าสุด ไม่มีไฟล์ค้าง
2. ยืนยันต้นเหตุ (ไฟล์:บรรทัด): จุดที่เก็บร่าง · ทุกทางที่ร่างเข้ามา (เครื่องมือของ claude/groq/openai/gemini และแท็ก `[BOOKING_DRAFT]`) ผ่านจุดเดียวกันหรือไม่
3. ยืนยันว่า uid ที่คำนวณจากร่าง normalize แล้ว **เท่ากับ** uid ที่ `_commit_booking` → `claim_booking` ใช้ (ฟิลด์และรูปแบบค่าเดียวกัน เช่น `user_id`, `shop_id` ตัวเล็ก/ใหญ่, วันที่ ISO, เวลา HH:MM) — แสดงด้วยการรันจริงในเทสต์ชั่วคราว (ไม่ commit)
4. ค่า `status` ทั้งหมดที่ตาราง `bookings` มีได้ (grep ใน `db.py`) — ยืนยันว่ามีแค่ `cancelled` ที่ควรอนุญาตให้เสนอใหม่
5. ตรวจว่ามีเส้นทางอื่นที่ลูกค้าอาจเจอสรุปซ้ำหลังบันทึก (เช่น `_ensure_draft` กู้ร่างจากประวัติแชต) — ต้องแก้ด้วยไหม เสนอมา (ยังไม่แก้)
6. เสนอการออกแบบ: ชื่อฟังก์ชันช่วย (เช่น `_already_saved(shop_id, user_id, draft) -> bool`) · จุดที่เรียก · การทำงานใน `asyncio.to_thread` แบบเดียวกับการอ่าน DB อื่น · รายการเทสต์
7. baseline: เทสต์ทุกไฟล์ (`python --version` + exit code) + `node apps_script/test_code.js`

**หยุดตรงนี้ ส่งผลส่วน A ให้ Human Lead ก่อน**

---

## ส่วน B — แก้ไข (หลังได้รับอนุมัติส่วน A)

1. branch `task-009-no-repropose-saved-booking`
2. `ai_agent.py` ตามผลลัพธ์ที่ต้องการ · แก้แบบนับ anchor = 1 · `python -m py_compile` ก่อน commit
3. เทสต์ใหม่ `test_repropose_guard.py` (สคริปต์ `python` ธรรมดา · DB ชั่วคราวแบบ `test_capacity.py` · mock ผู้ให้บริการ AI ห้ามยิงจริง) ครอบอย่างน้อย:
   - **ไหลครบแบบบั๊กจริง:** ร่าง → "ยืนยัน" → บันทึก → AI ส่งเครื่องมือ/แท็กร่างเดิมอีก → **ไม่มีสรุป ไม่มีปุ่ม** (`confirm_buttons(reply) == ""`) · `PENDING_BOOKINGS` ไม่มีร่าง · ได้ `_MSG_ALREADY_BOOKED` เมื่อข้อความ AI ว่าง
   - ข้อความ AI ไม่ว่าง + ร่างเดิม → ได้ข้อความ AI (ไม่มีแท็ก) ไม่ใช่สรุป
   - คิวที่บันทึกแล้ว แต่ร่างใหม่ **ต่างเวลา** → เสนอสรุปตามปกติ (จองคิวที่สองได้)
   - คิวเดิมถูกยกเลิก (`cancelled`) แล้วเสนอร่างเดิม → เสนอสรุปตามปกติ
   - ไม่มีคิวใน DB (เช่น Render Free เพิ่งตื่น DB ว่าง) → เสนอสรุปตามปกติ
   - อ่าน DB ล้ม (mock ให้ `get_booking` raise) → เสนอสรุปตามปกติ + มี log warning
   - ประวัติแชตที่บันทึกหลังข้าม ไม่มีข้อความ `BOOKING_DRAFT`
4. รันเทสต์ทุกไฟล์เทียบ baseline — ห้ามมีไฟล์ที่เคยผ่านแล้วล้ม
5. `HANDOFF_DEV.md` ต่อท้าย: กติกาการข้าม · ข้อจำกัด Render Free (DB ว่างหลังหลับ → เช็กนี้ไม่ทำงาน แต่ Apps Script ยังกันแถวซ้ำด้วย uid)
6. `reports/TASK_009.md` ตาม `CLAUDE.md` (รวมผลส่วน A ฉบับเต็ม)

### Commit
- `fix(ai_agent): skip re-proposing a booking that is already saved` → `ai_agent.py`
- `test(ai_agent): cover repropose guard after a saved booking` → `test_repropose_guard.py`
- `docs(handoff): record repropose guard` → `HANDOFF_DEV.md`
- `docs(report): TASK_009` → `reports/TASK_009.md`
- push branch แล้วหยุด **ห้าม merge**

## หลัง merge (Human Lead)
ทดสอบบน LINE ด้วย Claude (`DEFAULT_AI_PROVIDER_ORDER=claude,gemini,groq`):
1. จอง → กด ✅ ยืนยันจอง → บันทึก
2. พิมพ์ "ขอบคุณมากเลยน้อง" → **ต้องไม่ได้สรุปการจองหรือปุ่มอีก** · log ต้องมี `repropose skipped` (ถ้า AI เรียกเครื่องมือ) หรือไม่มี `draft stored`
3. จองคิวที่สองคนละเวลา → ต้องได้สรุปพร้อมปุ่มตามปกติ
