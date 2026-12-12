# STATUS — Next Brain / Demo Nailly Studio

อัปเดตล่าสุด: 12 ธ.ค. 2026 ดึก (จบวัน — TASK_007/009/011 merge แล้ว · AI หลักเป็น Claude) · ดูสถานะ git จริงด้วย `git log --oneline -5` และ `git status -sb`

## เป้าหมายตอนนี้
**ระดับ 1 — Demo ใช้ถ่ายคลิปและให้ลูกค้าลองได้** แล้วออกไปหาลูกค้า
(ระดับ 2 = พร้อมรับลูกค้าจริงหลายร้าน · ระดับ 3 = LIFF / Dashboard ทำเมื่อลูกค้าต้องการ)

## กำลังทำ / ทำต่อทันที
**ถ่ายคลิปได้แล้ว** (จอง/ยกเลิก 1 คิวต่อบัญชี) · **ก่อนให้คนนอกลองเล่น:** TASK_012 (ยกเลิกผิดคิว) + ตั้ง `DEFAULT_ADMIN_IDS` · งานโค้ดถัดไป: TASK_012

| # | งาน | ใคร | สถานะ |
| --- | --- | --- | --- |
| 1 | เขียนสเปก TASK_012 (ยกเลิกเมื่อมีหลายคิว) → ส่ง Claude Code ทำส่วน A | Claude แชต → Human | ยังไม่เริ่ม |
| 2 | ทดสอบ TASK_011 ข้อที่ยังไม่ได้ลอง: **กด ✅ ยืนยันจอง ซ้ำ** หลังบันทึกแล้ว → ต้องได้ "คิวของคุณบันทึกไว้เรียบร้อยแล้ว" (log `repeated confirm after a saved booking`) | Human | ค้าง |
| 3 | ตั้ง `DEFAULT_ADMIN_IDS` บน Render (ทัก OA ด้วย `/myid`) — บอทบอกลูกค้าว่า "ส่งเรื่องให้แอดมิน / เจ้าหน้าที่จะติดต่อกลับ" แต่ตอนนี้ไม่มีใครได้รับแจ้ง | Human | ค้าง · **ต้องทำก่อนแปะลิงก์ Demo ในคลิป** |
| 4 | ถ่ายคลิป TikTok 1–5 — ก่อนอัด: **Render → Manual Deploy** (ล้างคิวและประวัติแชตเก่าใน SQLite) · ลบ/ซ่อนแถวทดสอบในชีต + ซ่อนคอลัมน์ J · ปลุกด้วย `/health/default` แล้วทักบอท 1 ข้อความ (โหลดข้อมูลร้านเข้า cache) · **1 คิวต่อคลิป** · จบคลิปจองที่ "บันทึกเรียบร้อยแล้ว" · กดปุ่มให้เห็นในคลิป | Human | ยังไม่ถ่าย |
| 5 | Claude Console: revoke API key ที่ Claude Code สร้างตอน login แบบ Console (ห้ามลบ key ของบอท) · ตั้งวงเงินรายเดือน | Human | ค้าง |
| 6 | ชีต Demo: ลบแถวที่อาจเป็นเบอร์จริง (`0931366449` ชื่อ หญิง) · ลบ env OpenAI ที่ค้างบน Render (`DEFAULT_OPENAI_API_KEY`, `OPENAI_MODELS`) | Human | ค้าง |
| 7 | GitHub: ลบ branch ที่ merge แล้ว (`fix-cancelled-strike`, `status-medical-decision`, `task-003…`, `task-007…`, `task-008…`, `task-009…`, `task-011…`) | Human | ไม่เร่ง |

## Backlog (เรียงตามลำดับ)
| Task | งาน | เหตุผล / เงื่อนไข |
| --- | --- | --- |
| TASK_012 | **ยกเลิกผิดคิว:** "ขอยกเลิกคิว" เลือกคิวที่ใกล้ที่สุดของบัญชี LINE เสมอ — 12 ธ.ค. จองให้กิ๊ฟ (21 ธ.ค.) แล้วขอยกเลิก → ระบบยกเลิกคิวของเฟิร์น (20 ธ.ค.) แทน และ AI งงต่อ ("ยืนยันไม่ได้ว่ายกเลิกสำเร็จ") · แก้: มีคิวที่ยังไม่ยกเลิก >1 คิว → แสดงรายการ + ปุ่มเลือกทีละคิว · 1 คิว = เหมือนเดิม | **ทำก่อนให้คนนอกลองเล่น Demo** (คนลองเล่นมักจองหลายคิว · ร้านจริงมีคนจองให้เพื่อน) · แตะ `ai_agent.py` (+ อาจ `db.py`/`main.py`) |
| TASK_010 | AI ถามกลับโดยใช้คำว่า "ยืนยัน" ตอนยังไม่มีร่าง → ลูกค้าพิมพ์ "ยืนยัน" → "ไม่พบข้อมูลการจองที่รอยืนยัน" ทันที ไม่ส่งให้ AI (`_explicit_confirm_without_draft`) ⇒ ทางตัน · ต้นเหตุส่วนหนึ่งอยู่ใน prompt: กฎสั่ง AI ให้ "แจ้งให้ลูกค้าพิมพ์คำว่า 'ยืนยัน'" | เดิมชื่อ TASK_009 (เปลี่ยนเลข 12 ธ.ค.) · เจอกับ Groq · Claude/Gemini สรุปได้ในรอบเดียวจึงเจอน้อย · ถ้าแก้ prompt ต้องขออนุมัติ |
| TASK_006 | ตามเก็บงาน production readiness (push เข้า main ตรง 12 ธ.ค. ไม่มีสเปก): **0) บั๊ก:** ค่าเริ่มต้น `GEMINI_TIMEOUT_MS=8000` แต่ Google ขั้นต่ำ 10 วินาที ⇒ Gemini ได้ 400 ทุกครั้งบนเซิร์ฟเวอร์ (แก้ชั่วคราวด้วย env 15000) — เปลี่ยนค่าเริ่มต้น ≥10000 + `smoke_gemini.py` ใช้ค่าเดียวกับเซิร์ฟเวอร์ (ตอนนี้ 30000 จึงจับไม่ได้) · **1)** README + HANDOFF env ใหม่ `MESSAGE_COALESCE_SEC`, `RESYNC_INTERVAL_SEC`, `PRUNE_INTERVAL_SEC`, `PENDING_DRAFT_TTL_MINUTES`, `MAX_USER_MSG_CHARS`, `MAX_HISTORY_CHARS`, `AI_BOOKING_TOOL`, `SHOP_OPEN_TIME`/`SHOP_CLOSE_TIME`, `{PREFIX}_APPS_SCRIPT_SECRET`, `{PREFIX}_ADMIN_API_KEY` · **2)** README ข้อ health ต้องใช้ `X-Admin-Key` · **3)** smoke เส้นทางเครื่องมือจองของ Gemini · **4)** ตัดสินใจเรื่องเอา `PRAGMA journal_mode=WAL` ออก · **5)** `.env.example` คอมเมนต์ค่ารายร้านวางผิดที่ · **6)** `/health` ยังไม่แสดง `claude` ใน providers (TASK_007 ไม่แตะ `main.py`) | ไม่บล็อกคลิป |
| TASK_005 | แก้ช่องโหว่ `aiohttp` / `starlette` / `python-dotenv` (ตารางใน HANDOFF §30) | ทำก่อน TASK_004 · bump `line-bot-sdk`/`fastapi` ⇒ เช็ก API · smoke ด้วย key จริงก่อน merge |
| TASK_004 | นำงาน 001–003, 005, 007–012 (+ production readiness ถ้าผ่าน TASK_006) ไปใช้กับ `ai-chatbot-template` (ระบบคลินิกที่รันจริง) | ทำหลัง 005 · service คลินิกรัน 2 OA · **ก่อนเริ่ม:** เช็ก log คลินิกหา `Gemini fallback ... failed` และ `deadline` · ตั้ง `GEMINI_TIMEOUT_MS` ≥10000 · ต้องรู้แท็บ/คอลัมน์ชีตคลินิก |
| (Human) | ตั้ง `ADMIN_API_KEY` (สุ่มใหม่) บน Render Demo เพื่อดู `/health/default?ping=true` แบบเต็ม: `$k = Read-Host -Prompt "ADMIN_API_KEY"` แล้ว `Invoke-RestMethod -Uri "https://nailly-demo.onrender.com/health/default?ping=true" -Headers @{ "X-Admin-Key" = $k }` | ไม่ตั้ง = health แสดงแค่ `{"status":"ok"}` |
| (Human · คลินิก) | OpenAI key ที่ revoke 12 ธ.ค. — ถ้าเป็นตัวเดียวกับของ service คลินิก: ใส่ key ใหม่ หรือเอา `openai` ออกจาก `AI_PROVIDER_ORDER` ของคลินิก | ไม่อย่างนั้นทุกข้อความลอง OpenAI ก่อนแล้วพัก 15 นาที |
| (Human) | เปิด **Webhook redelivery** ใน LINE Developers Console (channel Nailly Studio → Messaging API → Webhook settings) | ข้อความที่เข้ามาตอน Render หลับ/deploy จะไม่หาย · ระบบกันข้อความซ้ำมีแล้ว |
| (สังเกต · AI) | **AI เดาคิวว่าง/เต็มเอง** (ไม่ได้เช็กกับระบบ) — "ยังว่างอยู่", "มีเวลาว่าง 14:00" · ระบบเช็กจริงตอนกดยืนยันเท่านั้น · ระยะสั้น: เพิ่มแถวในแท็บ ข้อมูลร้าน `การเช็กคิว \| ห้ามบอกว่าเวลาไหนว่างหรือเต็ม ให้รับข้อมูลการจองตามปกติ ระบบจะเช็กให้ตอนยืนยัน` · ระยะยาว: เครื่องมือเช็กคิวว่างให้ AI | การทดสอบ "จองให้เพื่อน" คิวที่ 3 ถูกปฏิเสธเพราะ AI เอง ไม่ใช่ระบบ (ระบบมีเทสต์ใน `test_capacity.py`) |
| (สังเกต · Claude) | Claude เรียก `propose_booking` แทบทุกครั้งที่ลูกค้าพูดถึงคิว (ถามสถานะ, ขอบคุณ) → TASK_009 จับได้ทุกครั้งแต่ตอบประโยคคงที่ซ้ำ ⇒ ดูเป็นหุ่นยนต์ · อาจลอง `DEFAULT_CLAUDE_EFFORT=medium` | ไม่ผิด แต่ปรับได้ทีหลัง |
| (สังเกต) | ข้อความกำกวม/พิมพ์ผิด ("จิงคิว ต่ะ") → AI ใส่แท็กยกเลิก · `_MSG_DUPLICATE_CUSTOMER` บอกว่า "เจ้าหน้าที่จะติดต่อกลับ" (ไม่จริงถ้าไม่ตั้ง ADMIN_IDS) · ข้อความจองนอกเวลาเปิด ("ข้อมูลเวลายังไม่ถูกต้อง") ไม่บอกเวลาเปิด ถ้าตั้ง `SHOP_OPEN_TIME`/`SHOP_CLOSE_TIME` · ยกเลิกด้วยชื่อ (จะไปรวมใน TASK_012) | ไม่กระทบระดับ 1 |
| (ยังไม่พิสูจน์) | `MEDICAL_GUARD_MESSAGE` ยังไม่เคยเห็นในแชตจริง (AI ปฏิเสธเองก่อน guard ทำงาน) · 400 จาก Claude ตอนชนวงเงินที่ตั้งเอง: ยังไม่รู้รูปแบบ body จริง | ไม่ต้องแก้ |
| (เสนอ) | ทดสอบโหลด: ยิง webhook ปลอม (AI จำลอง) ไล่ข้อความต่อนาที หาจุดที่ Render Starter เริ่มช้า/RAM เต็ม | ก่อนรับร้านจริงร้านที่ 5–10 · ประเมินคร่าว ๆ: Starter รับได้ 20–50 ร้าน คอขวดแรกน่าจะเป็นโควตา AI ฟรีและ Apps Script |
| (เสนอ) | Prompt caching ของ Claude — ลดค่า input ส่วนที่ซ้ำทุกข้อความ (กฎ + ข้อมูลร้าน) | ทำเมื่อมีหลายร้านใช้ Claude · ตอนนี้ค่าใช้จ่ายต่ำมาก |
| (เสนอ) | ค่าบุคลิกรายร้าน (`{PREFIX}_BOT_PERSONA`) ให้อยู่ในส่วนกฎของ prompt | ตอนนี้ตั้งผ่านแท็บ ข้อมูลร้าน ได้ผลกับ Claude ("น้องเนล") แต่ไม่รับประกัน · แตะ prompt ต้องอนุมัติ |
| (เสนอ) | OpenAI รุ่นใหม่: โค้ดส่ง `max_tokens` + `temperature` ซึ่งรุ่นใหม่อาจไม่รับ · `gpt-4o`/`gpt-4.1` ทั้งกลุ่มปิดใน API 14 ม.ค. 2027 | ไม่เร่ง — ใช้ Claude/Gemini |
| (ระดับ 2) | เวลาบริการอ่านจาก env หรือคอลัมน์ชีต แทน SQLite อย่างเดียว | จำเป็นเมื่อร้านจริงอยู่บนเซิร์ฟเวอร์ที่ไม่มี Shell/ดิสก์ถาวร |
| (ระดับ 2) | เลือกโฮสต์/ฐานข้อมูลสำหรับหลายร้าน: แนะนำ Render Starter + ดิสก์ (~$7.25/เดือน · แบบคลินิก) · เทียบแล้ว 12 ธ.ค.: Railway ~$5 · Fly.io ~$4 · Azure B1 ~$13 · กลุ่ม Kubernetes ไม่เหมาะ · PostgreSQL ตัดสินใจทีหลัง | ตัดสินใจตอนเข้าระดับ 2 (เช็กราคาอีกครั้ง) |
| (ระดับ 2) | แพ็กเกจราคาตามผู้ให้บริการ AI (TASK_007 ตั้งรายร้านได้แล้ว): เริ่มต้น = Gemini ฟรี · กลาง = Claude Haiku (~$0.70 ต่อ 1,000 ข้อความ · ประเมิน) · สูง = Claude Sonnet (ประเมินแพงกว่า Haiku หลายเท่า) | ร้านจริงที่ใช้ Gemini ฟรีต้องเขียน `privacy.html` เรื่องข้อมูลให้ตรง |
| (รอลูกค้า) | เลือกช่างรายคน · หน้าจองคิว LIFF · Dashboard เจ้าของร้าน | ร้านตัดผม (lead) อาจต้องการเลือกช่าง |

## เสร็จแล้ว
- **TASK_011 บันทึกประวัติแชตตอนยืนยันจอง/ยกเลิก** (PR #11, 12 ธ.ค.) — แก้บั๊ก "บอทบอกว่าคิวยังไม่บันทึก ทั้งที่บันทึกแล้ว" · กดยืนยันซ้ำ = "คิวบันทึกไว้แล้ว" · guard อ้างว่าบันทึกแล้วผ่านได้เมื่อลูกค้ามีคิวจริงที่ยังไม่ยกเลิกและไม่มีร่างค้าง · Claude ตรวจ: 27/27 ไฟล์ผ่านบน 3.11/3.13 · LINE: ถามสถานะหลังจองตอบถูก · ประวัติหลังยกเลิกถูกบันทึก · กดยืนยันซ้ำ: ยังไม่ได้ลอง
- **TASK_009 ไม่เสนอจองซ้ำเมื่อคิวเดียวกันบันทึกแล้ว** (PR #10) — เช็ก uid ก่อนเก็บร่าง · normalize ร่างที่กู้จากประวัติ (กันคิวซ้ำ 2 แถว) · LINE: `repropose skipped` ทำงาน
- **TASK_007 Claude เป็นผู้ให้บริการ AI + เลือกผู้ให้บริการ/รุ่นรายร้าน** (PR #9) — `claude` ผ่าน REST (ไม่เพิ่ม dependency) · `smoke_claude.py` PASS 2 กรณีบนเครื่อง Human Lead · LINE: `answered by claude` 1.2–4 วินาที · ทำตามบุคลิกในชีต ("น้องเนล")
- **Claude Code ใช้แพ็กเกจ Claude Pro** (12 ธ.ค.) — เดิม login แบบ Console ทำให้หักเครดิต API ($1.41) · เครดิต API ที่เหลือ (~$1.75) ไว้ให้บอท
- **ตั้ง `KNOWLEDGE_CACHE_TTL=120`** — ข้อความที่สองภายใน 2 นาทีเร็วขึ้นจาก ~4.5 เหลือ ~1 วินาที · แก้ชีตแล้วบอทเห็นช้าสุด 2 นาที
- **บุคลิกในแท็บ ข้อมูลร้าน** — แถว `บุคลิกผู้ช่วย` / `วิธีตอบ` / `การรับวันที่` · ได้ผลชัดกับ Claude
- **TASK_008 ปุ่มยืนยัน** (PR #8) — Quick Reply `✅ ยืนยันจอง`/`✏️ แก้ไข` และ `✅ ยืนยันยกเลิก`/`↩️ ไม่ยกเลิก` · ขึ้นบน LINE จริง
- **กฎขีดฆ่าแถวที่ยกเลิก** (PR #7) — `setupSheets` สร้างกฎเอง · `Code.gs` ตัวใหม่วางใน Google แล้ว
- **Gemini ใช้งานได้จริงบนเซิร์ฟเวอร์** — หลังตั้ง `GEMINI_TIMEOUT_MS=15000` · เครื่องมือจองคิวของ Gemini ทำงาน
- **ทดสอบบน LINE** — ราคา ✓ · วันมะรืน ✓ · จอง/ยกเลิก 2 ขั้น ✓ · จองให้เพื่อน 2 คิวเวลาเดียวกัน ✓ (capacity 2) · AI ขอชื่อ/เบอร์ของเพื่อนเอง ✓
- **ตรวจงาน production readiness** — push เข้า main ตรง ไม่มีสเปก · เทสต์ผ่าน · ไม่ revert · ตามเก็บใน TASK_006
- **CLAUDE.md** · **Revoke OpenAI key** ที่หลุด 10 ธ.ค.
- **TASK_003** ตั้งค่ารายร้าน 7 ค่า + `shop_env.py` (PR #6)
- **Deploy Demo (10 ธ.ค.)** · **Apps Script + ชีตใหม่** · **TASK_002** google-genai 3.8.0 (PR #2) · **HANDOFF ฉบับ Demo** (PR #3) · **TASK_001** (PR #1)
- repo `demo-nail-salon-bot` · LINE OA `Nailly Studio` ใต้ Provider **Next Brain** · nextbrainth.com · Fastwork 2 งาน

## ข้อเท็จจริงของระบบ (อย่าเดา ให้ดูที่นี่)
| เรื่อง | ค่า |
| --- | --- |
| Repo ต้นฉบับ (คลินิกทันตกรรม, รันจริง) | `Peterthawong/ai-chatbot-template` · Render แบบเสียเงิน · รัน 2 OA · Provider `Thunder-Dev` · ยังไม่มีงานตั้งแต่ 003 / production readiness |
| ชื่อช่องที่ส่งให้ Apps Script | `sheets_service.py` ส่งชื่อลูกค้าในช่อง `patient_name` — **ห้ามเปลี่ยน** |
| Repo Demo ร้านเล็บ | `Peterthawong/demo-nail-salon-bot` · Render **Free** `nailly-demo` · `https://nailly-demo.onrender.com` · prefix `DEFAULT_` · webhook `/bot/default/webhook` · deploy ใหม่เองภายในไม่กี่นาทีหลัง merge |
| env บน Render Demo | ฐานจาก `demo-data/env_demo_nailly.txt` — **อย่าวาง `.env.example`/`.env` ทั้งไฟล์** · เพิ่ม 12 ธ.ค.: `DEFAULT_AI_PROVIDER_ORDER=claude,gemini,groq` · `DEFAULT_ANTHROPIC_API_KEY` · `AI_PROVIDER_ORDER=gemini,groq` (ค่ารวม) · `GEMINI_TIMEOUT_MS=15000` (**ห้ามลบ**) · `KNOWLEDGE_CACHE_TTL=120` · OpenAI ค้าง (ลบได้) · ยังไม่มี `ADMIN_API_KEY` / `DEFAULT_ADMIN_IDS` |
| AI | ลำดับ `{PREFIX}_AI_PROVIDER_ORDER` → `AI_PROVIDER_ORDER` → `groq,gemini` · **Demo: Claude Haiku 5.5 หลัก** (effort `low`, 1–4 วินาที, ~$0.0007 ต่อข้อความ ประเมิน) → Gemini `gemini-3.5-flash-lite` (ฟรี มีโควตา) → Groq `openai/gpt-oss-120b` (เร็วแต่แข็ง) · รุ่นตั้งรายร้าน: `{PREFIX}_CLAUDE_MODELS` / `_GEMINI_MODELS` / `_GROQ_MODELS` / `_OPENAI_MODELS` · โดน 429 พัก 60 วินาที · 401/402/403/404 พัก 15 นาที · รองรับ `openai`/`groq`/`gemini`/`claude` |
| Claude API | REST `https://api.anthropic.com/v1/messages` · `anthropic-version: 2026-10-21` · **ห้ามส่ง `temperature`/`top_p`/`top_k`** (400) · effort ที่ `output_config.effort` · `max_tokens = max(AI_MAX_TOKENS, 2048)` · ไม่พักเมื่อ 400/529/5xx/timeout · เครดิตใน Claude Console ไม่เติมอัตโนมัติ (ควรตั้งวงเงิน) |
| ทดสอบ AI จริง | `smoke_claude.py` / `smoke_gemini.py` (Human Lead รัน · key ผ่าน `Read-Host` แล้วลบ env ทิ้ง) · smoke ต้องใช้ timeout/effort/max_tokens เดียวกับเซิร์ฟเวอร์ |
| `/health/{shop_id}` | ไม่ส่ง `X-Admin-Key` = `{"status":"ok"}` (ใช้ปลุก service) · ส่ง key = รายละเอียด + `settings` 7 ค่า · ยังไม่แสดง `claude` ใน providers |
| Apps Script | โค้ดใน Google **ไม่ดึงจาก GitHub เอง** — แก้ `apps_script/Code.gs` แล้วต้องวางใหม่ + Manage deployments → ดินสอ → New version (ห้าม New deployment = URL เปลี่ยน) · ต้องตั้ง Script property `APPS_SCRIPT_SECRET` · **Google ใช้ตัวเดียวกับ main แล้ว** (12 ธ.ค.) |
| แท็บ คิว | ยกเลิก = สถานะ "ยกเลิกแล้ว" แถวไม่หาย + ขีดฆ่าสีเทา (กฎ `=$H2="ยกเลิกแล้ว"`) · คอลัมน์ J = LINE userId จริง ⇒ ซ่อนก่อนอัดคลิป |
| แท็บ ข้อมูลร้าน | ทุกแถวเข้า prompt เป็นข้อมูลอ้างอิง (AI ทำตามเฉพาะที่ไม่ขัดกฎในโค้ด) · มีแถวบุคลิก (น้องเนล) |
| พฤติกรรมแชต | ปุ่ม Quick Reply ตอนสรุปการจองและตอนถามยกเลิก · รวมข้อความที่ส่งติดกันภายใน 1 วินาที · ยกเลิกต้องยืนยันอีกครั้ง · **ยกเลิกเลือกคิวที่ใกล้ที่สุดของบัญชี ไม่ใช่ตามชื่อ (TASK_012)** · คิวที่บันทึกแล้วไม่ถูกเสนอซ้ำ · ยืนยันซ้ำ = "คิวบันทึกไว้แล้ว" · ข้อความที่มี "?"/"ไหม"/"หรือ" ไม่นับเป็นยืนยัน · ร่างหมดอายุ 30 นาที · ส่งรูป = ตอบรับ + แจ้งแอดมิน · ไม่ตอบในกลุ่ม · บอทจำชื่อ/เบอร์/บริการล่าสุด |
| ความเร็ว | ~2 วินาทีต่อข้อความ (cache 120 วินาที + รอรวมข้อความ 1 วินาที) · ข้อความแรกหลัง cache หมด ~4–5 วินาที · Render Free ตื่นจากหลับ 30–60 วินาที |
| Render Free | หลับหลัง 15 นาที · SQLite (คิว + ประวัติแชต + ความจำลูกค้า) หายทุกครั้งที่หลับหรือ deploy (ชีตยังอยู่) ⇒ **Manual Deploy = ล้างข้อมูลทดสอบ** · ไม่มี Shell · Starter ($7/เดือน) ไม่หลับ |
| ผลต่อคลิป | คิวที่จองก่อน service หลับ ยกเลิกผ่านแชตไม่ได้และไม่ถูกนับคิวเต็ม ⇒ จอง/ยกเลิกให้จบตอนยังตื่น · 1 คิวต่อบัญชีต่อคลิป (จนกว่า TASK_012 เสร็จ) |
| ค่ารายร้าน (TASK_003) | `PRICE_GUARD_MODE`, `MEDICAL_GUARD_MODE`, `BOOKING_CLAIM_GUARD_MODE`, `MEDICAL_GUARD_MESSAGE`, `KNOWLEDGE_CACHE_TTL`, `SHOP_CAPACITY`, `DEFAULT_SERVICE_MINUTES` → `{PREFIX}_{ชื่อ}` → ค่ารวม → ค่าเริ่มต้น · `shop_env.py` (ห้าม `load_dotenv`) |
| LINE userId | แยกตาม Provider — ADMIN_IDS ของคลินิก (Thunder-Dev) ใช้กับ Nailly (Next Brain) ไม่ได้ |
| Python | เซิร์ฟเวอร์ 3.11 · PC 3.13 — Claude แชตรันเทสต์ซ้ำบน 3.11 ทุกครั้งที่ตรวจ |
| เทสต์ | `test_*.py` สคริปต์ `python` ธรรมดา (27 ไฟล์ ณ 12 ธ.ค.) · Apps Script: `node apps_script/test_code.js` (38 checks) |
| เครื่องมือ | **Claude Code ใน VS Code** = เขียนโค้ด (`CLAUDE.md` · login **Claude Pro** · ทำ task ใหญ่ทีละงาน) · **Claude แชต** = สเปก + ตรวจ (อ่าน repo ผ่าน GitHub + โฟลเดอร์ `D:\Projects\demo-nail-salon-bot` ผ่านแอป Claude desktop · เขียนไฟล์ลงโฟลเดอร์ได้ · shell บนเครื่องยังใช้ไม่ได้) |
| ความลับ | `Documents\nailly-secrets.txt` · env บน Render · **ไม่อยู่ใน repo** · log ของ Render มี URL Apps Script และ LINE userId — อย่าโพสต์สาธารณะ/ติดคลิป |

## การตัดสินใจที่ทำไปแล้ว (ไม่ต้องถามซ้ำ)
- **ตำแหน่งแบรนด์:** "Next Brain — ผู้ช่วย AI บน LINE สำหรับธุรกิจที่ต้องนัดหมาย" · Automation หลังบ้านเป็นบริการรอง
- **ความน่าเชื่อถือ:** ไม่ใช้รีวิว/ตัวเลขที่ไม่จริง · ใช้ Demo + เรื่องผู้ก่อตั้ง · "เรา" กับแบรนด์ "ผม" กับผู้ก่อตั้ง
- **ร้านสมมติ:** OA `Nailly Studio` (ไม่มีคำว่า Demo) แต่บอกว่าเป็นร้านตัวอย่างในข้อความสถานะ ข้อมูลร้าน และแคปชันคลิป
- **Provider LINE ใหม่ใช้ชื่อ Next Brain** · **Demo รันบน Render Free แยก service** · **ทดลองที่ repo Demo ก่อน** แล้วค่อยนำไป template
- **ยังไม่ย้ายไป PostgreSQL** — ตัดสินใจตอนเข้าระดับ 2
- **google-genai 3.8.0** · **อัปเดต dependency ต้องรัน smoke ด้วย key จริงก่อน merge**
- **ยอมรับข้อจำกัด Render Free สำหรับระดับ 1** · **Medical guard ของ Demo คง `block`**
- **TASK_003 ขอบเขต** (11 ธ.ค.) — helper ห้ามโหลด `.env`
- **Claude Code แทน DeepSeek เป็นคนเขียนโค้ด** (12 ธ.ค.) — คนตรวจคือ Claude แชต · 1 task = 1 branch = 1 PR · Human merge
- **เก็บงาน production readiness ไว้ ไม่ revert** (12 ธ.ค.) — ตามเก็บใน TASK_006
- **ขีดฆ่าแถวที่ยกเลิกด้วยกฎจัดรูปแบบของชีต** · **`Code.gs` ใน Google ต้องตรงกับ repo เสมอ**
- **ปุ่มยืนยันแบบ message action** (TASK_008) ไม่ใช้ postback
- **AI หลักของ Demo = Claude Haiku 5.5** (12 ธ.ค. ดึก) — ทำตามบุคลิกดีที่สุด เรียกเครื่องมือจองได้ดี · Gemini (ฟรี) และ Groq เป็นสำรองอัตโนมัติ · ลำดับเดิม: Groq (8 ธ.ค.) → Gemini (12 ธ.ค. ค่ำ) · OpenAI พักไว้
- **เลือกผู้ให้บริการ AI ได้รายร้าน** (TASK_007) — ใช้แบ่งแพ็กเกจราคาในอนาคต
- **Claude Code ใช้แพ็กเกจ Claude Pro ไม่ใช้เครดิต API** — เครดิต API ไว้ให้บอท
- **ปรับบุคลิกบอทผ่านแท็บ ข้อมูลร้าน ก่อน** — ถ้าไม่พอค่อยทำค่ารายร้านใน prompt (ต้องอนุมัติ)
- **TASK_009/011 ขอบเขต** — แก้ใน `ai_agent.py` เท่านั้น ไม่แตะ prompt/`db.py` · อ่าน DB หรือบันทึกประวัติล้ม = ทำพฤติกรรมเดิม (ห้ามทำให้การจองพัง)

## งานธุรกิจค้าง
- [ ] ถ่ายคลิป TikTok 1–5 ตาม "สคริปต์ TikTok 5 คลิปแรก" (ดูวิธีเตรียมในตาราง "กำลังทำ" ข้อ 4)
- [ ] เติม `[ชื่อของคุณ]` และพื้นหลังในหน้า "เกี่ยวกับเรา" ของ nextbrainth.com (TH/EN)
- [ ] เติม `[ ]` ใน `privacy.html` — ผู้ให้บริการ AI ตอนนี้: Anthropic Claude (หลัก) + Google Gemini + Groq (สำรอง) · เซิร์ฟเวอร์ Render · ระยะเวลาเก็บข้อมูล
- [ ] เช็กว่า nextbrainth.com อัปเดตแล้ว + ปุ่ม LINE เปิดหน้าเพิ่มเพื่อนถูกบัญชี
- [ ] Lead ร้านตัดผม — คอมเมนต์ + DM ตามที่ร่างไว้ · ถามเรื่องเลือกช่าง
- [ ] แก้โปรไฟล์ Fastwork ที่เขียนว่าใช้ n8n → เขียนด้วย Python

## คำถามที่ยังเปิดอยู่
- nextbrainth.com โฮสต์ที่ไหน (deploy อัตโนมัติจาก GitHub หรือไม่)
- ชีตคลินิกทันตกรรมมีแท็บ/คอลัมน์อะไร (Apps Script ของคลินิกไม่อยู่ใน repo) — ต้องรู้ก่อน TASK_004
- TASK_012: มีหลายคิว ให้เลือกด้วยปุ่ม (สูงสุดกี่คิว) หรือให้ AI จับคู่ชื่อ/วันที่จากข้อความ — ตัดสินใจตอนเขียนสเปก
