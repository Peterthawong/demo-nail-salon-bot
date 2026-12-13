# รายงาน TASK_014 — ลบข้อมูลรายร้าน

branch: `task-014-shop-data-lifecycle` (แตกจาก `main`) · ผู้เขียน: Claude Code · **ยังไม่ได้ตรวจโดย session อื่น**

> ⚠️ **ก่อน merge:** ตอนทำงาน `PROJECT_CONTRACT.md` ข้อ 2 บน `main` และทุก branch ที่ fetch ได้
> **ยังไม่มีบรรทัดข้อยกเว้นสำหรับ `db.purge_shop`** (น่าจะยังไม่ได้ push) · Claude Code ไม่ได้แก้ไฟล์นี้
> ทำต่อตามคำอนุมัติของ Human Lead และหัวข้อ "หลักของฉบับนี้" ในสเปก

## สิ่งที่ทำ
- `db.purge_shop(shop_id, dry_run=True)` และ `POST /admin/{shop_id}/purge`
- `test_shop_purge.py` · `README.md` · `HANDOFF_DEV.md`

## 1. `git show --stat` ทุก commit
(ไม่รวม commit ของรายงานนี้ · ดูด้วย `git log --stat main..HEAD`)

```
commit 026f2f7
    feat(db): add purge_shop to delete one shop's data


 db.py | 147 ++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++------
 1 file changed, 135 insertions(+), 12 deletions(-)
commit d8a2f2c
    feat(main): add POST /admin/{shop_id}/purge


 main.py | 23 +++++++++++++++++++++++
 1 file changed, 23 insertions(+)
commit 73687f2
    test(purge): cover shop purge, ledger triggers and endpoint


 test_shop_purge.py | 368 +++++++++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 368 insertions(+)
commit 3703b8a
    docs(purge): how to delete one shop's data


 HANDOFF_DEV.md | 38 ++++++++++++++++++++++++++++++++++++++
 README.md      | 47 +++++++++++++++++++++++++++++++++++++++++++++++
 2 files changed, 85 insertions(+)
```

## 2. ผลเทสต์
`Python 3.13.3` (เครื่อง Windows) · ตั้ง `BOOKING_DB_PATH` ชี้ temp ตอนรันทุกไฟล์ทั้งก่อนและหลัง · `bookings.db` sha256 เท่าเดิม

| ไฟล์ | ก่อน (exit) | หลัง (exit) |
| --- | --- | --- |
| test_admin_bookings.py | 0 | 0 |
| test_booking.py | 0 | 0 |
| test_cancel.py | 0 | 0 |
| test_cancel_choice.py | 0 | 0 |
| test_cancel_intent.py | 0 | 0 |
| test_capacity.py | 0 | 0 |
| test_claim_failure.py | 0 | 0 |
| test_claim_race.py | 0 | 0 |
| test_claude_provider.py | 0 | 0 |
| test_commit_validation.py | 0 | 0 |
| test_commits.py | 0 | 0 |
| test_config.py | 0 | 0 |
| test_confirm.py | 0 | 0 |
| test_dates.py | 0 | 0 |
| test_db_slot.py | 0 | 0 |
| test_draft_safety.py | 0 | 0 |
| test_fast_path_history.py | 0 | 0 |
| test_guard.py | 0 | 0 |
| test_health.py | 0 | 0 |
| test_medical_message.py | 0 | 0 |
| test_production_readiness.py | 0 | 0 |
| test_propose_booking.py | 0 | 0 |
| test_propose_fix.py | 0 | 0 |
| test_quick_reply.py | 0 | 0 |
| test_repropose_guard.py | 0 | 0 |
| test_retry_guard.py | 0 | 0 |
| test_set_service.py | 0 | 0 |
| test_sheets_contract.py | 0 | 0 |
| test_shop_purge.py | ไม่มี | 0 |
| test_shop_settings.py | 0 | 0 |

`test_shop_purge.py`: `TOTAL: 54 checks, 0 failed`

ตรวจว่าเทสต์จับผิดได้จริง (ทำ `db.py` พังทีละจุดในสำเนานอก repo · ทุกแบบ exit 1):

| ทำพังอย่างไร | เทสต์ล้มที่ |
| --- | --- |
| ลบ ledger ด้วย `DELETE` ทีเดียว | `FOREIGN KEY constraint failed` |
| ลบจากเก่าไปใหม่ | `FOREIGN KEY constraint failed` |
| ไม่ทำ VACUUM | ค่าของ shopa ยังอยู่ในไฟล์ |
| ไม่สร้าง trigger กลับ | 9 ข้อ |
| จับ prefix โดยไม่มี `\|` | ร้านอื่นไม่ครบ |
| dry-run ลบจริง | 11 ข้อ |

## 3. สิ่งที่เบี่ยงจากสเปก

อนุมัติแล้วหลังส่วน A:
1. ลบแถว ledger ทีละแถว `ORDER BY rowid DESC` เพราะ `ON DELETE RESTRICT` ทำให้ `DELETE` ทีเดียวล้ม
2. รับ `_` ใน `shop_id` (สเปกเดิมให้ raise) และจับคู่ด้วย `substr`
3. เพิ่ม `VACUUM` + `wal_checkpoint(TRUNCATE)` หลัง commit

รายละเอียดที่ตัดสินใจเองระหว่างเขียน (สเปกไม่ได้ระบุ):
- `vacuum` อยู่ใน response เฉพาะเมื่อรันจริง · log เขียน `vacuum=skipped` เมื่อไม่รัน
- ถ้า VACUUM ล้มด้วย error จะมี log warning เพิ่มอีก 1 บรรทัดบอกสาเหตุ (ปกติ 1 บรรทัดต่อการเรียก)
- การเรียกที่ถูกปฏิเสธ (confirm ผิด, `shop_id` ผิด) และการลบที่ error มี log 1 บรรทัด ไม่มีค่า confirm ที่ส่งมา
- `shop_id` ผิดรูปแบบ = 400 · error ระหว่างลบ = 500 `purge failed, nothing deleted`
- ย้าย SQL ของ trigger เป็น `db._LEDGER_TRIGGERS` ให้ `SCHEMA` และ purge ใช้ชุดเดียวกัน
- `kv_state` ลบทุก namespace ของร้าน ไม่จำกัดแค่ 6 ตัวปัจจุบัน

## 4. สิ่งที่ยังไม่พิสูจน์
- Python 3.11 (เซิร์ฟเวอร์) — รันแค่เวอร์ชันข้างบน
- บน Render จริง (ดิสก์ `/data`, VACUUM ระหว่างบอททำงาน) และบน LINE จริง
- คำสั่ง PowerShell ใน `README.md` ยังไม่ได้รันกับเซิร์ฟเวอร์
- ข้อมูล snapshot ของ Render (วันละครั้ง เก็บ 7 วัน) เขียนตามที่ Human Lead แจ้ง ไม่ได้ตรวจเอง
- เทสต์เดิมยัง import `config.py` ซึ่งเรียก `load_dotenv()` ตามปกติ · มีแค่ `test_shop_purge.py` ที่ stub `dotenv`

## ข้อจำกัดและข้อสังเกต (ไม่ได้แก้)
- ข้อความที่กำลังประมวลผลหรือ LINE redelivery หลัง purge เขียนข้อมูลกลับมาได้
- `vacuum: failed` เรียกร้านเดิมซ้ำจะไม่รัน VACUUM อีก (ไม่มีแถวให้ลบ)
- คิว `pending_sync` ที่ถูกลบจะไม่ถึงชีต
- CSV ที่ใช้สำรองก่อนลบได้สูงสุด 1000 แถว (`list_bookings`)
- LINE userId ยังอยู่ใน log ที่ `ai_agent.py` บรรทัด 475, 679, 1508 (นอก scope)

## สิ่งที่ Human Lead ต้องทำ
1. เพิ่ม/push บรรทัดข้อยกเว้นใน `PROJECT_CONTRACT.md` ข้อ 2
2. ให้ Claude แชตตรวจ branch แล้วค่อย merge
3. ตั้ง `DEFAULT_ADMIN_API_KEY` หรือ `ADMIN_API_KEY` บน Render (ยังไม่มี)
4. หลัง deploy: เรียก dry-run กับ `default` ก่อน แล้วค่อยตัดสินใจลบจริง

ไม่ต้องแก้ Apps Script
