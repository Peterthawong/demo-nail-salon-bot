# รายงาน TASK_012 — เลือกคิวที่จะยกเลิกเมื่อมีหลายคิว

Branch: `task-012-cancel-choose-booking` · สเปก: `tasks/TASK_012_cancel_choose_booking.md`

## สรุป

- ทำส่วน B ตามสเปกและคำอนุมัติส่วน A รวมการแก้ P5 · เทสต์ทุกไฟล์ exit 0
- รอคนตรวจ (Claude อีก session) ก่อน merge
- พิสูจน์ด้วยเทสต์บนเครื่องเท่านั้น (AI / ชีต / LINE เป็น mock) **ยังไม่พิสูจน์บน LINE จริง**

## 1. `git show --stat` ทุก commit

```
feat(db): list and cancel upcoming bookings by uid
 db.py | 43 +++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 43 insertions(+)

fix(ai_agent): let the customer choose which booking to cancel
 ai_agent.py | 191 ++++++++++++++++++++++++++++++++++++++++++++++++++++++------
 1 file changed, 174 insertions(+), 17 deletions(-)

fix(ai_agent): drop a pending cancel when the customer moves on
 ai_agent.py | 4 +++-
 1 file changed, 3 insertions(+), 1 deletion(-)

feat(main): quick reply buttons for the cancel choice list
 main.py | 11 ++++++++---
 1 file changed, 8 insertions(+), 3 deletions(-)

test(ai_agent): pass booking uid to _cancel_booking in existing tests
 test_cancel.py          | 24 ++++++++++++------------
 test_sheets_contract.py |  2 +-
 2 files changed, 13 insertions(+), 13 deletions(-)

test(ai_agent): cover choosing a booking to cancel
 test_cancel_choice.py | 446 ++++++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 446 insertions(+)

docs(handoff): record cancel choice
 HANDOFF_DEV.md | 37 +++++++++++++++++++++++++++++++++++++
 1 file changed, 37 insertions(+)

docs(readme): describe choosing which booking to cancel
 README.md | 3 ++-
 1 file changed, 2 insertions(+), 1 deletion(-)
```

commit ของรายงานนี้ดูด้วย `git log --stat -1`

ระหว่าง commit `fix(ai_agent)` จนถึง `test(ai_agent): pass booking uid` เทสต์เดิม 2 ไฟล์ล้ม (ตามลำดับ commit ที่กำหนด) · ที่หัว branch ผ่านครบ

## 2. ผลเทสต์

`python --version` = Python 3.13.3 · Node v26.14.0 · **ไม่ได้รันบน 3.11**

| ไฟล์ | ก่อน (exit) | หลัง (exit) |
| --- | --- | --- |
| test_admin_bookings.py | 0 | 0 |
| test_booking.py | 0 | 0 |
| test_cancel.py | 0 | 0 |
| test_cancel_choice.py | (ยังไม่มี) | 0 |
| test_capacity.py | 0 | 0 |
| test_claim_failure.py | 0 | 0 |
| test_claim_race.py | 0 | 0 |
| test_claude_provider.py | 0 | 0 |
| test_commits.py | 0 | 0 |
| test_commit_validation.py | 0 | 0 |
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
| test_shop_settings.py | 0 | 0 |
| apps_script/test_code.js | 0 (38 checks) | 0 (38 checks) |

`test_cancel_choice.py`: `TOTAL: 146 checks, 0 failed`
ทดลองถอนการแก้ P5 บนสำเนา: ล้ม 3 ข้อ (คิวเก่าถูกยกเลิก ร่างใหม่ไม่ถูกบันทึก)

### บรรทัดที่แก้ในเทสต์เดิม (ไม่แตะ assertion ไม่ลบเคส)

`test_cancel.py`

| เคส | ก่อน → หลัง (อาร์กิวเมนต์ที่เพิ่ม) | uid ที่ส่ง |
| --- | --- | --- |
| ยกเลิกสำเร็จ คิวใกล้ | `KEY, USER` → `KEY, USER, uid_near` | คิวที่ seed |
| ไม่พบ `U-nobody` | `..., "U-nobody"` → `..., "U-nobody", uid_far` | คิวของบัญชีอื่นที่ยัง active |
| สำเร็จ `U-other` | `..., "U-other"` → `..., "U-other", uid_other` | คิวที่ seed |
| shadow on / off / append raises | `..., "U-counter-*"` → `..., uid_on` / `uid_off` / `uid_raise` | คิวที่ seed |
| ไม่พบ `U-counter-none` | `..., "U-counter-none"` → `..., uid_far` | คิวของบัญชีอื่นที่ยัง active |
| `BOOKING_SINK=db` | `..., "U-sink-db"` → `..., uid_sink` | คิวที่ seed |

บรรทัด seed 4 บรรทัดเปลี่ยนจาก `db.claim_booking(...)` เป็น `uid_x, _ = db.claim_booking(...)` เพื่อรับ uid

`test_sheets_contract.py`: `..., "U-s6-cancel")` → `..., "U-s6-cancel", CANCEL_UID)`

## ข้อความและป้ายปุ่มที่ระบบสร้างจริง (จาก output เทสต์ · ข้อมูลสมมติ)

```
คุณมีนัดหมายที่ยังไม่ยกเลิก 2 คิวค่ะ:

1) เอม · ทาสีเจล · 23 ธันวาคม พ.ศ. 2569 เวลา 13:00
2) บีม · ต่อเล็บ · 24 ธันวาคม พ.ศ. 2569 เวลา 14:00

ต้องการยกเลิกคิวไหนคะ กดปุ่มด้านล่าง หรือพิมพ์หมายเลขคิว
[('1) 23 ธ.ค. 13:00 เอม', 'คิวที่ 1'), ('2) 24 ธ.ค. 14:00 บีม', 'คิวที่ 2'), ('↩️ ไม่ยกเลิก', 'ไม่ยกเลิก')]
```

```
พบนัดหมายที่ตรงชื่อ 2 คิวค่ะ:
...
ยังมีอีก 1 คิวที่ไม่ได้แสดงค่ะ หากต้องการยกเลิกคิวนั้น ให้ยกเลิกคิวในรายการก่อน แล้วพิมพ์ขอยกเลิกอีกครั้งนะคะ
```

ชื่อยาว (ไม่ใส่ชื่อในป้าย):

```
[('1) 22 ม.ค. 09:00 กอ', 'คิวที่ 1'), ('2) 23 ม.ค. 09:30', 'คิวที่ 2'), ('3) 24 ม.ค. 10:00', 'คิวที่ 3'), ('↩️ ไม่ยกเลิก', 'ไม่ยกเลิก')]
```

## 3. สิ่งที่เบี่ยงจากสเปก

1. คำอนุมัติข้อ 1 ยกตัวอย่าง `U-other` เป็นเคส "ไม่พบ" แต่ใน `test_cancel.py` เป็นเคสยกเลิกสำเร็จ (`cancel ok: helper called`) จึงส่ง uid ของคิวที่ seed ตามกติกาเคสสำเร็จ
2. เทสต์เดิม: แก้บรรทัด seed 4 บรรทัดเพื่อรับ uid (นอกเหนือจากอาร์กิวเมนต์)
3. `main.py`: นอกจาก `_buttons_for` แก้บรรทัด import เพื่อเรียก `cancel_choice_buttons`
4. เส้นทาง `[CANCEL_BOOKING]` บันทึกประวัติผ่าน `_record_commit_turn` ทุกกรณีที่มีคิว (รวม 1 คิว) ⇒ บันทึกล้มแล้วยังตอบได้ (ข้อ จ.) · ข้อความที่ลูกค้าเห็นไม่เปลี่ยน

## 4. สิ่งที่ยังไม่พิสูจน์ และข้อจำกัด

ยังไม่พิสูจน์
- พฤติกรรมบน LINE จริง รวมหน้าตาปุ่มรายการ
- โมเดลจริงส่ง `[CANCEL_BOOKING]` ในรอบเดียวกับที่ลูกค้าบอกชื่อหรือไม่ (ถ้า AI ถามกลับก่อน การจับชื่อจะเห็นแค่ข้อความรอบหลัง ⇒ แสดงรายการทั้งหมด)
- Python 3.11

ข้อจำกัด (ดู `HANDOFF_DEV.md` หัวข้อ TASK_012)
- ขอยกเลิก → พิมพ์เรื่องอื่น → พิมพ์ "ยืนยัน" จะได้ "ไม่พบข้อมูลการจองที่รอยืนยันค่ะ กรุณาแจ้งชื่อ เบอร์โทร …" (ถ้อยคำพูดถึงการจอง) ต้องขอยกเลิกใหม่
- จับชื่อแบบส่วนของข้อความ: ชื่อเล่น "คิว" ตรงกับ "ขอยกเลิกคิว"
- คิวลำดับที่ 6 ขึ้นไปเลือกได้ด้วยชื่อ หรือต้องยกเลิกคิวในรายการก่อน

## สิ่งที่ Human Lead ต้องทำ

ก่อน merge: ให้ Claude อีก session ตรวจ branch

หลัง merge
- Render deploy เอง (ล้าง SQLite) · ไม่มี env ใหม่ · ไม่ต้องวาง `Code.gs` ใหม่
- ทดสอบบน LINE ตามหัวข้อ "หลัง merge" ในสเปก และเพิ่ม 1 ข้อสำหรับ P5: ขอยกเลิก → ถาม "ร้านเปิดกี่โมง" → จองคิวใหม่ → "ยืนยัน" → คิวใหม่ถูกบันทึก คิวเก่ายังอยู่

## ส่วน A — ผลสำรวจฉบับเต็ม (ก่อนแก้ บน `main`)

### A1. สถานะ git
`## main...origin/main` ไม่มีไฟล์ค้าง · commit ล่าสุดตอนสำรวจ `docs(status): end of day 12 Dec…` · ตอนนั้นยังไม่มีไฟล์สเปกใน `tasks/` (เข้า `main` ก่อนเริ่มส่วน B)

### A2. ต้นเหตุ (รันจริง · DB ชั่วคราว · AI mock)

| กรณี | ผล |
| --- | --- |
| P1: 2 คิว (เอม ก่อน, บีม หลัง) → ขอยกเลิกของบีม → "ยืนยัน" | ถามยืนยันคิวของเอม → เอมถูกยกเลิก บีมยังอยู่ |
| P2: ถามตอนมี 1 คิว → มีคิวที่ใกล้กว่า → "ยืนยัน" | uid ที่เก็บคือคิวที่แสดง แต่คิวใหม่ถูกยกเลิก |

จุดในโค้ดก่อนแก้: `db.py` 695–731 (`ORDER BY … LIMIT 1` ทั้งอ่านและยกเลิก) · `ai_agent.py` 2321–2331 เก็บ `booking_uid` · `ai_agent.py` 2137 → 1301 ไม่ใช้ uid ตอนยืนยัน

### A3. รูปแบบข้อความเลือกคิว
`_normalize_thai` → `_THAI_DIGIT_TABLE` → `fullmatch (?:ยกเลิก)?(?:คิวที่|คิว|ข้อที่|ข้อ)?([0-9]{1,2})`

| ข้อความ | หลัง normalize | เลข | นับเป็นยืนยัน | มีคำปฏิเสธ |
| --- | --- | --- | --- | --- |
| `2` / `๒` / `2 ครับ` / `2)` | `2` | 2 | False | False |
| `คิวที่ 2` / `คิวที่ 2 ค่ะ` / `คิวที่ ๒ นะคะ` | `คิวที่2` | 2 | False | False |
| `คิว 2` | `คิว2` | 2 | False | False |
| `ข้อ 2` / `ข้อที่ 2` | `ข้อ2` / `ข้อที่2` | 2 | False | False |
| `ยกเลิกคิวที่ 2` | `ยกเลิกคิวที่2` | 2 | False | True |
| `คิวที่ 1` | `คิวที่1` | 1 | False | False |
| `เอาคิวที่ 2` / `2 คน` | — | ไม่จับ | False | False |
| `0` / `12` | `0` / `12` | นอกรายการ | False | False |

### A4. จุดที่เรียกใช้

| ที่ | กระทบ |
| --- | --- |
| `ai_agent.py`: `_cancel_booking`, ทางลัด `PENDING_CANCELS`, เส้นทางแท็ก, `confirm_buttons` | แก้ |
| `ai_agent.py` `get_upcoming_booking` ใน guard | ไม่แตะ |
| `main.py`: `_buttons_for` + import | แก้ · `_CONFIRM_BUTTONS` คงเดิม |
| `db.get_upcoming_booking`, `db.cancel_booking` | ไม่แตะ |
| `test_admin_bookings`, `test_claim_failure`, `test_repropose_guard` | ไม่กระทบ |
| `test_fast_path_history`, `test_quick_reply`, `test_production_readiness` | ไม่กระทบ |
| `test_cancel.py` (`_cancel_booking` 8 จุด), `test_sheets_contract.py` (1 จุด) | พัง — ลองบนสำเนาแล้วทั้งแบบ uid บังคับและ uid ค่าเริ่มต้นว่าง |

ไม่ต้องแก้ `Code.gs`

### A5. การออกแบบที่เสนอ (อนุมัติแล้ว ดูหัวข้อ "การอนุมัติส่วน A" ในสเปก)
ข้อความรายการ / เลือกผิด / ยืนยันในขั้นเลือก / เกิน 5 คิว · `PENDING_CANCELS` 2 รูปแบบ · `confirm_buttons` คืน `"cancel_choice"` + `cancel_choice_buttons` · `list_upcoming_bookings(limit=0)` · `cancel_booking_by_uid` · `_cancel_booking` บังคับส่ง uid · DB อ่านล้ม = พฤติกรรมเดิม (`ask_shop_ai` raise → ข้อความระบบขัดข้อง)

วันที่: ตัวอย่างสเปกใช้เดือนย่อ แต่ `_thai_date_display` ให้เดือนเต็ม → อนุมัติ: รายการใช้เต็ม ป้ายใช้ย่อ
ป้ายปุ่ม: เหลือที่ให้ชื่อ 2–3 ตัว ตัดแล้วอ่านเหมือนพิมพ์ผิด → อนุมัติ: ใส่เฉพาะเมื่อครบทั้งชื่อ

### A6. รายการเทสต์ที่เสนอ
ครบตามส่วน B ข้อ 4 + ชื่อคิวนอก 5 อันดับ · คิวที่เลือกถูกยกเลิกไปก่อน · DB อ่านล้ม · P5 — ทำครบใน `test_cancel_choice.py`

### A7. Baseline
ดูตารางข้อ 2 คอลัมน์ "ก่อน"

### P5 — บั๊กที่พบนอกสเปก (มีอยู่บน `main` ก่อนแก้)
ถามยกเลิก → ลูกค้าถามเรื่องอื่น (คำถามยกเลิกยังค้าง) → มีร่างจองใหม่ → "ยืนยัน" ⇒ ยกเลิกคิวเก่า และร่างใหม่ถูกทิ้ง · อนุมัติให้รวมใน task นี้ และแก้แล้ว
