# PROJECT CONTRACT — Demo: Nailly Studio (ร้านทำเล็บสมมติ)

## บริบท
- Repo: demo-nail-salon-bot (Private) สร้างจาก template `ai-chatbot-template`
- จุดประสงค์: Demo ให้ลูกค้าทดลองคุย + อัดคลิปโปรโมต (TikTok / Fastwork) — ไม่ใช่ร้านจริง ไม่มีลูกค้าจริง
- ทีม: Human Lead (ตัดสินใจ + deploy) · DeepSeek (เขียนโค้ดตาม task) · Claude (เขียนสเปก + ตรวจโค้ดก่อน merge)
- Repo คลินิก (`ai-chatbot-template`) เป็นต้นฉบับ — repo นี้ห้ามย้อนไปแก้ต้นฉบับ

## หลักการที่ห้ามละเมิด (NON-NEGOTIABLE)
1. AI ห้ามเขียน DB โดยตรง — emit JSON intent เท่านั้น
2. ห้าม UPDATE/DELETE ใน appointment_commits — append-only
   ยกเว้น `db.purge_shop()` ที่ลบข้อมูลทั้งร้านตามคำขอหรือนโยบายความเป็นส่วนตัว (TASK_014) — โค้ดอื่นยังห้ามเหมือนเดิม
3. ทุก write ผ่าน BookingEngine.push() + validator เท่านั้น
4. ถ้า RAG ไม่มี source → handover to admin (ห้ามเดา)
5. **Demo ปรับที่ข้อมูลและ config ก่อนเสมอ** — ข้อมูลร้าน (Google Sheet / STATIC_KNOWLEDGE), `.env`,
   `services` duration ผ่าน `set_service_duration.py` · ห้ามแก้ core (`ai_agent.py`, `db.py`, `main.py`,
   `sheets_service.py`, `config.py`) เพื่อให้ Demo ดูดี ถ้าจำเป็นต้องแก้ core → ขออนุญาต Human Lead ก่อน
6. **ห้ามใช้ทรัพยากรของคลินิก** — LINE OA, LINE token/secret, Google Sheet, Apps Script URL, `APPS_SCRIPT_SECRET`
   และไฟล์ฐานข้อมูลต้องแยกจากคลินิกทั้งหมด
7. **ห้าม commit ความลับ** — `.env` จริง, token, API key ห้ามเข้า git (มีแค่ `.env.example` ที่เป็นค่าตัวอย่าง)
8. **ข้อมูลใน Demo ต้องเป็นข้อมูลสมมติ** — ห้ามชื่อ เบอร์ หรือ LINE userId ของคนจริงใน test, ชีต, คลิป หรือเอกสาร

## ค่าที่ Demo นี้ตั้งต่างจากคลินิก (ห้ามเปลี่ยนโดยไม่ขอ)
- `PRICE_GUARD_MODE=warn` — Demo ต้องตอบราคาได้ (ถ้า `block` บอทจะไม่บอกราคาเลย)
- `KNOWLEDGE_CACHE_TTL=0` — แก้ชีตแล้วบอทเห็นทันที (ใช้อัดคลิป) · ใช้กับ Demo เท่านั้น
- `SHOP_CAPACITY=2` (ช่าง 2 คน) · `DEFAULT_SERVICE_MINUTES=60`
- `MEDICAL_GUARD_MODE` คงค่าเริ่มต้น (block) — ร้านเล็บไม่ควรวินิจฉัยหรือแนะนำยาเหมือนกัน

## การรับแก้บั๊กจาก template (ต้นฉบับ)
- repo ที่สร้างจาก template ไม่รับอัปเดตอัตโนมัติ
- แก้บั๊ก core ที่ต้นฉบับก่อน แล้วค่อยดึงมา repo นี้ทีละ commit (`git cherry-pick`) — ห้าม merge ทั้งก้อน
- ทุกครั้งที่ดึงมา ต้องรัน test ทั้งหมดใน repo นี้ซ้ำ และบันทึกใน HANDOFF_DEV.md ว่าดึง commit ไหนมา

## สิ่งที่ห้ามทำ (ANTI-SCOPE)
- ห้าม refactor นอก module ที่ระบุใน task
- ห้ามเพิ่ม dependency ใหม่โดยไม่ขออนุญาต
- ห้ามเขียน abstraction layer "เผื่ออนาคต"
- ห้ามลบ test เดิม (ย้ายได้เท่านั้น)
- ห้ามเพิ่มฟีเจอร์ที่ไม่มีสเปกใน `tasks/` ที่ Human Lead อนุมัติ (ดู "ฟีเจอร์ใหม่" ด้านล่าง)

## ฟีเจอร์ใหม่ (แก้ 15 ธ.ค. 2026)
- **ฟีเจอร์ใหม่ทำใน repo นี้ได้** เมื่อมีสเปกใน `tasks/` — ไม่ต้องทำที่ `ai-chatbot-template` ก่อนแล้ว (คลินิก suspend · repo นี้คือฐานของร้านจริงต่อจากนี้)
- **Admin Mode ผ่านแชต LINE** (TASK_015–017): อนุญาตไฟล์ใหม่ `admin_mode.py` · ข้อ 1 ยังบังคับ — AI ในโหมดร้านคืน JSON intent เท่านั้น ไม่เห็นข้อมูลคิว และข้อความของ AI ไม่ถึงแอดมินโดยตรง · **ทุกการเขียนจากโหมดร้านต้องให้แอดมินกดยืนยันก่อน** · core ที่แตะได้ต่อ task ตามที่สเปกระบุ
- ชีตเป็นเครื่องมือหลังบ้านของทีม — เจ้าของร้านไม่ใช้ชีต ⇒ ฟีเจอร์สำหรับเจ้าของร้านต้องใช้ได้จาก LINE อย่างเดียว

## Definition of Done (ทุก task)
- [ ] รัน `test_*.py` ทุกไฟล์ด้วย `python` แล้วผ่าน (ไฟล์ทดสอบเป็นสคริปต์ธรรมดา ไม่ได้ใช้ pytest — ดู README) ·
      ไฟล์ที่ล้มเพราะข้อจำกัดเดิมที่บันทึกไว้ใน HANDOFF_DEV.md ให้ระบุชื่อไฟล์และเหตุผล
- [ ] มี unit test ครอบ reject reason ใหม่ (ถ้ามี)
- [ ] Commit message ตาม pattern: feat(module): / test(module): / fix(module): / docs(module): / chore(demo):
- [ ] ไม่มี print() — ใช้ logging เท่านั้น
- [ ] อัปเดต HANDOFF_DEV.md ถ้าเปลี่ยน interface หรือ config ของ Demo
- [ ] ทดลองคุยกับ LINE OA Demo จริงอย่างน้อย 1 รอบหลัง deploy (ถาม FAQ 1 ข้อ + จองคิว 1 ครั้ง + ถามเรื่องที่ไม่มีข้อมูล 1 ข้อ)

## รูปแบบการตอบกลับ
- ถ้า task ไม่ชัด → ถามก่อน ห้ามเดา
- ถ้าต้องแตะไฟล์นอก scope → ขออนุญาตก่อน
- ถ้าเจอ bug นอก scope → บันทึกใน HANDOFF_DEV.md ห้ามแก้เอง
- ส่งงานให้ตรวจ: แนบ `git show --stat HEAD` + ผล test จริง (ไม่สรุปเอง)

## บทเรียนจาก Phase 1 (บังคับใช้)
เกิดจากความผิดพลาดจริงใน Phase 1 ไม่ใช่ทฤษฎี

1. **Patch script ต้อง `compile()` ก่อน `write_text()` เสมอ**
   สคริปต์ที่แก้ไฟล์ .py ต้องประกอบสตริงทั้งไฟล์แล้ว `compile(out, path, "exec")` ก่อนเขียน
   ถ้าไม่ผ่านให้ raise แล้วจบ — ไฟล์จริงต้องไม่ถูกแตะด้วยสคริปต์ที่ยังไม่ผ่าน compile
   ไฟล์ .md/.sql ไม่ใช้ `compile()` — ใช้การนับ anchor + เขียนตรง

2. **หลัง commit ทุกครั้งต้อง `git show --stat HEAD`**
   ตรวจว่าไฟล์ที่ตั้งใจแก้อยู่ใน commit จริงและจำนวนไฟล์ตรง

3. **`git add` ต้องระบุชื่อไฟล์ ไม่ใช้ `.`**
   กันไฟล์ทดลอง (patch_*.py, *.out, *.txt) และ `.env` หลุดเข้า commit

4. **อย่ากล่าวว่าสิ่งใดสำเร็จก่อนเห็น output จริง**
   การอ่านชื่อฟังก์ชันไม่ใช่การรู้พฤติกรรม — ต้องรันหรืออ่าน source เต็มก่อนสรุป

## บทเรียนจาก Session 2-3 (บังคับใช้)

5. **ห้ามเขียน anchor แบบ "ต่อท้าย" จากความจำว่าอะไรคือท้ายไฟล์**
   ต้องอ่านท้ายไฟล์จริงก่อน (`Get-Content <file> | Select-Object -Last 5`)

6. **ห้ามตั้งเกณฑ์นับจาก regex ที่ยังไม่ทดสอบกับ output จริง**

7. **patch script ต้องรายงาน anchor ที่ผิดจริง**
   ทุก loop ที่อ้าง `i` ต้อง `for i, (old, new) in enumerate(PAIRS, 1)`

8. **เบี่ยงจากสเปกต้องแจ้งก่อน commit ไม่ใช่แก้เงียบ**

9. **แยกให้ชัดระหว่าง "ไม่พัง" กับ "ทำงาน"**
   ยังไม่เคยเห็นพฤติกรรมนั้นใน log จริง = รายงานว่า "ยังไม่พิสูจน์"

10. **ห้ามเขียนค่าที่เปลี่ยนได้ (SHA / จำนวน commit / จำนวนไฟล์หรือ check) ลงเอกสาร**
    ให้เขียนคำสั่งที่ใช้ดูค่าแทน: `git log --oneline -1` · `git status -sb` · `Get-ChildItem test_*.py`
