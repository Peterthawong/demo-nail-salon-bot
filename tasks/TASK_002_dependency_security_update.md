# TASK 002 — อัปเดต google-genai ที่ถูกถอน (yanked) + ตรวจช่องโหว่ dependency

อนุมัติโดย: Human Lead (ส่ง task นี้ = อนุญาตแก้ `requirements.txt` เฉพาะบรรทัด `google-genai` — PROJECT_CONTRACT ข้อ 5 และ ANTI-SCOPE "ห้ามเพิ่ม dependency")
Repo: demo-nail-salon-bot · branch ใหม่: `task-002-genai-update` แตกจาก `main` **หลัง merge TASK_001 แล้วเท่านั้น**
อ่านก่อนเริ่ม: `PROJECT_CONTRACT.md` · `README.md` · `requirements.txt` · `ai_agent.py` ฟังก์ชัน `_call_gemini_fallback`

**ข้อยกเว้นที่อนุมัติแล้ว:** สัญญาบอกให้แก้ที่ template ก่อน แต่ template คือระบบคลินิกที่รันจริง
งานนี้จึงทดลองที่ repo Demo ก่อน (Render แบบฟรี ไม่มีลูกค้าจริง) ผ่านแล้ว Human Lead จะนำไปใช้กับ template เอง

ทำทีละส่วน ส่งผลของแต่ละส่วนก่อนไปส่วนถัดไป

---

## ปัญหา

ตอน `pip install -r requirements.txt` มีคำเตือน:
```
WARNING: The candidate selected for download or install is a yanked version: 'google-genai' candidate (version 0.3.0 ...)
Reason for being yanked: Pillow vulnerability issues CVE-2026-54058 etc
```
`google-genai==0.3.0` ถูกถอนจาก PyPI เพราะดึง Pillow ที่มีช่องโหว่ ยังติดตั้งได้ แต่ไม่ควรใช้ต่อ

## จุดที่โค้ดใช้ google-genai (ทั้งหมด — ยืนยันด้วย grep ในส่วน A)

`ai_agent.py`:
- `from google import genai` / `from google.genai import types`
- `genai.Client(api_key=..., http_options={"timeout": timeout_ms})` — timeout หน่วยมิลลิวินาที
- `types.Content(role=..., parts=[types.Part.from_text(text=...)])`
- `client.models.generate_content(model=..., contents=..., config=types.GenerateContentConfig(system_instruction=..., temperature=..., max_output_tokens=...))`
- `response.text`

---

## ส่วน A — สำรวจ (ห้ามแก้ไฟล์)

1. `git status -sb` + `git log --oneline -3` — ต้องเห็น commit ของ TASK_001 อยู่ใน main แล้ว
2. `grep` หา `genai` และ `google` ในไฟล์ `.py` ทั้งหมด (ไม่รวม `.venv`) — ยืนยันว่าใช้แค่จุดข้างบน ถ้าเจอจุดอื่น **หยุดและรายงาน**
3. `pip index versions google-genai` — รายงานเวอร์ชันที่มี และเลือก **เวอร์ชันเสถียรล่าสุดที่ไม่ถูก yank และรองรับ Python 3.11**
4. อ่าน changelog / release notes ของ google-genai ตั้งแต่ 0.3.0 ถึงเวอร์ชันที่เลือก
   ทำตาราง: API แต่ละตัวในรายการข้างบน · เปลี่ยนไหม · หลักฐาน (ลิงก์หรือข้อความจาก changelog)
   เน้น: `http_options` timeout ยังเป็นมิลลิวินาทีไหม · `Part.from_text` ยังรับ `text=` ไหม · `response.text`
5. ตรวจช่องโหว่ทั้ง `requirements.txt` ด้วย `pip-audit` **ใน venv ชั่วคราวแยกต่างหาก** (ห้ามติดตั้ง pip-audit ลง `.venv` ของโปรเจกต์ และห้ามเพิ่มลง `requirements.txt`)
   รายงานผลเป็นตาราง: แพ็กเกจ · เวอร์ชัน · ช่องโหว่ · เวอร์ชันที่แก้แล้ว
   **ส่วนนี้แค่รายงาน** — แพ็กเกจอื่นนอกจาก google-genai ห้ามแก้ในงานนี้

**หยุดตรงนี้ ส่งผลส่วน A ให้ Human Lead ก่อน** โดยเฉพาะเวอร์ชันที่เลือก และตารางความเปลี่ยนแปลงของ API

---

## ส่วน B — อัปเดต (หลังได้รับอนุมัติส่วน A)

1. สร้าง branch `task-002-genai-update`
2. แก้ `requirements.txt` **บรรทัดเดียว**: `google-genai==0.3.0` → `google-genai==<เวอร์ชันที่อนุมัติ>` (pin เลขตรงตัว ห้ามใช้ `>=`)
   - ใช้การนับ anchor: ข้อความเดิมต้องพบ 1 ครั้งพอดี
3. ติดตั้งใน `.venv`: `pip install -r requirements.txt` — แนบ output เต็ม และต้อง **ไม่มีคำเตือน yanked**
4. `pip check` — แนบ output ต้องไม่มี dependency ขัดกัน
5. ถ้า API ในส่วน A ไม่เปลี่ยน → **ห้ามแก้ `ai_agent.py`**
   ถ้าเปลี่ยน → แก้เฉพาะ `_call_gemini_fallback` เท่าที่จำเป็น ใช้ patch script + `compile()` ก่อน `write_text()` (บทเรียนข้อ 1) และแจ้งก่อน commit ว่าแก้อะไรเพราะอะไร (บทเรียนข้อ 8)
6. รันเทสต์ทุกไฟล์ (`test_*.py` ทั้งหมด ด้วย `python`) เทียบกับผลหลัง TASK_001 — ต้องไม่มีไฟล์ที่เคยผ่านแล้วล้ม

### สคริปต์ทดสอบเรียก Gemini จริง: `smoke_gemini.py`
เทสต์เดิมไม่มีตัวไหนเรียก Gemini จริง จึงต้องมีสคริปต์นี้ — **Human Lead เป็นคนรัน** (ต้องใช้ API key จริง DeepSeek ห้ามเห็น key)
- อ่าน key จาก env `GLOBAL_GEMINI_API_KEY` ถ้าไม่มี ให้พิมพ์ `SKIP: no key` แล้ว exit 0
- อ่านชื่อโมเดลจาก env `GEMINI_MODELS` (ตัวแรก) ถ้าไม่มี ให้ใช้ค่าตาม `.env.example`
- เรียก `ai_agent._call_gemini_fallback(...)` ตัวจริง (ไม่ mock) ด้วย system instruction สั้น ๆ และข้อความ "ตอบคำว่า OK คำเดียว"
- พิมพ์ `PASS` + ความยาวคำตอบ ถ้าได้ข้อความกลับมา · `FAIL` + exit 1 ถ้าได้ `None`
- **ห้ามพิมพ์ key หรือ log ที่มี key** · ห้ามพิมพ์คำตอบเต็ม (พิมพ์แค่ 40 ตัวอักษรแรก)
- ตั้งชื่อขึ้นต้นด้วย `smoke_` ไม่ใช่ `test_` เพื่อไม่ให้ถูกรันในชุดทดสอบปกติที่ไม่มี key
- อ่าน signature จริงของ `_call_gemini_fallback` ก่อนเขียน (บทเรียนข้อ 4) ห้ามเดาพารามิเตอร์

### Commit
- `chore(deps): bump google-genai from yanked 0.3.0 to <เวอร์ชัน>` → `requirements.txt`
- `fix(ai_agent): adapt gemini call to google-genai <เวอร์ชัน>` → `ai_agent.py` (เฉพาะถ้าต้องแก้)
- `test(ai_agent): add live gemini smoke script` → `smoke_gemini.py`
- `docs(handoff): record google-genai update and audit results` → `HANDOFF_DEV.md` (ต่อท้ายไฟล์ อ่านท้ายไฟล์จริงก่อน · ใส่ตาราง pip-audit · ห้ามจด SHA หรือจำนวนที่เปลี่ยนได้)
- `git add` ระบุชื่อไฟล์ทุกครั้ง · หลังทุก commit แนบ `git show --stat HEAD`
- push branch แล้วหยุด **ห้าม merge เข้า main**

---

## สิ่งที่ต้องส่งกลับ
1. ผลส่วน A ครบ 5 ข้อ (ส่งก่อน แล้วรออนุมัติ)
2. output `pip install` (ไม่มี yanked) + `pip check`
3. ผลเทสต์ทุกไฟล์หลังแก้ เทียบกับผลหลัง TASK_001
4. `git show --stat` ของทุก commit + `git diff main -- requirements.txt ai_agent.py` เต็ม
5. วิธีที่ Human Lead ใช้รัน `smoke_gemini.py` (คำสั่ง PowerShell ทีละบรรทัด ตั้ง key ใน session เท่านั้น ไม่เขียนลงไฟล์)
6. สิ่งที่เบี่ยงจากสเปก พร้อมเหตุผล — ถ้าไม่มีให้เขียนว่า "ไม่มี"

## หลัง merge (Human Lead)
1. รัน `smoke_gemini.py` บนเครื่องด้วย key จริง → ต้องได้ `PASS`
2. Render (service ร้านเล็บ) deploy ใหม่เอง → เปิด `/health/default` → ทักบอทใน LINE 1 ข้อความ
3. ถ้าต้องการทดสอบ Gemini บน LINE จริง: ตั้ง `AI_PROVIDER_ORDER=gemini,groq` ชั่วคราว ทักบอท แล้วตั้งกลับ
4. ผ่านครบแล้วค่อยนำไปใช้กับ `ai-chatbot-template` (ระบบคลินิก) เป็นงานแยก
