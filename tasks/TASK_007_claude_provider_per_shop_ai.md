# TASK 007 — เพิ่ม Claude เป็นผู้ให้บริการ AI + เลือกผู้ให้บริการ/รุ่นได้รายร้าน

อนุมัติโดย: Human Lead (12 ธ.ค. 2026) — ส่ง task นี้ = อนุญาตแก้ core **2 ไฟล์**: `ai_agent.py` · `config.py`
(PROJECT_CONTRACT ข้อ 5) + ไฟล์ใหม่ `smoke_claude.py` · **ห้ามแตะ** prompt ของ AI (system instruction), `main.py`, `db.py`, `sheets_service.py`, `shop_env.py`, `apps_script/`
Repo: demo-nail-salon-bot · branch ใหม่: `task-007-claude-provider` แตกจาก `main` ล่าสุด
อ่านก่อนเริ่ม: `CLAUDE.md` · `PROJECT_CONTRACT.md` · `STATUS.md` (แถว AI, env บน Render) · `README.md` · `HANDOFF_DEV.md` ส่วนผู้ให้บริการ AI · ไฟล์นี้ทั้งไฟล์

ทำทีละส่วน ส่งผลส่วน A แล้วหยุดรออนุมัติ

---

## เป้าหมาย

1. เพิ่มผู้ให้บริการ `claude` (Claude API ของ Anthropic) ในลำดับ `AI_PROVIDER_ORDER` เทียบเท่า `groq` / `openai` / `gemini` รวมเครื่องมือจองคิว `propose_booking`
2. ให้แต่ละร้านเลือก **ลำดับผู้ให้บริการ** และ **รุ่น** ได้เอง (ใช้กับแพ็กเกจราคาต่างกันในอนาคต เช่น แพ็กเกจเริ่มต้นใช้ Gemini · แพ็กเกจสูงใช้ Claude)
3. **ไม่ตั้ง key/ค่ารายร้านใหม่ = พฤติกรรมเหมือนเดิมทุกอย่าง** (env บน Render ไม่ต้องแก้)

## ข้อเท็จจริงของ Claude API (ตรวจกับเอกสาร 12 ธ.ค. 2026 — ส่วน A ต้องยืนยันซ้ำกับเอกสารปัจจุบัน)

- `POST https://api.anthropic.com/v1/messages`
- headers: `x-api-key: <key>` · `anthropic-version: 2026-10-21` · `content-type: application/json`
- body: `model`, `max_tokens`, `messages` (role `user` / `assistant`), `system` (ระดับบนสุด ไม่ใช่ใน messages), `tools`
- เวอร์ชัน API `2026-10-21` **ตัด `temperature`, `top_p`, `top_k` ออก — ส่งไป = 400 ทุกรุ่น** ⇒ ห้ามส่ง
- รุ่นปัจจุบัน: `claude-haiku-5-5` (เร็วสุด ถูกสุด) · `claude-sonnet-5-5` · รุ่นปัจจุบันใช้ adaptive thinking เป็นค่าเริ่มต้น ควบคุมด้วยพารามิเตอร์ effort ⇒ คำตอบอาจมี block ชนิด `thinking` ที่ต้องข้าม และ `max_tokens` ต้องเผื่อส่วนคิดด้วย
- เครื่องมือ: `{"name", "description", "input_schema": {JSON Schema type object}}` · คำตอบที่เรียกเครื่องมือเป็น block `{"type": "tool_use", "id", "name", "input": {...}}`
- error: `429 rate_limit_error` (รวมกรณีชนวงเงิน — กรณีนี้ไม่มี `retry-after` และจะล้มต่อจนกว่าวงเงินกลับมา) · `529 overloaded_error` (ชั่วคราว) · `401` key ผิด · `402 billing_error` · `400` ใช้กับกรณีชนวงเงินที่ตั้งเองด้วย

## การตั้งค่า (อ่านผ่าน `shop_env.shop_setting` แบบ TASK_003: รายร้าน → ค่ารวม → ค่าเริ่มต้น · อ่านทุกครั้งที่เรียก)

| ค่ารวม | ค่ารายร้าน (ร้าน `default`) | ค่าเริ่มต้น | หมายเหตุ |
| --- | --- | --- | --- |
| `AI_PROVIDER_ORDER` | `DEFAULT_AI_PROVIDER_ORDER` | `groq,gemini` (เดิม) | ตอนนี้อ่านครั้งเดียวตอน import (`PROVIDER_ORDER`) → เปลี่ยนเป็นอ่านทุกครั้งรายร้าน |
| `ANTHROPIC_API_KEY` | `DEFAULT_ANTHROPIC_API_KEY` | ไม่มี | ไม่มี key = ข้าม `claude` พร้อม log แบบเดียวกับ openai |
| `CLAUDE_MODELS` | `DEFAULT_CLAUDE_MODELS` | `claude-haiku-5-5` | คั่นด้วย `,` ลองตามลำดับ |
| `CLAUDE_TIMEOUT` | — (ค่ารวมเท่านั้น) | `15` วินาที | |
| `CLAUDE_EFFORT` | `DEFAULT_CLAUDE_EFFORT` | ให้ส่วน A เสนอ (คาดว่า `low` เพื่อความเร็ว) | ค่าไม่ถูกต้อง = ไม่ส่ง effort |
| `GEMINI_MODELS` | `DEFAULT_GEMINI_MODELS` | เดิม | เพิ่มค่ารายร้าน |
| `GROQ_MODELS` | `DEFAULT_GROQ_MODELS` | เดิม | เพิ่มค่ารายร้าน (ส่วน A ระบุว่าตอนนี้อ่านที่ไหน) |

- ห้ามเพิ่มชื่อใหม่ลง `SHOP_ENV_SUFFIXES`
- `ANTHROPIC_API_KEY` ต้องเข้ารายการ env ที่ซ่อนค่าใน health/log แบบเดียวกับ key อื่น (ส่วน A ระบุว่ามีรายการแบบนี้ที่ไหนบ้าง)

---

## ส่วน A — สำรวจ (ห้ามแก้ไฟล์)

1. `git status -sb` + `git log --oneline -3` — อยู่บน `main` ล่าสุด ไม่มีไฟล์ค้าง
2. อ่าน `_call_openai`, `_call_groq`, `_call_gemini_fallback` และ provider loop ใน `ask_shop_ai` — รายงาน (ไฟล์:บรรทัด):
   - รูปแบบ history ที่ส่งเข้า (role อะไรบ้าง) และต้องแปลงเป็น `user`/`assistant` อย่างไร
   - เครื่องมือ `propose_booking` ของ openai/groq ถูกแปลงเป็นแท็กร่างการจองตรงไหน — ฟังก์ชันไหนที่ `claude` ใช้ซ้ำได้ **ห้ามเขียนตัวแปลงซ้ำถ้าใช้ของเดิมได้**
   - `_cool_if_fatal` / `_provider_ready` ใช้กับผู้ให้บริการใหม่ได้ตรง ๆ ไหม · 529 และ 5xx ตอนนี้จะถูกพักหรือไม่ (ไม่ควร)
3. ทุกจุดที่อ่าน `AI_PROVIDER_ORDER`, `PROVIDER_ORDER`, `GEMINI_MODELS`, `GROQ_MODELS`, `OPENAI_MODELS` (`.py` + เอกสาร) · เทสต์ไหน import/แก้ `PROVIDER_ORDER` โดยตรง (ต้องไม่พัง)
4. รายการ env ที่ถูกซ่อน/ตรวจใน `config.py` (`_OPENAI_API_KEY` ฯลฯ) และ `inspect_shop_env` — ต้องเพิ่ม `ANTHROPIC_API_KEY` ที่ไหน
5. ตรวจเอกสาร Claude API ปัจจุบัน (ลิงก์: `https://platform.claude.com/docs/en/api/messages/create.md`, `.../api/versioning.md`, `.../build-with-claude/effort`) แล้วยืนยัน: ค่า `anthropic-version` · ชื่อและตำแหน่งของพารามิเตอร์ effort และค่าที่รับ · ค่า `stop_reason` ตอนเรียกเครื่องมือ · รูปแบบ block `thinking` — **แนบ URL + ข้อความที่อ้างอิง**
6. เสนอการออกแบบ (ยังไม่เขียนโค้ด):
   - signature ของ `_call_claude(...)` ให้เข้ากับ loop เดิม (คืนข้อความหรือ `None` แบบเดียวกับตัวอื่น)
   - วิธีอ่านลำดับผู้ให้บริการรายร้านทุกครั้ง โดยเทสต์เดิมไม่พัง (เช่น คงชื่อ `PROVIDER_ORDER` ไว้เป็นค่าสำรองถ้ามีเทสต์ใช้)
   - การแปลง error → พัก/ไม่พัก: 401/403/404 พักยาว · 429 พักสั้น · 402 และ 400 ที่เป็นเรื่องวงเงิน พักยาว · 529/5xx/timeout ไม่พัก แค่ไปผู้ให้บริการถัดไป
   - `max_tokens` สำหรับ claude (เผื่อ thinking) และ effort ที่เสนอ พร้อมเหตุผลด้านความเร็ว/ค่าใช้จ่าย
   - log: ห้าม log key, prompt หรือข้อความลูกค้า · log ชนิด error จาก body (`error.type`) ได้
7. baseline: เทสต์ทุกไฟล์ (`python --version` + exit code) + `node apps_script/test_code.js`

**หยุดตรงนี้ ส่งผลส่วน A ให้ Human Lead ก่อน**

---

## ส่วน B — แก้ไข (หลังได้รับอนุมัติส่วน A)

1. branch `task-007-claude-provider`
2. `config.py`: อ่าน `ANTHROPIC_API_KEY` รายร้าน · รุ่นของทุกผู้ให้บริการอ่านรายร้าน · เพิ่ม key ใหม่ในรายการที่ซ่อนค่า
3. `ai_agent.py`: `_call_claude` + เครื่องมือ `propose_booking` แบบ Claude · ลำดับผู้ให้บริการรายร้าน · การพัก/ไม่พักตามที่อนุมัติ · **ห้ามส่ง `temperature`** · ข้าม block `thinking` · ใช้ `httpx` ที่มีอยู่ (**ห้ามเพิ่ม dependency** เช่น SDK ของ Anthropic)
4. `smoke_claude.py` (ไฟล์ใหม่ · แบบ `smoke_gemini.py`):
   - key ผ่าน env ที่ Human Lead ตั้งด้วย `Read-Host` เท่านั้น · ไม่มี key = `SKIP` exit 0
   - **ใช้ timeout / effort / max_tokens ค่าเดียวกับเซิร์ฟเวอร์** (อ่านจาก env เดียวกัน · บทเรียน: smoke ของ Gemini ใช้ 30 วินาทีแต่เซิร์ฟเวอร์ใช้ 8 จึงไม่จับบั๊กที่ทำให้ Gemini ล้มทุกครั้งบน Render)
   - ทดสอบ 2 กรณี: (ก) คำถามทั่วไป → ได้ข้อความ (ข) ข้อความจองที่ข้อมูลครบ (ข้อมูลสมมติ) + เปิดเครื่องมือ → ได้แท็กร่างการจอง
   - พิมพ์แค่ `PASS`/`FAIL`/`SKIP` + รุ่น + จำนวนตัวอักษร + `ascii()` 40 ตัวแรก (ห้ามพิมพ์คำตอบเต็ม)
5. เทสต์ใหม่ `test_claude_provider.py` (สคริปต์ `python` ธรรมดา · mock `httpx` ห้ามยิงจริง) ครอบอย่างน้อย:
   - body ที่ส่ง: มี `system` ระดับบน · role เป็น `user`/`assistant` เท่านั้น · **ไม่มี `temperature`/`top_p`/`top_k`** · header `anthropic-version` ตามที่ยืนยันในส่วน A · มี `x-api-key`
   - คำตอบที่มี `thinking` + `text` → ได้เฉพาะข้อความ
   - คำตอบ `tool_use` `propose_booking` → ได้แท็กร่างการจองแบบเดียวกับผู้ให้บริการอื่น และ `draft stored` ทำงานต่อได้
   - 429 → พักสั้น · 401 → พักยาว · 529 → ไม่พักและไปผู้ให้บริการถัดไป
   - ไม่มี `ANTHROPIC_API_KEY` → ข้าม `claude` แล้วไปตัวถัดไป
   - ลำดับรายร้าน: ร้าน A `claude,gemini` ร้าน B ไม่ตั้ง (ได้ค่ารวม) — เรียกผู้ให้บริการต่างกันในเซิร์ฟเวอร์เดียว
   - รุ่นรายร้าน: `DEFAULT_CLAUDE_MODELS=claude-sonnet-5-5` ใช้กับร้าน default เท่านั้น
   - ไม่ตั้งอะไรใหม่ = ลำดับและรุ่นเท่าเดิม
6. เอกสาร: `README.md` (ตาราง env + วิธีเลือกผู้ให้บริการรายร้าน) · `.env.example` (`ANTHROPIC_API_KEY=` ค่าว่าง + `CLAUDE_MODELS`) · `HANDOFF_DEV.md` ต่อท้าย (ข้อเท็จจริง API ข้างบน · การพัก/ไม่พัก · smoke ต้องใช้ค่าเดียวกับเซิร์ฟเวอร์) · **ห้ามแก้** `demo-data/env_demo_nailly.txt`
7. รันเทสต์ทุกไฟล์เทียบ baseline — ห้ามมีไฟล์ที่เคยผ่านแล้วล้ม
8. `reports/TASK_007.md` ตาม `CLAUDE.md` (รวมผลส่วน A ฉบับเต็ม)

### Commit (1 เรื่องต่อ 1 commit)
- `feat(config): read AI provider keys and models per shop` → `config.py`
- `feat(ai_agent): read AI provider order per shop` → `ai_agent.py`
- `feat(ai_agent): add Claude provider with booking tool` → `ai_agent.py`
- `test(ai_agent): cover Claude provider and per-shop AI settings` → `test_claude_provider.py`
- `test(ai_agent): add live Claude smoke script` → `smoke_claude.py`
- `docs(readme): document Claude provider and per-shop AI settings` → `README.md`, `.env.example`, `HANDOFF_DEV.md`
- `docs(report): TASK_007` → `reports/TASK_007.md`
- push branch แล้วหยุด **ห้าม merge**

---

## หลัง merge (Human Lead)
1. Claude Console: สร้าง API key ใหม่ · **ตั้งวงเงินรายเดือน (spend limit)** ก่อนใช้ · เก็บ key ใน `Documents\nailly-secrets.txt`
2. รัน `smoke_claude.py` บนเครื่องตาม README (key ผ่าน `Read-Host`) → ต้อง `PASS` ทั้ง 2 กรณี **ก่อน**ตั้งบน Render
3. Render `nailly-demo`: เพิ่ม `DEFAULT_ANTHROPIC_API_KEY` · ทดลองตั้ง `DEFAULT_AI_PROVIDER_ORDER=claude,gemini,groq` → ใน log ต้องเห็น `answered by claude` และตอนจองต้องได้สรุปพร้อมปุ่ม
4. เทียบกับ Gemini ด้วยข้อความชุดเดิม (ราคา · ต่อรอง · จองข้อความเดียว · เรื่องที่ไม่มีข้อมูล · ยกเลิก) แล้วตัดสินใจลำดับที่ใช้จริง
