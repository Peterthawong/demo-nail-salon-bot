# รายงาน TASK_009 — ไม่เสนอจองซ้ำเมื่อคิวเดียวกันบันทึกไปแล้ว

Branch: `task-009-no-repropose-saved-booking` · สเปก: `tasks/TASK_009_no_repropose_saved_booking.md`

## สรุป

- หลังคิวบันทึกแล้ว ถ้า AI ส่งร่างเดิมมาอีก ลูกค้าจะไม่ได้สรุปและปุ่มซ้ำ
- แก้บั๊กที่เจอเพิ่มในส่วน A: ร่างที่กู้จากประวัติแชตทำให้เกิดคิว 2 แถวได้ (อนุมัติเป็นข้อเสนอ 1)
- พิสูจน์ด้วยเทสต์บนเครื่องเท่านั้น **ยังไม่พิสูจน์บน LINE จริง**

## ส่วน A — ผลสำรวจ (ก่อนแก้ บน `main`)

### A1. สถานะ git
อยู่บน `main` ตรงกับ `origin/main` ไม่มีไฟล์ค้าง · commit ล่าสุด `docs(tasks): add TASK_009 repropose guard spec`

หมายเหตุ: Backlog ใน `STATUS.md` ใช้ชื่อ "TASK_009" กับอีกเรื่อง (พิมพ์ "ยืนยัน" ตอนไม่มีร่างแล้วเจอทางตัน) ซึ่งไม่อยู่ในงานนี้

### A2. ต้นเหตุ (บรรทัดตามโค้ดก่อนแก้)
- `ai_agent.py:2252-2274` ใน `ask_shop_ai`: ร่างผ่าน `_validate_propose_draft` แล้วเก็บลง `PENDING_BOOKINGS` (บรรทัด 2261) โดยไม่ดูตาราง `bookings`
- เครื่องมือของ claude / groq / openai / gemini และแท็ก `[BOOKING_DRAFT]` ที่โมเดลพิมพ์เอง กลายเป็นข้อความแท็กแล้วผ่านจุดนี้จุดเดียว
- มีจุดเก็บร่างอีกจุดคือ `_ensure_draft` (`ai_agent.py:643-669`) ซึ่งกู้ร่างจากประวัติแชต

จำลองบั๊กบน LINE ได้ครบ: เสนอ → ยืนยัน → บันทึก → "ขอบคุณ" + เครื่องมือเดิม → สรุปและปุ่มซ้ำ → ยืนยัน → `_MSG_DUPLICATE_CUSTOMER`

### A3. uid
uid จากร่างที่ normalize แล้วเท่ากับ uid ของแถวที่ `_commit_booking` → `claim_booking` เขียน ทดสอบ 5 แบบ (ค่าปกติ · เบอร์มีขีด · เวลา "11.00 น." · ชื่อมีช่องว่างหัวท้าย · มีหมายเหตุ) โดยใช้ `shop_id` ตัวใหญ่ปนเล็ก ตรงทุกแบบ · หมายเหตุไม่อยู่ใน uid

### A4. ค่า status
`pending_sync`, `synced`, `cancelled` — มีแค่ `cancelled` ที่ควรให้เสนอใหม่ · `pending_sync` มี background resync ส่งชีตต่อให้ และลูกค้าได้ข้อความสำเร็จไปแล้ว

### A5. คิวซ้ำ 2 แถว

**เกิดได้อย่างไร**
1. AI เสนอร่างด้วยค่าดิบ เช่น เบอร์ `000-000-0000` · ร่างที่เก็บถูก normalize เป็น `0000000000` แต่ประวัติแชตเก็บแท็ก**ดิบ**
2. ลูกค้ากดยืนยัน → บันทึกด้วย uid ของค่า normalize · เส้นทางนี้ไม่เขียนประวัติแชตใหม่ แท็กดิบจึงยังเป็นคำตอบล่าสุดของโมเดล
3. ลูกค้าพิมพ์คำที่นับเป็นยืนยัน เช่น "โอเค" → `_ensure_draft` กู้ร่างจากแท็กดิบโดยไม่ normalize → `_commit_booking` normalize เฉพาะวันที่และเวลา ไม่ normalize เบอร์และชื่อ
4. uid ต่างจากเดิม → `claim_booking` คืน `new` · `SHOP_CAPACITY=2` จึงรับเวลาเดิมได้ → แถวที่ 2 และยิงชีตอีกรอบ

ไม่ต้องมีการเรียก AI ในขั้นที่ 3

**หลักฐานจากการรันจริง** (สคริปต์ชั่วคราว ไม่ commit · รันกับสำเนาโค้ด `main` · DB ชั่วคราว · mock ผู้ให้บริการ AI และ `save_booking_to_sheets`)

| แท็กดิบต่างจากร่างที่เก็บที่ | จำนวนแถวหลัง "โอเค" | ยิงชีตรอบสอง |
| --- | --- | --- |
| วันที่ `dd/mm/yyyy` | 1 | ไม่ |
| เวลา `10.00 น.` | 1 | ไม่ |
| เบอร์มีขีด | **2** | **ใช่** |
| ชื่อมีช่องว่างหัวท้าย | **2** | **ใช่** |

นี่คือการรันบนเครื่อง **ยังไม่เคยเห็นแถวซ้ำแบบนี้บน LINE หรือชีตจริง** และขึ้นกับว่าโมเดลส่งค่าดิบรูปแบบนั้นหรือไม่

### A6. การออกแบบที่อนุมัติ
ข้อเสนอ 1 (normalize ร่างที่กู้), 2 และ 3 (ข้อความตอนข้าม) พร้อมเงื่อนไขของ Human Lead

### A7. Baseline
ดูตารางผลเทสต์ด้านล่าง

## ส่วน B — สิ่งที่แก้

`ai_agent.py`
- `_already_saved(shop_id, user_id, draft)` — เรียกผ่าน `asyncio.to_thread` · อ่าน DB ล้ม = `False` + log warning
- `_reply_when_already_saved(ai_text)` — การตัดสินใจเรื่องข้อความอยู่ที่เดียว
- `_MSG_ALREADY_BOOKED`
- `ask_shop_ai`: เมื่อข้าม ล้างร่าง, ปิด `confirm_requested`, ให้ข้อความไหลผ่าน guard / handover / บันทึกประวัติตามปกติ
- `_ensure_draft`: normalize ร่างที่กู้ด้วย `_validate_propose_draft` ชุดเดียวกับร่างปกติ · ไม่ผ่าน = เก็บแบบเดิม + log warning

ไม่ได้แตะ prompt, `db.py`, `main.py`, `config.py`, `sheets_service.py`, `shop_env.py`, `apps_script/`, `_commit_booking`, `claim_booking`, `_MSG_DUPLICATE_CUSTOMER` และเทสต์เดิม

## 1. `git show --stat` ทุก commit

```
fix(ai_agent): skip re-proposing a booking that is already saved
 ai_agent.py | 69 ++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++-
 1 file changed, 68 insertions(+), 1 deletion(-)

test(ai_agent): cover repropose guard after a saved booking
 test_repropose_guard.py | 295 ++++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 295 insertions(+)

docs(handoff): record repropose guard
 HANDOFF_DEV.md | 19 +++++++++++++++++++
 1 file changed, 19 insertions(+)

docs(readme): mention that saved bookings are not proposed again
 README.md | 1 +
 1 file changed, 1 insertion(+)
```

commit ของรายงานนี้ดูด้วย `git log --stat -1`

## 2. ผลเทสต์

`python --version` = Python 3.13.3 · Node v26.14.0 · **ยังไม่ได้รันบน 3.11** (เครื่องนี้มีแค่ 3.13)

| ไฟล์ | ก่อน (exit) | หลัง (exit) |
| --- | --- | --- |
| test_admin_bookings.py | 0 | 0 |
| test_booking.py | 0 | 0 |
| test_cancel.py | 0 | 0 |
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
| test_guard.py | 0 | 0 |
| test_health.py | 0 | 0 |
| test_medical_message.py | 0 | 0 |
| test_production_readiness.py | 0 | 0 |
| test_propose_booking.py | 0 | 0 |
| test_propose_fix.py | 0 | 0 |
| test_quick_reply.py | 0 | 0 |
| test_repropose_guard.py | (ยังไม่มี) | 0 |
| test_retry_guard.py | 0 | 0 |
| test_set_service.py | 0 | 0 |
| test_sheets_contract.py | 0 | 0 |
| test_shop_settings.py | 0 | 0 |
| apps_script/test_code.js | 0 | 0 |

`test_repropose_guard.py`: `TOTAL: 106 checks, 0 failed`

เมื่อนำไปรันกับโค้ด `main` จะหยุดด้วย `AttributeError` ที่ `_MSG_ALREADY_BOOKED` จึงไม่ใช่การเทียบผลทีละข้อ · หลักฐานพฤติกรรมเดิมคือ A2 และ A5

## 3. สิ่งที่เบี่ยงจากสเปก

1. **normalize ร่างที่กู้ใน `_ensure_draft`** — นอกสเปกเดิม อนุมัติแล้ว (ข้อเสนอ 1)
2. **ข้อความ AI ถูกแทนด้วย `_MSG_ALREADY_BOOKED`** เมื่อมี "ยืนยัน", คำว่าบันทึก/จองแล้ว หรือเบอร์โทร — สเปกเดิมให้ใช้ข้อความ AI เมื่อไม่ว่าง อนุมัติแล้ว (ข้อเสนอ 2, 3)
3. **ขอบเขต "คำที่บอกว่าบันทึก/จองแล้ว"** ผมตีความให้กว้างกว่า guard เดิม: `เรียบร้อย`, `สำเร็จ`, หรือ บันทึก/จอง/ลงคิว/ลงนัด ตามด้วย `แล้ว` · ผลเสียเมื่อจับเกินคือลูกค้าได้ข้อความคงที่แทนข้อความ AI
4. **แก้ `README.md` 1 บรรทัด + commit แยก** — ไม่อยู่ในรายการ commit ของสเปก แต่ `CLAUDE.md` กำหนดเมื่อพฤติกรรมที่ลูกค้าเห็นเปลี่ยน
5. เงื่อนไขเทสต์ "วันที่/เวลาคนละรูปแบบ" ทำแล้ว แต่รูปแบบวันที่/เวลาอย่างเดียวไม่เคยทำให้เกิดแถวที่ 2 (ตาราง A5) จึงเพิ่มกรณีเบอร์มีขีดและแบบรวม ซึ่งเป็นกรณีที่จับบั๊กจริง

## 4. สิ่งที่ยังไม่พิสูจน์ และข้อจำกัด

ยังไม่พิสูจน์
- พฤติกรรมบน LINE จริง และกับโมเดลจริง
- Python 3.11

ข้อจำกัด
- Render Free: DB ว่างหลังหลับ การเช็กจึงไม่ทำงานกับคิวเก่า
- แถวที่เคยบันทึกด้วยค่าดิบก่อนแก้ มี uid ต่างจากค่า normalize การเช็กจะจับไม่เจอ
- เมื่อข้าม ร่างคิวอื่นที่ยังรอยืนยันของลูกค้าคนเดียวกันจะถูกล้างด้วย (ตามสเปก)
- ขอแก้แค่หมายเหตุหลังบันทึกจะถูกข้าม (หมายเหตุไม่อยู่ใน uid)
- พิมพ์ "โอเค"/"ยืนยัน" หลังบันทึก ยังได้ `_MSG_DUPLICATE_CUSTOMER` เหมือนเดิม

## สิ่งที่ Human Lead ต้องทำหลัง merge

- ไม่มี env ใหม่ และไม่ต้องวาง `Code.gs` ใหม่
- ทดสอบบน LINE ด้วย Claude (`DEFAULT_AI_PROVIDER_ORDER=claude,gemini,groq`):
  1. จอง → กด ✅ ยืนยันจอง → บันทึก
  2. พิมพ์ "ขอบคุณมากเลยน้อง" → ต้องไม่ได้สรุปหรือปุ่มอีก · log มี `repropose skipped` (ถ้า AI เรียกเครื่องมือ) หรือไม่มี `draft stored`
  3. จองคิวที่สองคนละเวลา → ได้สรุปพร้อมปุ่มตามปกติ
  4. พิมพ์ "โอเค" หลังบันทึก → ชีตต้องไม่มีแถวเพิ่ม
- ตรวจชีต Demo ว่ามีแถวซ้ำจากการทดสอบก่อนหน้าหรือไม่
