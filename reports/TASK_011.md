# รายงาน TASK_011 — บันทึกประวัติแชตตอนยืนยันจอง/ยกเลิก

Branch: `task-011-fast-path-history` · สเปก: `tasks/TASK_011_fast_path_history.md`

## สรุป

- โค้ดตามข้อ 1–4 ทำแล้ว · เทสต์ทุกไฟล์ exit 0 หลังแก้เทสต์เดิม 1 ไฟล์ตามที่อนุมัติ (ดูหัวข้อถัดไป)
- รอคนตรวจ (Claude อีก session) ก่อน merge
- พิสูจน์ด้วยเทสต์บนเครื่องเท่านั้น **ยังไม่พิสูจน์บน LINE จริง**

## เทสต์เดิมที่แก้ และข้อที่ส่วน A ประเมินผิด

**ส่วน A ประเมินผิด** ว่า "ไม่ต้องแก้เทสต์เดิม" เพราะตอนนั้นลองกับ `_MSG_DUPLICATE_CUSTOMER`
เมื่อเงื่อนไขอนุมัติเปลี่ยนเป็น `_MSG_ALREADY_BOOKED` ผมไม่ได้ลองซ้ำก่อนเขียนโค้ด จึงเพิ่งเจอตอนรันเทสต์หลังแก้

`test_repropose_guard.py` หัวข้อ 9 ทำ จอง → "ยืนยัน" → "ยืนยัน" และคาดว่าครั้งที่สองได้ `_MSG_DUPLICATE_CUSTOMER`
หลังแก้โค้ด ครั้งที่สองได้ `_MSG_ALREADY_BOOKED` จึงล้ม 3 ข้อ (`history/*: duplicate reply`)

**ที่แก้ (Human Lead อนุมัติ):** patch `_record_commit_turn` เฉพาะตอน `book()` ใน loop หัวข้อ 9 พร้อมคอมเมนต์ 1 บรรทัด · assertion เดิมไม่เปลี่ยน

**เหตุผล:** หัวข้อ 9 มีไว้ทดสอบว่าร่างที่กู้จากแท็กดิบไม่สร้างแถวที่ 2 · เส้นทางนั้นยังเกิดได้เมื่อบันทึกประวัติไม่สำเร็จ
(แท็กดิบยังเป็นข้อความล่าสุด) การ patch จำลองกรณีนี้จึงคงการทดสอบเดิมไว้ · กรณีบันทึกสำเร็จอยู่ใน `test_fast_path_history.py`

## ส่วน A — ผลสำรวจ (ก่อนแก้ บน `main`)

### A1. สถานะ git
`git pull` แล้ว อยู่บน `main` ตรงกับ `origin/main` ไม่มีไฟล์ค้าง · commit ล่าสุด `docs(tasks): add TASK_011 fast-path history spec`

### A2. ต้นเหตุและทุก `return` ใน `ask_shop_ai`
จำลองบน `main`: จอง → "ยืนยัน" → ประวัติจบที่แท็ก `[BOOKING_DRAFT]` และข้อความถัดไป AI ไม่เห็นการยืนยัน · ทางลัดยกเลิกเป็นแบบเดียวกัน

บรรทัดตามโค้ดก่อนแก้ใน `ai_agent.py`

| เส้นทาง | บรรทัด | บันทึกประวัติ | ควรบันทึกไหม |
| --- | --- | --- | --- |
| ทางลัดยืนยันยกเลิก | 2107 | ไม่ | ควร (บั๊ก) |
| ไม่ยกเลิก | 2113 | ใช่ | คงเดิม |
| ทางลัดยืนยันจอง | 2121 | ไม่ | ควร (บั๊ก) |
| "ยืนยัน" แต่ไม่มีร่าง | 2126 | ไม่ | ไม่ควร ไม่มีอะไรเปลี่ยน |
| AI ล่มทุกเจ้า | 2270 | ไม่ | ไม่ควร เป็นข้อความชั่วคราว |
| ยกเลิกแต่ไม่พบนัด / ถามยืนยันยกเลิก | 2282, 2293 | ใช่ | คงเดิม |
| สรุปการจอง / ข้อมูลไม่ถูกต้อง | 2353 | ใช่ | คงเดิม (เก็บข้อความดิบที่มีแท็กไว้กู้ร่าง) |
| AI ส่ง `[BOOKING_CONFIRM]` | 2387 | บันทึกผิดข้อความ (บันทึกก่อนจองจริง) | ควร |
| ขอให้พิมพ์ข้อมูลใหม่ / คำตอบปกติ | 2415, 2419 | ใช่ | คงเดิม |

ข้อความ rate limit และข้อความระบบขัดข้องอยู่ใน `main.py` จึงไม่เกี่ยวกับงานนี้

### A3. ผล guard (ผู้ใช้มีคิวบันทึกแล้ว · โค้ดก่อนแก้)

| ประโยคที่ AI ตอบ | ผล |
| --- | --- |
| คิวของคุณออมบันทึกเรียบร้อยแล้วค่ะ | ผ่าน |
| จองไว้แล้วนะคะ วันที่ 18 เวลา 13:00 | ผ่าน |
| ระบบบันทึกคิวแล้วค่ะ | ผ่าน |
| บันทึกแล้วค่ะ | ผ่าน |
| ใช่ค่ะ คิวของคุณออมบันทึกไว้ในระบบแล้วค่ะ | ผ่าน |
| บันทึกคิวเรียบร้อยแล้วค่ะ | ถูกบล็อก |
| บันทึกการจองคิวเรียบร้อยแล้วค่ะ | ถูกบล็อก |
| จองเรียบร้อยแล้วค่ะ | ถูกบล็อก |
| คิวถูกบันทึกแล้วค่ะ | ถูกบล็อก |
| ยืนยันนัดแล้วค่ะ | ถูกบล็อก |

3 ประโยคตัวอย่างในสเปกไม่ถูกบล็อก แต่ประโยคที่ซ้ำกับข้อความบันทึกสำเร็จถูกบล็อก จึงต้องแก้

### A4. ผลกับ TASK_009
ลองแบบที่เสนอ: AI (mock) เรียกเครื่องมือจองซ้ำ → ไม่มีร่างใหม่ ไม่มีปุ่ม

### A5. การออกแบบที่เสนอ
1. ฟังก์ชันร่วม `_record_commit_turn`
2. เส้นทาง `[BOOKING_CONFIRM]` บันทึกหลังจอง
3. "ยืนยัน" ซ้ำหลังจองสำเร็จ: เสนอตอบ `_MSG_DUPLICATE_CUSTOMER`
4. ข้าม guard ข้ออ้างบันทึกเมื่อมีคิวในอนาคตและไม่มีร่างรอยืนยัน · อ่าน DB ล้ม = บล็อก

### A6. Baseline
ดูตารางผลเทสต์ด้านล่าง

## คำอนุมัติส่วน A (ข้อความจาก Human Lead)

> ส่วน A ผ่านการตรวจแล้ว อนุมัติข้อ 1–4 รวมส่วนเกินสเปกทั้งหมด โดยมีเงื่อนไข:
>
> ข้อ 1 _record_commit_turn — อนุมัติตามเสนอ
> - ใช้กับทางลัดยืนยันจอง ทางลัดยืนยันยกเลิก และเส้นทาง [BOOKING_CONFIRM]
>
> ข้อ 2 เส้นทาง [BOOKING_CONFIRM] — อนุมัติ: ย้ายการบันทึกประวัติไปหลังจอง ใช้ฟังก์ชันเดียวกัน
>
> ข้อ 3 "ยืนยัน" ซ้ำหลังจองสำเร็จ — อนุมัติ แต่แก้ 1 จุด:
> - ตอบ _MSG_ALREADY_BOOKED (จาก TASK_009) ห้ามใช้ _MSG_DUPLICATE_CUSTOMER
>   เหตุผล: _MSG_DUPLICATE_CUSTOMER บอกว่า "เจ้าหน้าที่จะติดต่อกลับ" ซึ่งไม่จริงเมื่อร้านยังไม่ตั้ง ADMIN_IDS
> - ตรวจ "ข้อความล่าสุดของบอทคือบันทึกสำเร็จ" ด้วยการเทียบกับข้อความคงที่ที่โค้ดสร้าง (prefix ของข้อความบันทึกสำเร็จ) ห้ามใช้ regex เดาจากคำ
> - เทสต์: กดยืนยัน 2 ครั้งติดกัน (จำลองกดปุ่มซ้ำ) → ครั้งที่ 2 ได้ _MSG_ALREADY_BOOKED ไม่มีแถวที่ 2 ใน DB
>
> ข้อ 4 guard — อนุมัติตามเสนอ (มีคิวในอนาคตที่ยังไม่ยกเลิก และ ไม่มีร่างรอยืนยัน · อ่าน DB ล้ม = บล็อก)
> - log ทุกครั้งที่ข้าม guard: "[shop] booking claim allowed: customer has a saved booking" (ห้าม log ข้อความลูกค้า)
> - จดความเสี่ยงที่เหลือใน HANDOFF_DEV.md ตามที่รายงาน
>
> พฤติกรรมที่เปลี่ยน 2 ข้อ — ยอมรับ · จดใน HANDOFF_DEV.md
> README.md — อนุมัติ
>
> ทำส่วน B บน branch task-011-fast-path-history
> ใส่ผลส่วน A ฉบับเต็ม (รวมตาราง return และตาราง guard) และคำตอบนี้ไว้ใน reports/TASK_011.md
> push branch แล้วหยุด ห้าม merge เข้า main

## ส่วน B — สิ่งที่แก้

`ai_agent.py`
- `_record_commit_turn` เรียกจากทางลัดยืนยันจอง ทางลัดยืนยันยกเลิก และเส้นทาง `[BOOKING_CONFIRM]`
- "ยืนยัน" ซ้ำ: เทียบคำตอบล่าสุดกับส่วนคงที่ของ `_MSG_OK_CUSTOMER` → `_MSG_ALREADY_BOOKED`
- `_has_saved_booking_without_draft` + พารามิเตอร์ `claim_backed` ของ `_guard_risky_reply`

ไม่ได้แตะ prompt, `db.py`, `main.py`, `config.py`, `sheets_service.py`, `shop_env.py`, `apps_script/`, `_commit_booking`, `_cancel_booking`, `claim_booking`, `confirm_buttons` และเทสต์เดิม ยกเว้น `test_repropose_guard.py` ตามที่อนุมัติ

## 1. `git show --stat` ทุก commit

```
fix(ai_agent): save chat history on fast-path confirm and cancel
 ai_agent.py | 28 +++++++++++++++++++++++++++-
 1 file changed, 27 insertions(+), 1 deletion(-)

fix(ai_agent): allow true booking claims when the customer has a saved booking
 ai_agent.py | 27 ++++++++++++++++++++++++---
 1 file changed, 24 insertions(+), 3 deletions(-)

test(ai_agent): cover fast-path chat history
 test_fast_path_history.py | 309 ++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 309 insertions(+)

docs(handoff): record fast-path history
 HANDOFF_DEV.md | 26 ++++++++++++++++++++++++++
 1 file changed, 26 insertions(+)

docs(readme): mention that booking and cancel results are remembered
 README.md | 1 +
 1 file changed, 1 insertion(+)

test(ai_agent): keep the raw-tag recovery case in repropose guard tests
 test_repropose_guard.py | 4 +++-
 1 file changed, 3 insertions(+), 1 deletion(-)
```

commit ของรายงานนี้ดูด้วย `git log --stat -1`

## 2. ผลเทสต์

`python --version` = Python 3.13.3 · Node v26.14.0 · **ยังไม่ได้รันบน 3.11** (เครื่องนี้ไม่มี)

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
| test_fast_path_history.py | (ยังไม่มี) | 0 |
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
| apps_script/test_code.js | 0 | 0 |

คอลัมน์ "หลัง" รันใหม่ทุกไฟล์หลังแก้เทสต์เดิม · ก่อนแก้เทสต์เดิม `test_repropose_guard.py` ได้ exit 1

`test_repropose_guard.py`: `TOTAL: 106 checks, 0 failed`

`test_fast_path_history.py`: `TOTAL: 60 checks, 0 failed` · เมื่อรันกับโค้ด `main` ข้อเรื่องประวัติแชตล้ม แล้วสคริปต์หยุดด้วย `IndexError`

## 3. สิ่งที่เบี่ยงจากสเปก

1. เส้นทาง `[BOOKING_CONFIRM]`, "ยืนยัน" ซ้ำ, เงื่อนไข "ไม่มีร่างรอยืนยัน", `README.md` — อนุมัติแล้ว
2. **"ยืนยัน" ซ้ำตอบ `_MSG_ALREADY_BOOKED` เฉพาะเมื่อ `_looks_like_confirm` ผ่านด้วย** — เข้มกว่าที่อนุมัติ ไม่อย่างนั้น "ยืนยันยกเลิก" หลังจองจะได้คำตอบว่าคิวบันทึกแล้ว
3. **แก้เทสต์เดิม `test_repropose_guard.py`** (สเปกห้ามแก้ถ้าไม่หยุดรายงานก่อน) — หยุดรายงานแล้ว และอนุมัติแล้ว

## 4. สิ่งที่ยังไม่พิสูจน์ และข้อจำกัด

ยังไม่พิสูจน์
- พฤติกรรมบน LINE จริง และกับโมเดลจริง
- Python 3.11

ข้อจำกัด (เพิ่มเติมจาก `HANDOFF_DEV.md` หัวข้อ TASK_011)
- พิมพ์ "โอเค" หลังจอง (AI ตอบ) แล้วพิมพ์ "ยืนยัน" จะได้ `_MSG_NO_DRAFT` เพราะคำตอบล่าสุดไม่ใช่ข้อความบันทึกสำเร็จแล้ว
- ถ้าบันทึกประวัติล้ม "ยืนยัน" ซ้ำจะได้ `_MSG_DUPLICATE_CUSTOMER` แบบเดิม

## สิ่งที่ Human Lead ต้องทำ

ก่อน merge: ให้ Claude อีก session ตรวจ branch

หลัง merge
- ไม่มี env ใหม่ และไม่ต้องวาง `Code.gs` ใหม่
- ทดสอบบน LINE ด้วย Claude:
  1. จอง → กด ✅ ยืนยันจอง → บันทึก
  2. ถาม "คิวของฉันบันทึกแล้วใช่ไหม" → ต้องตอบว่าบันทึกแล้ว พร้อมวันเวลาที่ถูก
  3. พิมพ์ "ยืนยัน" อีกครั้งทันทีหลังจองคิวใหม่ → ได้ข้อความว่าบันทึกแล้ว ชีตไม่มีแถวเพิ่ม
  4. "ขอยกเลิกคิว" → กด ✅ ยืนยันยกเลิก → ถาม "ยกเลิกแล้วใช่ไหม" → ต้องตอบว่ายกเลิกแล้ว
