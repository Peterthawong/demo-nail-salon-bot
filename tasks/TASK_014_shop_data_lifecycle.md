# TASK 014 — ลบข้อมูลรายร้าน (ทำให้นโยบายความเป็นส่วนตัวเป็นจริง)

สถานะ: **แนวทางอนุมัติแล้ว 13 ธ.ค. 2026 ค่ำ (ฉบับเรียบง่าย) — ทำส่วน A ได้** · ยังไม่อนุญาตให้แก้โค้ดจนกว่าส่วน A ผ่านการตรวจ
(เดิมชื่อ TASK_013 · ฉบับแรกเสนอทางเลือก ก/ข/ค สำหรับ `appointment_commits` — **ตัดออกแล้ว** เพราะร้านของ Next Brain ไม่ใช้ ledger · ดู STATUS "ทิศทางเทคนิค 13 ธ.ค. ค่ำ")
เมื่ออนุมัติส่วน B: อนุญาตแก้ core **2 ไฟล์**: `db.py`, `main.py` + เพิ่มไฟล์เทสต์ใหม่ `test_shop_purge.py` + เอกสาร `HANDOFF_DEV.md`, `README.md` · **ห้ามแตะ** prompt ของ AI, `ai_agent.py`, `config.py`, `sheets_service.py`, `shop_env.py`, `apps_script/`
Repo: demo-nail-salon-bot · branch: `task-014-shop-data-lifecycle` แตกจาก `main` ล่าสุด
อ่านก่อนเริ่ม: `CLAUDE.md` · `PROJECT_CONTRACT.md` · `STATUS.md` · `HANDOFF_DEV.md` (ส่วน appointment_commits / admin endpoints) · ไฟล์นี้ทั้งไฟล์

ทำทีละส่วน ส่งผลส่วน A แล้วหยุดรออนุมัติ

---

## ทำไมต้องทำ

`privacy.html` บน nextbrainth.com สัญญากับร้านว่า:
1. ร้านขอสำเนารายการจองเป็น CSV ได้ทุกเมื่อ — **มีแล้ว** (`GET /admin/{shop_id}/bookings.csv`)
2. เลิกใช้บริการ → ขอไฟล์ได้ภายใน 30 วัน → หลังจากนั้น **ลบภายใน 30 วัน** · ร้านขอลบทันทีได้ — **ยังทำไม่ได้**

ประโยชน์รอง: Nailly มีดิสก์ถาวรแล้ว (13 ธ.ค.) ⇒ Manual Deploy ไม่ล้างข้อมูลทดสอบอีกต่อไป · endpoint นี้จะเป็นวิธีล้างคิว/ประวัติแชตทดสอบก่อนอัดคลิป (`shop_id=default`)

**ต้องเสร็จก่อนรับร้านจริงร้านแรก**

## หลักของฉบับนี้ (ตัดสินใจแล้ว ไม่ต้องเสนอทางอื่น)

- **ลบจริง ไม่ทำ anonymize** · ลบ 3 ตารางแยกตามร้าน: `bookings`, `kv_state`, `processed_events`
- **`appointment_commits` (ledger):** ร้านของ Next Brain คง `SHADOW_COMMITS=0` ⇒ ปกติไม่มีแถว · **ถ้ามีแถวของร้านนั้น** → ลบด้วยการปิด trigger ชั่วคราว **ในทรานแซกชันเดียวกับการลบตารางอื่น** · ไม่เพิ่มคอลัมน์ `shop_id` · ไม่สร้างตาราง PII แยก · ไม่เข้ารหัส
- **ไม่แตะ:** `services` (ค่าระยะเวลาบริการ ไม่มี PII — ลบตอนร้านเลิกด้วยมือได้ถ้าต้องการ) · Google Sheets (เป็นของร้าน) · ร้านอื่นทุกแถว
- นี่เป็น**ข้อยกเว้นเดียว**ของ `PROJECT_CONTRACT.md` ข้อ 2 (ห้าม UPDATE/DELETE ใน `appointment_commits`) — โค้ดส่วนอื่นยังห้ามเหมือนเดิม · Human Lead จะเพิ่มบรรทัดข้อยกเว้นในสัญญาเอง (Claude Code ห้ามแก้ `PROJECT_CONTRACT.md`)

## ส่วน A — สำรวจ (ห้ามแก้ไฟล์)

1. ยืนยันรูปแบบ key ของ `kv_state` **ทุก namespace** จากโค้ดจริง: `chat_history`, `pending_booking`, `pending_cancel`, `slot_blocked`, `customer_profile` (`ai_agent.py`) และ `appointment_stream` (`db.py`) — key เป็น `shop_id|user_id` ทุกตัวหรือไม่ · `shop_id` ในส่วนแรกของ key เป็นตัวเล็กเสมอหรือปนตัวใหญ่ได้ (`stream_id_for` ทำ `.lower()` แต่ `session_key` ใน `ai_agent.py` อาจไม่ทำ) · มี namespace อื่นที่ไม่อยู่ในรายการนี้ไหม (grep `SqliteDict(`)
2. `bookings.shop_id` และ `processed_events.shop_id` เก็บเป็นตัวเล็กเสมอไหม — เสนอวิธีจับคู่ที่ไม่พลาดแถวเพราะตัวพิมพ์ และไม่จับเกินร้าน (เช่น `shopa` ต้องไม่ลบ `shopab|…` — ห้ามใช้ `LIKE 'shopa%'` แบบไม่มี `|`)
3. วิธีหาแถว ledger ของร้าน: อ่าน `stream_id` จาก `kv_state` namespace `appointment_stream` ที่ key ขึ้นต้นด้วย `<shop_id>|` → แถว `appointment_commits` ที่ `stream_id` อยู่ในชุดนั้น · ยืนยันว่า `parent_commit_id` ชี้ภายใน stream เดียวกันเท่านั้น (ลบทั้ง stream แล้ว FK `ON DELETE RESTRICT` ไม่ติด และไม่กระทบ stream ของร้านอื่น) · **ต้องอ่าน `stream_id` ก่อนลบ `kv_state`**
4. ทดลองใน SQLite ชั่วคราว (ไม่ใช่ `bookings.db` จริง): `DROP TRIGGER` ทั้ง 2 ตัว → `DELETE` → สร้าง trigger กลับด้วย SQL เดียวกับใน `SCHEMA` ใน `BEGIN IMMEDIATE … COMMIT` เดียว แล้วยืนยันว่า (ก) ถ้า error กลางทาง rollback แล้ว trigger ยังอยู่ครบ (ข) หลัง commit trigger กลับมาบล็อก UPDATE/DELETE ตามเดิม · แสดง output จริง
5. รันจริงบน DB ชั่วคราว: 2 ร้าน (`shopa`, `shopb`) จองร้านละ 2 คิว + ยกเลิก 1 คิว (ข้อมูลสมมติ · ตั้ง `SHADOW_COMMITS=1` เฉพาะในการทดลองนี้ เพื่อให้มีแถว ledger) แล้วนับแถวต่อตารางต่อร้าน
6. เสนอชื่อฟังก์ชัน/รูปแบบ response ของ endpoint ตามส่วน B · ถ้าเห็นว่าข้อใดในส่วน B ทำไม่ได้หรือเสี่ยง ให้แจ้งตรงนี้

## ส่วน B — สิ่งที่ต้องได้ (หลังอนุมัติ)

1. `db.purge_shop(shop_id: str, dry_run: bool = True) -> dict` — ฟังก์ชันเดียวที่ทำทั้งหมด:
   - คืนจำนวนแถวแยกตามตาราง/namespace เช่น `{"bookings": 4, "kv_state": {"chat_history": 2, …}, "processed_events": 9, "appointment_commits": 0}`
   - `dry_run=True` = นับอย่างเดียว ไม่แตะข้อมูล
   - ลบจริง = ทรานแซกชันเดียว (`BEGIN IMMEDIATE`) ใช้ write lock เดียวกับ `_connect(write_lock=True)` · ลำดับ: อ่าน `stream_id` → (ถ้ามีแถว ledger) drop trigger → ลบ ledger → สร้าง trigger กลับ → ลบ `kv_state` / `bookings` / `processed_events` → commit · error ใดก็ rollback ทั้งหมด
   - **ไม่ drop trigger ถ้าไม่มีแถว ledger ของร้านนั้น** (กรณีปกติ)
   - `shop_id` ว่าง / มี `|` / `%` / `_` แบบไม่ escape = raise ก่อนแตะ DB
2. `POST /admin/{shop_id}/purge` ใน `main.py`
   - ต้องผ่าน `_require_admin_key(request, shop_id)` เดิม (ไม่มี/ผิด = 401/403 ตามพฤติกรรมเดิมของ endpoint admin อื่น)
   - ค่าเริ่มต้น = **dry-run** · ลบจริงต้องส่ง `confirm=<shop_id>` ตรงตัว (query หรือ body — เลือกแบบเดียวกับ endpoint admin เดิม) · confirm ผิด = 400 ไม่ลบ
   - response: `{"shop_id", "dry_run", "counts"}`
3. log บรรทัดเดียวต่อการเรียก: `shop_id` · dry_run · จำนวนแถวต่อตาราง · ledger ถูกลบกี่แถว/trigger ถูกปิดหรือไม่ · **ไม่มี PII**
4. `test_shop_purge.py` (สคริปต์ธรรมดา ไม่ใช่ pytest · ใช้ DB ชั่วคราวผ่าน `BOOKING_DB_PATH`):
   - 2 ร้าน → purge `shopa` → `shopa` เหลือ 0 แถวทุกตาราง/namespace · `shopb` ครบทุกแถวเท่าเดิม (นับก่อน/หลัง)
   - `shopa` vs `shopab`: purge `shopa` ไม่แตะ `shopab`
   - dry-run ไม่เปลี่ยนอะไร (นับก่อน/หลังเท่ากัน)
   - กรณีไม่มีแถว ledger: trigger ไม่ถูกแตะ · กรณีมีแถว ledger: ลบได้ และหลัง purge UPDATE/DELETE ใน `appointment_commits` ยังถูกบล็อก
   - error กลางทรานแซกชัน (จำลอง) = ไม่มีอะไรถูกลบ + trigger ยังอยู่
   - endpoint: confirm ผิด = ไม่ลบ · คีย์ผิด/ไม่มีคีย์ = 401/403
5. อัปเดต `HANDOFF_DEV.md` + `README.md`: วิธีใช้ endpoint (ตัวอย่าง PowerShell ใช้ `Read-Host` รับ key) · ขั้นตอนเมื่อร้านเลิกใช้: ส่ง CSV → รอ 30 วัน → dry-run → purge → แจ้งร้าน · ใช้ล้างข้อมูลทดสอบของ Demo ก่อนอัดคลิป (`shop_id=default`)

## นอก scope
- ลบอัตโนมัติตามเวลา (ทำมือผ่าน endpoint พอสำหรับ 5–10 ร้านแรก)
- เพิ่ม `shop_id` ใน ledger / แยก PII / crypto-shredding (ตัดออกแล้ว)
- ลบ `services` · ลบแถวในชีต · ลบ log ของ Render / ข้อมูลที่ส่งให้ผู้ให้บริการ AI
- export อื่นนอกจาก CSV ที่มีอยู่

## สิ่งที่ต้องส่งกลับ
ตาม `CLAUDE.md` หัวข้อ "รายงานเมื่อจบงาน" · ส่วน A ส่งเป็นข้อความ + ตารางนับแถว + output การทดลอง trigger (ข้อมูลสมมติเท่านั้น)
· สิ่งที่ Human Lead ต้องทำหลัง merge: ตั้ง `DEFAULT_ADMIN_API_KEY` หรือ `ADMIN_API_KEY` บน Render (ยังไม่มี) ก่อนเรียก endpoint ได้
