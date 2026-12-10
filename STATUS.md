# STATUS — Next Brain / Demo Nailly Studio

อัปเดตล่าสุด: 10 ธ.ค. 2026 (หลังทดสอบ Demo บน LINE จริง) · ดูสถานะ git จริงด้วย `git log --oneline -5` และ `git status -sb`

## เป้าหมายตอนนี้
**ระดับ 1 — Demo ใช้ถ่ายคลิปและให้ลูกค้าลองได้** แล้วออกไปหาลูกค้า
(ระดับ 2 = พร้อมรับลูกค้าจริงหลายร้าน · ระดับ 3 = LIFF / Dashboard ทำเมื่อลูกค้าต้องการ)

## กำลังทำ / ทำต่อทันที
งานโค้ดไม่มีค้าง · Demo deploy แล้วและตอบบน LINE ได้ (10 ธ.ค.) — งานถัดไปคือถ่ายคลิป

| # | งาน | ใคร | สถานะ |
| --- | --- | --- | --- |
| 1 | สร้าง Google Sheet **ใหม่** (ไม่ใช้สำเนาของคลินิกทันตกรรม) ตาม `apps_script/README.md`: วาง `Code.gs` → รัน `setupSheets` → import CSV 3 ไฟล์ → ตั้ง `APPS_SCRIPT_SECRET` → deploy Web app → ได้ URL | Human | **เสร็จ 10 ธ.ค.** · ชีต `Nailly Studio — Demo` · Gemini ช่วยพาทำ |
| 2 | Render: Web Service ใหม่ แบบ **Free** จาก repo นี้ · env ตาม `demo-data/env_demo_nailly.txt` ครบทุกบรรทัด — **ต้องมี** `DEFAULT_GROQ_API_KEY` (AI หลัก — สร้าง key ใหม่ `nailly-demo` ในบัญชี Groq เดิม) · `GLOBAL_GEMINI_API_KEY` + `GEMINI_MODELS=gemini-3.5-flash-lite` · `MEDICAL_GUARD_MESSAGE` (คัดลอกข้อความจากไฟล์) · `DEFAULT_APPS_SCRIPT_URL` + `APPS_SCRIPT_SECRET` (จากข้อ 1) | Human | **เสร็จ 10 ธ.ค.** · service `nailly-demo` · env 15 ตัว (ไม่มี OpenAI) · `/health/default` ผ่าน: booking true, groq+gemini SET, sheets ping ok |
| 3 | LINE: ใส่ Webhook `https://<service>.onrender.com/bot/default/webhook` → Verify → Use webhook · ตั้งข้อความสถานะ/ต้อนรับว่าเป็นร้านตัวอย่าง · ปิด auto-reply | Human | **เสร็จ 10 ธ.ค.** (บอทไม่ตอบจนตั้ง webhook + Use webhook) · ข้อความต้อนรับ/สถานะว่าเป็นร้านตัวอย่าง: ยังไม่ยืนยัน |
| 4 | ทดสอบตามเช็กลิสต์ใน README แล้วถ่ายคลิป TikTok 1–5 (ดูข้อจำกัด Render Free ในข้อเท็จจริงของระบบก่อนอัด) | Human | ทดสอบบน LINE **ผ่าน 10/10** (10 ธ.ค.) · คลิปยังไม่ถ่าย · ก่อนอัด: ซ่อนคอลัมน์ J (user_id) ในแท็บ คิว |

## Backlog (เรียงตามลำดับ)
| Task | งาน | เหตุผล / เงื่อนไข |
| --- | --- | --- |
| (ด่วน · Human) | Revoke OpenAI key ที่เคยใส่ใน Render ของ Demo (`DEFAULT_OPENAI_API_KEY`) แล้วออก key ใหม่ — ค่าโผล่ในภาพหน้าจอที่ส่งในแชต 10 ธ.ค. · ถ้าเป็น key คลินิก ให้เปลี่ยนที่ service คลินิกด้วย | ลบออกจาก Render Demo แล้ว แต่ key ยังใช้งานได้จนกว่าจะ revoke |
| (ระดับ 1) | ตั้ง `DEFAULT_ADMIN_IDS` = LINE userId ของ Human Lead **ใต้ Provider Next Brain** | ตอนนี้ว่าง ⇒ ส่งต่อแอดมิน/แจ้งจอง/แจ้งยกเลิก ไม่มีใครได้รับ · ไม่จำเป็นสำหรับคลิป แต่ต้องมีก่อนให้คนนอกทดลอง |
| (ยังไม่พิสูจน์) | ข้อความ `MEDICAL_GUARD_MESSAGE` ยังไม่เคยเห็นในแชตจริง — ข้อ 10 AI ปฏิเสธเองก่อน guard ทำงาน (ผลถูก แต่ไม่ใช่ข้อความที่ตั้งไว้) | ไม่ต้องแก้ · ถ้าจะพิสูจน์ ดู log หา guard medical ตอนมีคนถามเรื่องยา |
| (สังเกตจากทดสอบ) | บอทใช้ "ฉัน" ในคำตอบข้อ 10 · ขอ "เวลาแน่นอน" ทั้งที่ลูกค้าบอก "บ่ายสอง" แล้ว | ไม่กระทบระดับ 1 · ถ้าจะแก้ ลองที่ข้อมูลร้าน/FAQ ก่อน (สัญญาข้อ 5) ห้ามแตะ prompt ใน core โดยไม่ขอ |
| TASK_005 | แก้ช่องโหว่ที่ TASK_002 สแกนเจอ: `aiohttp` (มากับ `line-bot-sdk`) · `starlette` (มากับ `fastapi`) · `python-dotenv` — ตารางใน HANDOFF §30 | ทำก่อน TASK_004 — ระบบคลินิกที่รันจริงใช้ dependency ชุดเดียวกัน และทั้งสองตัวอยู่บนเส้นทาง webhook ที่เปิดสู่อินเทอร์เน็ต · ต้อง bump `line-bot-sdk`/`fastapi` ⇒ ต้องเช็ก API เหมือน TASK_002 |
| TASK_003 | ย้ายค่ารวมทั้งเซิร์ฟเวอร์ให้ตั้งรายร้านได้: `PRICE_GUARD_MODE`, `MEDICAL_GUARD_MODE`, `MEDICAL_GUARD_MESSAGE`, `SHOP_CAPACITY`, `DEFAULT_SERVICE_MINUTES`, `KNOWLEDGE_CACHE_TTL` | ทำก่อนมีลูกค้ารายแรก — ให้ 1 เซิร์ฟเวอร์รับหลายร้านได้ · `_guard_risky_reply` ยังไม่รู้ว่าเป็นร้านไหน ต้องส่ง shop เข้าไป · พิจารณารวม "เวลาบริการรายร้านจาก env/ชีต" (ดูแถวถัดไป) |
| (ผูกกับ 003) | เวลาบริการอ่านจาก env หรือคอลัมน์ชีต แทน SQLite อย่างเดียว | ไม่จำเป็นสำหรับระดับ 1 (ยอมรับข้อจำกัด Render Free แล้ว) · จำเป็นเมื่อร้านจริงอยู่บนเซิร์ฟเวอร์ที่ไม่มี Shell หรือดิสก์ถาวร · แตะ `db.py` = core ⇒ ต้องขออนุญาต |
| TASK_004 | นำงาน 001–003 + 005 ไปใช้กับ `ai-chatbot-template` (ระบบคลินิกที่รันจริง) | ทำหลัง 003 และ 005 · ระวัง: service คลินิกรัน 2 OA · **ก่อนเริ่ม:** เช็ก log Render คลินิกหา `Gemini fallback ... failed` (Google ปิด `gemini-2.5-*` สำหรับผู้ใช้ใหม่ — key คลินิกอาจโดนหรือไม่ก็ได้) · ตั้ง `GEMINI_MODELS` ของคลินิกด้วย |
| (core เล็ก) | ค่า default ของ `GEMINI_MODELS` ใน `config.py:133` ยังเป็น `gemini-2.5-*` ⇒ ถ้าลืมตั้ง env จะได้ 404 เงียบ ๆ | แตะ core ⇒ ต้องขออนุญาต · รวมกับ TASK_003 หรือ 004 ได้ |
| (เครื่องมือ) | DeepSeek harness: sandbox เขียน `.git` ไม่ได้และต่อเน็ตไม่ได้ (pip ค้าง) ⇒ ทุก task ต้องกดอนุญาตสิทธิ์เต็ม 5–7 ครั้ง | แก้ที่การตั้งค่า harness ก่อน task ถัดไป ไม่อย่างนั้นงานช้าและเสี่ยงกดอนุญาตพลาด |
| (ระดับ 2) | เลือกฐานข้อมูลสำหรับหลายร้าน: SQLite + Render เสียเงินพร้อมดิสก์ถาวร (แบบคลินิก) vs PostgreSQL แบบเสียเงิน | ตัดสินใจพร้อม TASK_003 เขียนเหตุผลเป็นเอกสารก่อน · ถ้าเลือก Postgres ต้องทำที่ template ก่อน (ดู "การตัดสินใจ") |
| (รอลูกค้า) | เลือกช่างรายคน | ร้านตัดผม (lead จาก Facebook) อาจต้องการ |
| (รอลูกค้า) | หน้าจองคิว LIFF · Dashboard เจ้าของร้าน | เส้นทางเว็บขั้นสูง |
| (เล็ก) | README ข้อ "เชื่อม LINE OA" ยังเขียนชื่อ `Nailly Studio (Demo)` → ชื่อจริงคือ `Nailly Studio` | แก้พร้อม task ถัดไปที่แตะ README |
| (เล็ก) | docstring ของ `smoke_gemini.py` ยังมีตัวอย่างพิมพ์ key ลงคำสั่งตรง ๆ (ค้างใน history ของ PowerShell) → ใช้ `Read-Host` ตาม HANDOFF §31 | แก้พร้อม task ถัดไปที่แตะไฟล์นั้น |
| (เล็ก) | `.env.example` ยังไม่มีบรรทัด `MEDICAL_GUARD_MESSAGE` (มีใน `env_demo_nailly.txt` แล้ว) | แก้พร้อม task ถัดไปที่แตะ `.env.example` |

## เสร็จแล้ว
- **Deploy Demo (10 ธ.ค.)** — ชีตใหม่ + Apps Script บน Google จริง · Render Free `nailly-demo` · LINE webhook · ทดสอบบน LINE: FAQ/ราคา (590 · 1,290 — price guard ไม่บล็อก)/ที่จอด ✓ · จอง → แถวขึ้นในแท็บ คิว พร้อม booking_uid ✓ · ยกเลิก → สถานะเป็น "ยกเลิกแล้ว" แถวไม่หาย ✓ · ถามบริการที่ไม่มี (ต่อขนตา) ไม่เดาราคา ✓ · ถามเรื่องยา ไม่แนะนำยา ✓
- **Apps Script + ชีตใหม่ของ Demo** (`apps_script/`) — Claude เขียนตามสัญญา HANDOFF §28 · เทสต์จำลอง `node apps_script/test_code.js` ผ่าน · ทดสอบกับ `sheets_service.py` ตัวจริงผ่านเซิร์ฟเวอร์จำลองที่ตอบ 302 แล้ว · **ยังไม่ได้ทดสอบกับ Google จริง**
- **TASK_002** google-genai 0.3.0 (yanked) → 3.8.0 · merge แล้ว (PR #2) · ไม่ต้องแก้ `ai_agent.py` · Claude รันเทสต์ซ้ำบน Python 3.11 และ 3.13 ผ่านทุกไฟล์ · `smoke_gemini.py` PASS ด้วย `gemini-3.5-flash-lite` บนเครื่อง Human Lead
- **HANDOFF_DEV.md ฉบับ Demo** (PR #3) — หัวไฟล์/§0 เป็นของ Demo · ผลของ Render Free · §31 ผล smoke · `.env.example` และ `env_demo_nailly.txt` เพิ่ม Groq / Gemini / `MEDICAL_GUARD_MESSAGE`
- **TASK_001** ข้อความ medical guard ตั้งผ่าน `MEDICAL_GUARD_MESSAGE` ได้ (merge แล้ว PR #1)
- repo `demo-nail-salon-bot` (Private) สร้างจาก template · README · PROJECT_CONTRACT ฉบับ Demo · WORKFLOW + STATUS + สเปก task + ชุดข้อมูล Demo
- LINE OA `Nailly Studio` + Messaging API ใต้ Provider **Next Brain**
- เว็บ nextbrainth.com ปรับตำแหน่ง + หน้าเกี่ยวกับเรา + privacy.html + og-image (repo `nextbrainth-web`)
- Fastwork: งานแชตบอต (ปรับราคา 1,500 / 3,900 / 6,900) และงาน Excel/CSV ด้วย Python (1,000 / 1,900 / 3,500) อนุมัติแล้ว

## ข้อเท็จจริงของระบบ (อย่าเดา ให้ดูที่นี่)
| เรื่อง | ค่า |
| --- | --- |
| Repo ต้นฉบับ (คลินิกทันตกรรม, รันจริง) | `Peterthawong/ai-chatbot-template` · Render แบบเสียเงิน · รัน 2 OA: Demo คลินิก + OA Next Brain (รับลูกค้า) · Provider `Thunder-Dev` · Demo ร้านเล็บใช้ต้นแบบนี้ ⇒ โค้ดหลักไม่มีคำเรื่องฟันแล้ว (เช็ก 8 ธ.ค.) เหลือแค่ข้อความ medical guard เดิมที่พูดถึง "คุณหมอ" (แทนด้วย `MEDICAL_GUARD_MESSAGE`) |
| ชื่อช่องที่ส่งให้ Apps Script | `sheets_service.py` ส่งชื่อลูกค้าในช่อง `patient_name` (ชื่อจากต้นแบบทันตกรรม) — **ห้ามเปลี่ยน** ไม่อย่างนั้นต้องแก้ Apps Script ให้ตรงกัน ไม่งั้นบันทึกคิวลงชีตพัง · `actor_type 'patient'` ใน `db.py` ใช้ภายใน ไม่มีใครเห็น |
| Repo Demo ร้านเล็บ | `Peterthawong/demo-nail-salon-bot` · Render **Free** service `nailly-demo` · `https://nailly-demo.onrender.com` · prefix env `DEFAULT_` · webhook `/bot/default/webhook` |
| env บน Render Demo | ใส่จาก `demo-data/env_demo_nailly.txt` เท่านั้น — **อย่าวาง `.env.example` หรือ `.env` ทั้งไฟล์** (10 ธ.ค. วางแล้วได้ key ซ้ำ, `ENABLE_BOOKING=false`, `KNOWLEDGE_CACHE_TTL=60`, OpenAI key ติดมา) · เช็กผลที่ `/health/default?ping=true` |
| แท็บ คิว | ยกเลิก = เปลี่ยนคอลัมน์ สถานะ เป็น "ยกเลิกแล้ว" ไม่ขีดฆ่า (ตามสัญญา) · อยากให้ขีดในคลิป ⇒ Conditional formatting `=$H2="ยกเลิกแล้ว"` ช่วง `A2:J` ไม่ต้องแก้สคริปต์ · คอลัมน์ J = LINE userId จริงของคนที่ทัก ⇒ ซ่อนก่อนอัดคลิป (สัญญาข้อ 8) |
| Render Free | หลับหลังไม่มีคนใช้ 15 นาที · **ปลุกด้วยการเปิด `/health/default` ในเบราว์เซอร์ก่อนอัดคลิป** (อย่าปลุกด้วยการทัก LINE) · SQLite หายทุกครั้งที่หลับหรือ deploy (คิวในชีตยังอยู่) · **ไม่มี Shell/SSH** ⇒ รัน `set_service_duration.py` บนเซิร์ฟเวอร์ไม่ได้ ทุกบริการนับ 60 นาที · รายละเอียดใน HANDOFF §0 |
| ผลต่อคลิป (Render Free) | คิวที่จองก่อน service หลับ **ยกเลิกผ่านแชตไม่ได้** และ **ไม่ถูกนับตอนเช็กคิวเต็ม** ⇒ จองและยกเลิกให้จบในช่วงที่ยังตื่น · อย่าทำคลิปโชว์คิวเต็ม/คิวยาวทับกัน |
| AI | ลำดับ `AI_PROVIDER_ORDER=groq,gemini` · Groq = หลัก (`DEFAULT_GROQ_API_KEY`) · Gemini = สำรอง ใช้ `gemini-3.5-flash-lite` (`gemini-2.5-*` ถูก Google ปิดสำหรับผู้ใช้ใหม่ → 404) · google-genai 3.8.0 เรียก API `v1` · default ใน `config.py` ยังเป็น 2.5 ⇒ ต้องตั้ง `GEMINI_MODELS` เสมอ |
| ทดสอบ Gemini จริง | `smoke_gemini.py` (Human Lead รัน · key ผ่าน `Read-Host` เท่านั้น) — วิธีรันใน HANDOFF §31 |
| ค่ารวมทั้งเซิร์ฟเวอร์ (ยังไม่แยกรายร้าน) | `PRICE_GUARD_MODE`, `MEDICAL_GUARD_*`, `SHOP_CAPACITY`, `DEFAULT_SERVICE_MINUTES`, `KNOWLEDGE_CACHE_TTL` → แก้ใน TASK_003 |
| LINE userId | แยกตาม Provider — ADMIN_IDS ของคลินิก (Thunder-Dev) ใช้กับ Nailly (Next Brain) ไม่ได้ |
| Python | เซิร์ฟเวอร์ 3.11 (Dockerfile) · NB 3.11 · PC 3.13 — เทสต์ผ่านทั้งสองเวอร์ชัน (ยืนยันซ้ำหลัง TASK_002) |
| เทสต์ | สคริปต์ `python` ธรรมดา ไม่ใช่ pytest · รันทุกไฟล์: ดู README · `test_dates` ล้มเฉพาะใน sandbox ของ DeepSeek (`mkdtemp`) ไม่ใช่บั๊ก |
| DeepSeek harness | PC: `cd D:\dev\deepseek-harness` → `node .\apps\cli\lib\bin.js web` · NB: `cd <โฟลเดอร์ repo>` → `dsh web` · sandbox เขียน `.git` ไม่ได้และต่อเน็ตไม่ได้ ⇒ branch/commit/push/pip ต้องกดอนุญาตทีละครั้ง (อยู่ใน Backlog) |
| ความลับ | `Documents\nailly-secrets.txt` บนเครื่อง · env บน Render · **ไม่อยู่ใน repo** |

## การตัดสินใจที่ทำไปแล้ว (ไม่ต้องถามซ้ำ)
- **ตำแหน่งแบรนด์:** "Next Brain — ผู้ช่วย AI บน LINE สำหรับธุรกิจที่ต้องนัดหมาย" · Automation หลังบ้าน (Excel/Python) เป็นบริการรอง
- **ความน่าเชื่อถือ:** ไม่ใช้รีวิว/ตัวเลขที่ไม่จริง · ใช้ Demo + เรื่องผู้ก่อตั้งแทน · ใช้ "เรา" กับแบรนด์ "ผม" กับผู้ก่อตั้ง ไม่อ้างว่ามีทีม
- **ร้านสมมติ:** ชื่อ OA `Nailly Studio` (ไม่มีคำว่า Demo เพื่อคลิปสมจริง) แต่บอกว่าเป็นร้านตัวอย่างในข้อความสถานะ ข้อความต้อนรับ ข้อมูลร้าน และแคปชันคลิป
- **Provider LINE ใหม่ใช้ชื่อ Next Brain** — ร้านลูกค้าในอนาคตอยู่ใต้ Provider เดียวกัน
- **Demo รันบน Render Free แยก service** — ไม่รวมกับเซิร์ฟเวอร์คลินิกเพราะค่ารวมชนกัน
- **ทดลองของใหม่ที่ repo Demo ก่อน** แล้วค่อยนำไป template (ข้อยกเว้นที่อนุมัติ: template = ระบบที่รันจริง)
- **ยังไม่ย้ายไป PostgreSQL (8 ธ.ค.)** — Postgres ฟรีของ Render หมดอายุ 30 วัน · ต้องเขียน `db.py` ใหม่รวมระบบกันจองชน (`BEGIN IMMEDIATE`) · ผิดสัญญาข้อ 5 และ ANTI-SCOPE · ตัดสินใจอีกครั้งตอนเข้าระดับ 2 (ดู Backlog)
- **google-genai 3.8.0** (8 ธ.ค.) — pin เลขตรงตัว · Gemini ใช้ `gemini-3.5-flash-lite`
- **งานอัปเดต dependency ต้องรัน smoke test ด้วย key จริงก่อน merge** ไม่ใช่หลัง merge (บทเรียน TASK_002: เทสต์ปกติไม่เรียก API จริง)
- **Groq เป็น AI หลักของ Demo** (8 ธ.ค.) — ฟรีและตอบเร็ว · สร้าง key ใหม่ในบัญชี Groq เดิม (ตั้งชื่อเช่น `nailly-demo`) เพื่อยกเลิกแยกจากคลินิกได้ถ้าหลุด · โควตา Groq นับรวมทั้ง organization ไม่ใช่ต่อ key ⇒ Demo กับคลินิกใช้โควตาก้อนเดียวกันไม่ว่าจะใช้ key ไหน (ทราฟฟิก Demo น้อย จึงรับได้)
- **ยอมรับข้อจำกัด Render Free สำหรับระดับ 1** (8 ธ.ค.) — Demo ใช้ถ่ายคลิปการตลาด ไม่ใช้กับลูกค้าจริง ⇒ ทุกบริการนับ 60 นาที · ยกเลิกคิวได้เฉพาะช่วงที่ service ยังตื่น · ไม่ต้องจ่าย Render หรือแก้โค้ดเพื่อเรื่องนี้
- **Medical guard ของ Demo คง `block`** (8 ธ.ค.) — ร้านเล็บก็โดนถามเรื่องเชื้อรา/แพ้เจล/เล็บขบ และ AI ไม่ควรแนะนำยาในนามร้าน · ข้อความ: `เรื่องอาการหรือการใช้ยา แนะนำปรึกษาแพทย์หรือเภสัชกรนะคะ 🙏 ถ้าต้องการจองคิว ทักมาได้เลยค่ะ` (อยู่ใน `env_demo_nailly.txt` · ไม่มีคำใน `_MEDICAL_TOKENS`)

## งานธุรกิจค้าง
- [ ] เติม `[ชื่อของคุณ]` และพื้นหลังในหน้า "เกี่ยวกับเรา" ของ nextbrainth.com (ทั้ง TH/EN)
- [ ] เติม `[ ]` ใน `privacy.html` (ผู้ให้บริการ AI, เซิร์ฟเวอร์, ระยะเวลาเก็บข้อมูล) — ผู้ให้บริการ AI ตอนนี้: Groq (หลัก) + Google Gemini (สำรอง)
- [ ] เช็กว่า nextbrainth.com อัปเดตแล้ว + ปุ่ม LINE เปิดหน้าเพิ่มเพื่อนถูกบัญชี
- [ ] Lead ร้านตัดผม (กลุ่ม Facebook หาจ้างทำเว็บไซต์) — คอมเมนต์ + DM ตามที่ร่างไว้ · ถามเรื่องเลือกช่าง
- [ ] ถ่ายคลิป TikTok 1–5 ตามเอกสาร "สคริปต์ TikTok 5 คลิปแรก"
- [ ] แก้โปรไฟล์ Fastwork ที่เขียนว่าใช้ n8n → เขียนด้วย Python

## คำถามที่ยังเปิดอยู่
- nextbrainth.com โฮสต์ที่ไหน (deploy อัตโนมัติจาก GitHub หรือไม่)
- ชีตคลินิกทันตกรรมมีแท็บ/คอลัมน์อะไร (Apps Script ของคลินิกไม่อยู่ใน repo) — ไม่เกี่ยวกับ Demo แล้ว (Demo ใช้ชีตใหม่) · ต้องรู้ก่อน TASK_004