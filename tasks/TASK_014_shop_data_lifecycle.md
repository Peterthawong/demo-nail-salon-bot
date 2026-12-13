# TASK 014 — ส่งออกและลบข้อมูลรายร้าน (ทำให้นโยบายความเป็นส่วนตัวเป็นจริง)

สถานะ: **ร่าง — รอ Human Lead อนุมัติ** (ร่างโดย Claude แชต 13 ธ.ค. 2026 · ยังไม่อนุญาตให้แก้โค้ด · เดิมชื่อ TASK_013 — เปลี่ยนเลขเพราะชนกับ TASK_013_cancel_intent_guard)
เมื่ออนุมัติ: อนุญาตแก้ core **2 ไฟล์**: `db.py`, `main.py` + เพิ่มไฟล์เทสต์ใหม่ `test_shop_purge.py` · **ห้ามแตะ** prompt ของ AI, `ai_agent.py`, `config.py`, `sheets_service.py`, `shop_env.py`, `apps_script/`
Repo: demo-nail-salon-bot · branch: `task-014-shop-data-lifecycle` แตกจาก `main` ล่าสุด
อ่านก่อนเริ่ม: `CLAUDE.md` · `PROJECT_CONTRACT.md` · `STATUS.md` · `HANDOFF_DEV.md` (ส่วน appointment_commits / ledger / admin endpoints) · ไฟล์นี้ทั้งไฟล์

ทำทีละส่วน ส่งผลส่วน A แล้วหยุดรออนุมัติ

---

## ทำไมต้องทำ

`privacy.html` บน nextbrainth.com (PR `privacy/data-ownership`, 13 ธ.ค.) สัญญากับร้านว่า:
1. ร้านขอสำเนารายการจองจากระบบเป็น CSV ได้ทุกเมื่อ — **มีแล้ว** (`GET /admin/{shop_id}/bookings.csv`)
2. เลิกใช้บริการ → ขอไฟล์ได้ภายใน 30 วัน → หลังจากนั้น **ลบหรือทำให้ระบุตัวบุคคลไม่ได้ภายใน 30 วัน** · ร้านขอลบทันทีได้ — **ยังทำไม่ได้**

ช่องโหว่ที่รู้แล้ว:
- `appointment_commits` เป็น append-only (trigger `appointment_commits_no_update` / `_no_delete` บล็อกทั้ง UPDATE และ DELETE)
- `appointment_commits` **ไม่มีคอลัมน์ `shop_id`** (HANDOFF_DEV §"commits_total เป็นยอดรวมทั้ง 2 ร้าน") — แยกแถวของร้านเดียวได้ผ่าน `kv_state` namespace `appointment_stream` (key = shop|user) เท่านั้น
- `new_state` / `intent_payload` อาจมีชื่อ/เบอร์ลูกค้า — ส่วน A ต้องยืนยัน

**ต้องเสร็จก่อนรับร้านจริงร้านแรก** (เป็นเงื่อนไขของกลยุทธ์ "ความไว้ใจ" ใน BUSINESS_LOG)

## ส่วน A — สำรวจ (ห้ามแก้ไฟล์)

1. ทุกตารางใน `db.py` มีข้อมูลส่วนบุคคลอะไร และแยกแถวตามร้านได้อย่างไร: `bookings`, `services`, `kv_state` (ทุก namespace), `processed_events`, `appointment_commits`
2. รันจริง: สร้างร้านสมมติ 2 ร้าน (`shopa`, `shopb`) จองร้านละ 2 คิว + ยกเลิก 1 คิว แล้ว dump ทุกตาราง — แสดงว่าแถวไหนเป็นของร้านไหน และมี PII อะไรใน `new_state` / `intent_payload`
3. เสนอวิธีจัดการ `appointment_commits` อย่างน้อย 2 ทาง พร้อมข้อดีข้อเสีย เช่น
   - (ก) เพิ่ม `shop_id` + เขียน "purge" ผ่านฟังก์ชันเดียวที่ปิด trigger ชั่วคราวในทรานแซกชันเดียว แล้วบันทึกเหตุการณ์ purge ไว้นอกตาราง
   - (ข) ไม่ลบแถว แต่ทำให้ระบุตัวไม่ได้ (เขียน PII แยกเก็บในตารางใหม่ที่ลบได้ · ledger เก็บแค่ reference)
   - (ค) เข้ารหัส PII ต่อร้าน แล้วลบกุญแจ (crypto-shredding)
   ระบุว่าแต่ละทางกระทบ `commits_total` / `shadow_commits_*` / การตรวจ chain (`parent_commit_id`) อย่างไร
4. เสนอรูปแบบ endpoint และรายงานผล (ดูส่วน B) · ห้ามเริ่มเขียนจนกว่า Human Lead เลือกทาง

## ส่วน B — สิ่งที่ต้องได้ (หลังอนุมัติ)

1. `POST /admin/{shop_id}/purge` ต้องมี `ADMIN_API_KEY` ของร้านนั้น
   - ค่าเริ่มต้น = **dry-run**: ตอบจำนวนแถวที่จะลบ/ทำให้ระบุตัวไม่ได้ แยกตามตาราง · ไม่แตะข้อมูล
   - ลบจริงต้องส่ง `confirm=<shop_id>` ตรงตัว
   - กระทบเฉพาะ `shop_id` นั้น — ร้านอื่นต้องเหมือนเดิมทุกแถว
   - **ไม่แตะ Google Sheets** (เป็นของร้าน)
2. หลัง purge: ไม่เหลือชื่อ เบอร์ LINE userId หรือข้อความของลูกค้าร้านนั้นในทุกตาราง (หรือเหลือในรูปที่ระบุตัวไม่ได้ ตามทางที่เลือก)
3. บันทึก log บรรทัดเดียว: เวลา · shop_id · จำนวนแถวต่อตาราง · ไม่มี PII
4. `test_shop_purge.py` (สคริปต์ธรรมดา ไม่ใช่ pytest): 2 ร้าน → purge ร้าน A → ร้าน A ไม่เหลือ PII · ร้าน B ครบทุกแถว · dry-run ไม่เปลี่ยนอะไร · confirm ผิด = ไม่ลบ · คีย์ผิด = 401/403
5. อัปเดต `HANDOFF_DEV.md` + `README.md` (วิธีใช้ endpoint · ขั้นตอนเมื่อร้านเลิกใช้: ส่ง CSV → รอ 30 วัน → dry-run → purge → แจ้งร้าน)

## นอก scope
- ลบอัตโนมัติตามเวลา (ทำมือผ่าน endpoint พอสำหรับ 5–10 ร้านแรก)
- การลบ log ของ Render / ข้อมูลที่ส่งให้ผู้ให้บริการ AI (เขียนไว้ใน privacy แยก)

## สิ่งที่ต้องส่งกลับ
ตาม `CLAUDE.md` หัวข้อ "รายงานเมื่อจบงาน" · ส่วน A ส่งเป็นข้อความ + ตาราง dump (ข้อมูลสมมติเท่านั้น)
