# รายงาน TASK_013 — AI ส่งแท็กยกเลิกผิดจังหวะ

Branch: `task-013-cancel-intent-guard` · สเปก: `tasks/TASK_013_cancel_intent_guard.md`

## สรุป

- ทำส่วน B ตามสเปกและคำอนุมัติส่วน A (ข้อเสนอ 3 ข้อ + เงื่อนไข 2 ข้อ) · เทสต์ทุกไฟล์ exit 0
- รอคนตรวจ (Claude อีก session) ก่อน merge · **ก่อน merge ต้องรัน `smoke_cancel_prompt.py` ด้วย key จริง**
- พิสูจน์ด้วยเทสต์บนเครื่องเท่านั้น (AI / ชีต / LINE เป็น mock) **ยังไม่พิสูจน์กับ AI จริงและบน LINE จริง**

## เรื่องที่ Human Lead ควรรู้ก่อน merge

ข้อความตอนไม่พบนัด (ตามถ้อยคำที่อนุมัติ) ชวนลูกค้า "แจ้งชื่อและวันที่จองมาได้เลย" แต่**บอทยังค้นคิวจากชื่อ/วันที่ไม่ได้**
ข้อความถัดไปจะไปที่ AI ตามปกติ และข้อความนี้ไม่ได้แจ้งแอดมิน · จดใน `HANDOFF_DEV.md` แล้ว · ยังไม่ได้แก้ (นอกสเปก)

## 1. `git show --stat` ทุก commit

```
fix(ai_agent): tell the AI to tag cancel requests and not status questions
 ai_agent.py | 3 ++-
 1 file changed, 2 insertions(+), 1 deletion(-)

fix(ai_agent): ignore the cancel tag on a status question
 ai_agent.py | 57 +++++++++++++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 57 insertions(+)

fix(ai_agent): ask again when a number answers a list the AI wrote
 ai_agent.py | 6 ++++++
 1 file changed, 6 insertions(+)

test(ai_agent): cover cancel intent
 test_cancel_intent.py | 311 ++++++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 311 insertions(+)

chore(demo): smoke test for the cancel prompt
 smoke_cancel_prompt.py | 126 +++++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 126 insertions(+)

docs(handoff): record cancel intent guard
 HANDOFF_DEV.md | 45 +++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 45 insertions(+)

docs(readme): describe the cancel status question and its smoke test
 README.md | 4 ++++
 1 file changed, 4 insertions(+)
```

commit ของรายงานนี้ดูด้วย `git log --stat -1`

## 2. ผลเทสต์

`python --version` = Python 3.13.3 · Node v26.14.0 · **ไม่ได้รันบน 3.11**

| ไฟล์ | ก่อน (exit) | หลัง (exit) |
| --- | --- | --- |
| test_admin_bookings.py | 0 | 0 |
| test_booking.py | 0 | 0 |
| test_cancel.py | 0 | 0 |
| test_cancel_choice.py | 0 | 0 |
| test_cancel_intent.py | (ยังไม่มี) | 0 |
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

ไม่ได้แก้เทสต์เดิม

`test_cancel_intent.py`: `TOTAL: 69 checks, 0 failed`

ถอดการแก้ออกบนสำเนานอก repo เพื่อดูว่าเทสต์จับได้:

| ถอดอะไร | ผล |
| --- | --- |
| ตัวกันคำถามสถานะ | `69 checks, 12 failed` — รวมข้อ "พิมพ์ยืนยันแล้วคิวที่ยังต้องการถูกยกเลิก" |
| ประโยคนำหน้าตอนพิมพ์ตัวเลข | `69 checks, 2 failed` |

smoke (ไม่มี key จริง):

| การรัน | ผล |
| --- | --- |
| ไม่มี key | `SKIP: no key` · exit 0 |
| Claude ปลอมที่ตอบถูก | `7 rounds, 0 failed` · exit 0 |
| Claude ปลอมที่ใส่แท็กทุกครั้ง | `7 rounds, 3 failed` (status-after-cancel) · exit 1 |
| Claude ปลอมที่ไม่ตอบ | `7 rounds, 7 failed` (no answer) · exit 1 |

## Diff ของ prompt

ก่อน
```
- หากลูกค้าเปลี่ยนใจหรือยกเลิกการจองคิว ให้ตอบรับอย่างสุภาพและแนบแท็ก [CANCEL_BOOKING] ไว้บรรทัดสุดท้าย
```
หลัง
```
- หากลูกค้าต้องการยกเลิกคิว (รวมถึงบอกว่าไม่ไปแล้ว) ให้ตอบรับสั้น ๆ และแนบแท็ก [CANCEL_BOOKING] ไว้บรรทัดสุดท้ายทันที แม้ลูกค้ามีหลายคิว ห้ามแสดงรายการคิวเองหรือถามว่าจะยกเลิกคิวไหน ระบบจะให้ลูกค้าเลือกเอง
- หากลูกค้าแค่ถามสถานะ (เช่น ยกเลิกแล้วใช่ไหม, คิวยังอยู่ไหม, จองแล้วหรือยัง) ห้ามใส่แท็ก [CANCEL_BOOKING] ให้ตอบจากประวัติการสนทนา
```
system instruction ส่วนที่เหลือเท่ากับบน `main` ทั้งร้านที่เปิดและปิดระบบจอง (เทียบ SHA-256 · อยู่ในเทสต์)

## ข้อความจริงที่ระบบสร้าง (จาก output เทสต์ · ข้อมูลสมมติ)

คำถามสถานะ มีคิว:
```
ตอนนี้คุณมีนัดหมายที่ยังไม่ยกเลิก 1 คิวค่ะ:

• พลอย · ทาสีเจล · 16 ธันวาคม พ.ศ. 2569 เวลา 13:00

หากต้องการยกเลิกคิว พิมพ์ "ขอยกเลิกคิว" ได้เลยค่ะ
```
ไม่พบคิว (ตรงตามเงื่อนไขอนุมัติ เทสต์เทียบทั้งข้อความ):
```
ระบบไม่พบนัดหมายที่ยังไม่ยกเลิกค่ะ หากเคยจองไว้ก่อนหน้านี้ แจ้งชื่อและวันที่จองมาได้เลยนะคะ
```
ตัวเลขล้วน + 2 คิว:
```
กรุณาเลือกคิวจากรายการนี้อีกครั้งนะคะ

คุณมีนัดหมายที่ยังไม่ยกเลิก 2 คิวค่ะ:

1) เอม · ทาสีเจล · 22 ธันวาคม พ.ศ. 2569 เวลา 10:00
2) บีม · ทาสีเจล · 22 ธันวาคม พ.ศ. 2569 เวลา 16:00

ต้องการยกเลิกคิวไหนคะ กดปุ่มด้านล่าง หรือพิมพ์หมายเลขคิว
```

## 3. สิ่งที่เบี่ยงจากสเปก

อนุมัติแล้วในส่วน A
1. คำถามต้องติดหลัง `แล้ว` · ยกเว้นข้อความที่มี `ถ้ายัง`
2. เพิ่ม `ยังอยู่ไหม` ในตัวกัน
3. กฎ prompt ใช้ "รวมถึงบอกว่าไม่ไปแล้ว" แทน "เปลี่ยนใจ"
4. ข้อความตอนไม่พบคิวใช้ถ้อยคำในเงื่อนไขอนุมัติ

ตัดสินใจตอนเขียน
- เทสต์เทียบ prompt ด้วย hash ของส่วนที่เหลือ ⇒ task ที่ตั้งใจแก้ prompt ส่วนอื่นต้องอัปเดตค่า `BEFORE_BOOKING_*`

## 4. สิ่งที่ยังไม่พิสูจน์ และข้อจำกัด

ยังไม่พิสูจน์
- โมเดลจริงทำตามกฎใหม่หรือไม่ (ยังไม่ได้รัน smoke ด้วย key จริง)
- พฤติกรรมบน LINE จริง
- Gemini / Groq กับกฎใหม่ (smoke ครอบเฉพาะ Claude) · แถวบุคลิกในชีตจริง
- Python 3.11

ข้อจำกัด: ดู `HANDOFF_DEV.md` หัวข้อ TASK_013

## สิ่งที่ Human Lead ต้องทำ

ก่อน merge
1. ให้ Claude อีก session ตรวจ branch
2. รัน smoke ด้วย key จริง ต้องได้ `TOTAL: 7 rounds, 0 failed` และส่งผลพร้อมคำขอตรวจ
   ```powershell
   $env:ANTHROPIC_API_KEY = Read-Host -Prompt "ANTHROPIC_API_KEY"
   .\.venv\Scripts\python.exe smoke_cancel_prompt.py
   Remove-Item Env:ANTHROPIC_API_KEY
   ```

หลัง merge
- Render deploy เอง (ล้าง SQLite) · ไม่มี env ใหม่ · ไม่ต้องวาง `Code.gs` ใหม่
- ทดสอบบน LINE ตามหัวข้อ "หลัง merge" ในสเปก
- ค้นแท็บ ข้อมูลร้าน หาคำว่า `จองให้เพื่อน` / `ผู้จอง` (หัวข้อ A5)

## ส่วน A — ผลสำรวจฉบับเต็ม (ก่อนแก้ บน `main`)

### A1. สถานะ git
`## main...origin/main` ไม่มีไฟล์ค้าง · commit ล่าสุด `docs(tasks): TASK_013 cancel intent guard` (หลัง merge TASK_012)

### A2. ต้นเหตุ
- Prompt: `booking_rule` ใน `ask_shop_ai` มีกฎยกเลิกบรรทัดเดียว ไม่บอกว่าระบบทำรายการให้ และไม่แยกคำถามสถานะ
- เส้นทางแท็ก `[CANCEL_BOOKING]` เชื่อแท็กเสมอ ไม่ดูข้อความลูกค้า

รันจริง (AI mock ส่งแท็ก · 1 คิว · `ยกเลิกแล้วใช่ไหมคะ`):
```
พบรายการนัดหมายของคุณค่ะ:

ชื่อลูกค้า: พลอย
เบอร์โทร: 0800000000
บริการ: ทาสีเจลมือ (สีพื้น)
วัน-เวลา: 20 ธันวาคม พ.ศ. 2569 13:00

หากต้องการยกเลิกนัดนี้ กดปุ่ม "ยืนยันยกเลิก" ด้านล่าง หรือพิมพ์คำว่า "ยืนยัน" นะคะ
is _MSG_CANCEL_ASK_CONFIRM: True
PENDING_CANCELS set: True
buttons: 'cancel'
```
อ่าน DB ล้มบนเส้นทางแท็ก: `ask_shop_ai` raise · `PENDING_CANCELS` ไม่ถูกตั้ง · `main._process_user_text` ตอบข้อความระบบขัดข้องและแจ้งแอดมิน (ถ้าเปิด `ALERT_ON_ERROR`)

### A3. ตัวตรวจคำถามสถานะ (ผลรันจริง)

แบบกว้าง (`แล้ว` ตามด้วยคำถามที่ตำแหน่งใดก็ได้) จับ `ไม่ไปแล้ว ยกเลิกได้ไหมคะ` เป็นคำถามสถานะ จึงเสนอให้คำถามติดหลัง `แล้ว`

| ข้อความ | ต้องเป็น | ได้ (แบบที่อนุมัติ) |
| --- | --- | --- |
| `ยกเลิกแล้วใช่ไหมคะ` · `ยกเลิกให้แล้วใช่มั้ย` · `ยกเลิกหรือยังคะ` · `ยกเลิกแล้วหรอ` · `คิวยกเลิกแล้วยัง` · `ยกเลิกแล้ว?` | สถานะ | ถูกทุกแถว |
| `ขอยกเลิกคิวค่ะ` · `ยกเลิกคิวได้ไหมคะ` · `ขอยกเลิกได้มั้ย` · `ยกเลิกคิวของมะปรางได้ไหม` · `ไม่ไปแล้ว ยกเลิกให้หน่อย` · `เปลี่ยนใจแล้วค่ะ ขอยกเลิก` | ไม่ใช่ | ถูกทุกแถว |
| `จองแล้วหรือยังคะ` · `ยกเลิกเรียบร้อยแล้วใช่ไหมครับ` · `ยกเลิกแล้วใช่รึเปล่า` · `ยกเลิกแล้วใช่ป่ะ` · `ยกเลิกไปแล้วใช่มั๊ยคะ` · `ยกเลิกแล้วใช่?` · `คิวยังอยู่ไหมคะ` | สถานะ | ถูกทุกแถว |
| `ไม่ไปแล้ว ยกเลิกได้ไหมคะ` · `เปลี่ยนใจแล้ว ขอยกเลิกได้มั้ย` · `ยกเลิกเลยแล้วกันได้ไหม` · `ไม่ว่างแล้ว ยังไงยกเลิกให้หน่อย` · `ยกเลิกยังไงคะ` · `ยังไม่ยกเลิกให้อีกหรือยังไง ยกเลิกเลย` · `ยกเลิกแล้วใช่ไหม ถ้ายังช่วยยกเลิกให้หน่อย` · `ยกเลิกให้หรือยัง ถ้ายังรบกวนยกเลิกด้วย` | ไม่ใช่ | ถูกทุกแถว |
| `ยกเลิกสำเร็จไหมคะ` · `ยกเลิกได้ยังคะ` · `คิวของฉันถูกยกเลิกไหม` | สถานะ | **แยกไม่ได้** (พึ่ง prompt · มีขั้นยืนยันกันไว้) |
| `คิวยังอยู่ไหมคะ ขอยกเลิกด้วย` | ไม่ใช่ | **แยกไม่ได้** (ลูกค้าได้รายการ ต้องพิมพ์ขอยกเลิกอีกครั้ง) |

### A4. ถ้อยคำที่เสนอ
กฎ prompt 2 บรรทัด ข้อความสถานะ และประโยคนำหน้า ตามตัวอย่างข้างบน · ข้อความตอนไม่พบคิวที่เสนอในส่วน A ถูกเปลี่ยนตามเงื่อนไขอนุมัติ

`_CANCEL_CHOICE_RE` จับ `1`, `๑`, `คิวที่ 2`, `ข้อ 2ค่ะ`, `ยกเลิกคิว 2`, `1)` · ไม่จับ `เอาคิวที่ 2`, `2 คน`

### A5. ที่มาของหมายเหตุ "จองให้เพื่อน" (นอก scope · ไม่ได้แก้)
- system instruction ที่จับจากการรันไม่มีคำว่า `เพื่อน` / `ผู้จอง` / `ผู้รับบริการ`
- ไม่พบข้อความหมายเหตุนี้ในโค้ดและ `demo-data`
- น่าจะ AI เขียนเองลงช่อง `note` ของ `propose_booking`
- **ยังไม่พิสูจน์:** ไม่ได้เปิดแท็บ ข้อมูลร้าน บนชีตจริง
- ทางแก้ที่ลองได้โดยไม่แตะโค้ด: เพิ่มแถว `หมายเหตุการจอง | ใส่เฉพาะคำขอที่ลูกค้าพิมพ์เอง ถ้าไม่มีให้ใส่ -`

### A6. Smoke และเทสต์ที่เสนอ
ทำตามที่เสนอ: `smoke_cancel_prompt.py` (เรียก `ask_shop_ai` ตรง · ครอบ `_call_claude` เพื่อดูแท็กในคำตอบดิบ · ไม่แก้ core) และ `test_cancel_intent.py`

### A7. Baseline
ดูตารางข้อ 2 คอลัมน์ "ก่อน"

ก่อนขออนุมัติได้ลองแก้บนสำเนานอก repo แล้วรันเทสต์เดิม 28 ไฟล์ ไม่มีไฟล์ล้ม

## แก้เพิ่มหลังรายงาน — ข้อความตอนไม่พบคิว

commit `fix(ai_agent): do not ask for details the bot cannot look up`

ข้อความเดิมชวนให้แจ้งชื่อ/วันที่ แต่บอทค้นคิวจากข้อมูลนั้นไม่ได้ · เปลี่ยน `_MSG_CANCEL_STATUS_NONE` เป็น:
```
ระบบไม่พบนัดหมายที่ยังไม่ยกเลิกในตอนนี้ค่ะ หากต้องการจองคิวใหม่ แจ้งได้เลยนะคะ
```
ข้อความนี้**แทน**ถ้อยคำเดิมในหัวข้อ "เรื่องที่ Human Lead ควรรู้ก่อน merge", "ข้อความจริงที่ระบบสร้าง" และ "สิ่งที่เบี่ยงจากสเปก" ข้อ 4

แก้: `ai_agent.py` (ค่าคงที่ตัวเดียว) · `test_cancel_intent.py` (ข้อความที่เทียบ) · `HANDOFF_DEV.md` (ข้อจำกัด Render Free)

ผลเทสต์หลังแก้ (Python 3.13.3 · Node v26.14.0 · ไม่ได้รันบน 3.11)

| ไฟล์ | exit |
| --- | --- |
| test_admin_bookings.py | 0 |
| test_booking.py | 0 |
| test_cancel.py | 0 |
| test_cancel_choice.py | 0 |
| test_cancel_intent.py | 0 (69 checks, 0 failed) |
| test_capacity.py | 0 |
| test_claim_failure.py | 0 |
| test_claim_race.py | 0 |
| test_claude_provider.py | 0 |
| test_commits.py | 0 |
| test_commit_validation.py | 0 |
| test_config.py | 0 |
| test_confirm.py | 0 |
| test_dates.py | 0 |
| test_db_slot.py | 0 |
| test_draft_safety.py | 0 |
| test_fast_path_history.py | 0 |
| test_guard.py | 0 |
| test_health.py | 0 |
| test_medical_message.py | 0 |
| test_production_readiness.py | 0 |
| test_propose_booking.py | 0 |
| test_propose_fix.py | 0 |
| test_quick_reply.py | 0 |
| test_repropose_guard.py | 0 |
| test_retry_guard.py | 0 |
| test_set_service.py | 0 |
| test_sheets_contract.py | 0 |
| test_shop_settings.py | 0 |
| apps_script/test_code.js | 0 (38 checks) |

ยังไม่พิสูจน์: ข้อความนี้บน LINE จริง · ข้อที่ต้องทำก่อน/หลัง merge เหมือนเดิม (prompt ไม่เปลี่ยนในรอบนี้)
