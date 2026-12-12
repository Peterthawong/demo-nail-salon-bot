# STATUS — Next Brain / Demo Nailly Studio

อัปเดตล่าสุด: 12 ธ.ค. 2026 ค่ำ (หลัง TASK_008 + เปลี่ยน AI หลักเป็น Gemini) · ดูสถานะ git จริงด้วย `git log --oneline -5` และ `git status -sb`

## เป้าหมายตอนนี้
**ระดับ 1 — Demo ใช้ถ่ายคลิปและให้ลูกค้าลองได้** แล้วออกไปหาลูกค้า
(ระดับ 2 = พร้อมรับลูกค้าจริงหลายร้าน · ระดับ 3 = LIFF / Dashboard ทำเมื่อลูกค้าต้องการ)

## กำลังทำ / ทำต่อทันที
**Demo พร้อมถ่ายคลิป** — ปุ่มยืนยันขึ้นบน LINE แล้ว · AI หลักเป็น Gemini (12 ธ.ค. ค่ำ) · งานโค้ดถัดไป: TASK_006 (รวมบั๊ก Gemini timeout) และ TASK_009

| # | งาน | ใคร | สถานะ |
| --- | --- | --- | --- |
| 1 | Render `nailly-demo`: **คง** `AI_PROVIDER_ORDER=gemini,groq` และ `GEMINI_TIMEOUT_MS=15000` · ลบ `DEFAULT_OPENAI_API_KEY` + `OPENAI_MODELS` ได้ (OpenAI ได้ 429 — บัญชีน่าจะไม่มีเครดิต) | Human | ตั้งแล้ว 12 ธ.ค. · OpenAI ยังค้างอยู่ใน env |
| 2 | ชีต Demo: ลบแถวทดสอบที่อาจเป็นเบอร์จริง (`0931366449`, ชื่อ หญิง) · ยืนยันว่า `Code.gs` ใน Google เป็นตัวเดียวกับ `fix-cancelled-strike` (แถวยกเลิกขีดเองแล้ว 12 ธ.ค. แต่ยังไม่ยืนยันว่ามาจาก `setupSheets` ตัวใหม่หรือตั้งกฎด้วยมือ) | Human | ค้าง |
| 3 | น้ำเสียงบอท — Gemini ตอบเป็นธรรมชาติกว่า Groq ชัดเจน (สรุปการจองในรอบเดียว ไม่ถามปี/เดือน) ⇒ ใช้ไปก่อน · ถ้ายังอยากปรับ **ขั้น 1:** เพิ่มแถวในแท็บ ข้อมูลร้าน เช่น `น้ำเสียงการตอบ` · **ขั้น 2:** ลอง OpenAI ผ่าน env: `DEFAULT_OPENAI_API_KEY` (key ใหม่) + `AI_PROVIDER_ORDER=openai,groq,gemini` + `OPENAI_MODELS` = รุ่นที่บัญชีใช้ได้ · เทียบด้วยชุดข้อความทดสอบเดียวกัน · ไม่พอใจค่อยทำ TASK_007 (Claude) | Human | ไม่เร่ง |
| 4 | ถ่ายคลิป TikTok 1–5 — ถ้าบอทถามกลับ ให้ตอบ "ใช่ค่ะ" ไม่ใช่ "ยืนยัน" (ดู TASK_009) · ก่อนอัด: ปล่อย service หลับ 15 นาที หรือใช้บัญชี LINE อื่น (บอทจำชื่อลูกค้าจากการทดสอบ) · ซ่อนคอลัมน์ J · ปลุกด้วย `/health/default` · จองและยกเลิกให้จบตอน service ยังตื่น · คลิปยกเลิกมีขั้น "ยืนยัน" เพิ่ม | Human | ยังไม่ถ่าย |

## Backlog (เรียงตามลำดับ)
| Task | งาน | เหตุผล / เงื่อนไข |
| --- | --- | --- |
| TASK_006 | ตามเก็บงาน production readiness (commit ที่ push เข้า main ตรง 12 ธ.ค. ไม่มีสเปก): **0) บั๊ก:** ค่าเริ่มต้น `GEMINI_TIMEOUT_MS=8000` แต่ Google กำหนดขั้นต่ำ 10 วินาที ⇒ Gemini ได้ 400 ทุกครั้งบนเซิร์ฟเวอร์ (แก้ชั่วคราวด้วย env 15000) — เปลี่ยนค่าเริ่มต้น ≥10000 และให้ `smoke_gemini.py` ใช้ค่าเดียวกับเซิร์ฟเวอร์ (ตอนนี้ 30000 จึงจับไม่ได้) · **1)** README + HANDOFF บันทึก env ใหม่ `MESSAGE_COALESCE_SEC`, `RESYNC_INTERVAL_SEC`, `PRUNE_INTERVAL_SEC`, `PENDING_DRAFT_TTL_MINUTES`, `MAX_USER_MSG_CHARS`, `MAX_HISTORY_CHARS`, `GROQ_MODELS`, `AI_BOOKING_TOOL`, `SHOP_OPEN_TIME`/`SHOP_CLOSE_TIME`, `{PREFIX}_APPS_SCRIPT_SECRET`, `{PREFIX}_ADMIN_API_KEY` · **2)** README ข้อ health: ต้องส่ง `X-Admin-Key` ถึงเห็นรายละเอียด · **3)** smoke test เส้นทางเครื่องมือจองคิวของ Gemini (`enable_booking_tool=True`) · **4)** ตัดสินใจเรื่องเอา `PRAGMA journal_mode=WAL` ออกจาก `db.py` (ไม่มีเหตุผลบันทึก) · **5)** `.env.example` คอมเมนต์ค่ารายร้านวางผิดที่ (อยู่เหนือ `MEDICAL_GUARD_MESSAGE` ซึ่งเป็นค่ารวม) | ไม่บล็อกคลิป · ให้ Claude Code ทำตามวงจรปกติ (สเปก → ส่วน A → อนุมัติ → branch → PR) |
| TASK_009 | AI ถามกลับโดยใช้คำว่า "ยืนยัน" (ยังไม่มีร่าง) → ลูกค้าพิมพ์ "ยืนยัน" → ระบบตอบ "ไม่พบข้อมูลการจองที่รอยืนยัน" ทันที ไม่ส่งให้ AI (`_explicit_confirm_without_draft`) ⇒ ทางตัน · แก้ให้ส่งต่อ AI เมื่อไม่มีร่าง (guard อ้างว่าบันทึกแล้วยังกันอยู่) · ปุ่ม `↩️ ไม่ยกเลิก` ที่กดหลังคำขอยกเลิกหมดอายุจะไปถึง AI (ไม่เสียหาย เพราะต้องยืนยันก่อนยกเลิกจริง) | เจอกับ Groq 12 ธ.ค. · Gemini สรุปได้ในรอบเดียวจึงเจอน้อยลง · แตะ `ai_agent.py` = core |
| TASK_005 | แก้ช่องโหว่ที่ TASK_002 สแกนเจอ: `aiohttp` (มากับ `line-bot-sdk`) · `starlette` (มากับ `fastapi`) · `python-dotenv` — ตารางใน HANDOFF §30 | ทำก่อน TASK_004 — ระบบคลินิกใช้ dependency ชุดเดียวกัน และอยู่บนเส้นทาง webhook · ต้อง bump `line-bot-sdk`/`fastapi` ⇒ เช็ก API เหมือน TASK_002 · smoke test ด้วย key จริงก่อน merge |
| TASK_004 | นำงาน 001–003 + 005 + 008 (+ production readiness ถ้าผ่าน TASK_006) ไปใช้กับ `ai-chatbot-template` (ระบบคลินิกที่รันจริง) | ทำหลัง 005 · ระวัง: service คลินิกรัน 2 OA · **ก่อนเริ่ม:** เช็ก log Render คลินิกหา `Gemini fallback ... failed` และ `deadline` (บั๊ก timeout ใน TASK_006) · ตั้ง `GEMINI_TIMEOUT_MS` ≥10000 · ตั้ง `GEMINI_MODELS` ของคลินิก · ต้องรู้แท็บ/คอลัมน์ชีตคลินิก (ดูคำถามเปิด) |
| (Human) | ตั้ง `ADMIN_API_KEY` (สุ่มใหม่) บน Render Demo เพื่อดู `/health/default?ping=true` แบบเต็ม — คำสั่ง: `$k = Read-Host -Prompt "ADMIN_API_KEY"` แล้ว `Invoke-RestMethod -Uri "https://nailly-demo.onrender.com/health/default?ping=true" -Headers @{ "X-Admin-Key" = $k }` | ไม่ตั้ง = health แสดงแค่ `{"status":"ok"}` (ปลุก service ได้ แต่เช็กค่าตั้งไม่ได้) |
| (Human · คลินิก) | OpenAI key ที่ revoke 12 ธ.ค. — ถ้าเป็นตัวเดียวกับของ service คลินิก: ใส่ key ใหม่ หรือเอา `openai` ออกจาก `AI_PROVIDER_ORDER` ของคลินิก | ไม่อย่างนั้นทุกข้อความลอง OpenAI ก่อนแล้วค่อยพัก 15 นาที |
| (ระดับ 1) | ตั้ง `DEFAULT_ADMIN_IDS` = LINE userId ของ Human Lead **ใต้ Provider Next Brain** (พิมพ์ `/myid` ใน OA) | ตอนนี้ว่าง ⇒ แจ้งจอง/ยกเลิก/ส่งต่อแอดมิน/ลูกค้าส่งรูป ไม่มีใครได้รับ · ต้องมีก่อนให้คนนอกทดลอง |
| (เปิดอยู่) | OpenAI: ตั้ง key + `OPENAI_MODELS=gpt-4.1-mini` แล้วได้ 429 ตั้งแต่ข้อความแรก — เช็ก Billing/เครดิตในบัญชี OpenAI · `gpt-4o`/`gpt-4.1` ทั้งกลุ่มปิดใน API 14 ม.ค. 2027 · รุ่นใหม่ต้องแก้โค้ด (พารามิเตอร์ `max_tokens`/`temperature`) ⇒ รวมใน TASK_007 | ไม่เร่ง — ใช้ Gemini แทน |
| (ยังไม่พิสูจน์) | ข้อความ `MEDICAL_GUARD_MESSAGE` ยังไม่เคยเห็นในแชตจริง — AI ปฏิเสธเองก่อน guard ทำงาน (ผลถูก) | ไม่ต้องแก้ · ถ้าจะพิสูจน์ ดู log หา guard medical |
| (สังเกตจากทดสอบ) | ข้อความกำกวม/พิมพ์ผิด ("จิงคิว ต่ะ") → AI ใส่แท็กยกเลิก ตอบ "ไม่พบนัด" — ควรถามกลับ · ข้อความแรกตอนจองขอให้ระบุปี พ.ศ. (ทางการไป) · AI พิมพ์ตกหล่น ("วันสัป") · ใช้ "ฉัน" · ขอเวลาแน่นอนทั้งที่บอก "บ่ายสอง" | ไม่กระทบระดับ 1 (ขั้นยืนยันก่อนยกเลิกกันความเสียหายไว้แล้ว) · ลองแก้ที่ข้อมูลร้าน/FAQ ก่อน (สัญญาข้อ 5) · แตะ prompt ต้องขอ |
| TASK_007 (เสนอ) | เพิ่ม Claude API เป็นผู้ให้บริการ AI + ปรับการเรียก OpenAI ให้ใช้กับรุ่นใหม่ได้ — Human Lead มีเครดิต Claude เหลือ | ยังไม่ตัดสินใจ · แตะ core (`ai_agent.py`, `config.py`) · เสียเงินต่อข้อความ ⇒ ใช้เป็นสำรองเท่านั้น · ห้ามวาง key จนโค้ดรองรับ |
| (ระดับ 2) | เวลาบริการอ่านจาก env หรือคอลัมน์ชีต แทน SQLite อย่างเดียว | ตัดออกจาก TASK_003 (11 ธ.ค.) · จำเป็นเมื่อร้านจริงอยู่บนเซิร์ฟเวอร์ที่ไม่มี Shell หรือดิสก์ถาวร · เปลี่ยนสัญญากับ Apps Script |
| (ระดับ 2) | เลือกฐานข้อมูลสำหรับหลายร้าน: SQLite + Render เสียเงินพร้อมดิสก์ถาวร (แบบคลินิก) vs PostgreSQL แบบเสียเงิน | แยกออกจาก TASK_003 แล้ว (11 ธ.ค.) · ตัดสินใจตอนเข้าระดับ 2 เขียนเหตุผลเป็นเอกสารก่อน · ถ้าเลือก Postgres ต้องทำที่ template ก่อน |
| (รอลูกค้า) | เลือกช่างรายคน | ร้านตัดผม (lead จาก Facebook) อาจต้องการ |
| (รอลูกค้า) | หน้าจองคิว LIFF · Dashboard เจ้าของร้าน | เส้นทางเว็บขั้นสูง |

## เสร็จแล้ว
- **TASK_008 ปุ่มยืนยัน** (PR #8, 12 ธ.ค.) — Quick Reply `✅ ยืนยันจอง`/`✏️ แก้ไข` และ `✅ ยืนยันยกเลิก`/`↩️ ไม่ยกเลิก` · `ไม่ยกเลิก` ตอบข้อความคงที่ไม่เรียก AI · Claude ตรวจ: เทสต์ทุกไฟล์ผ่านบน 3.11/3.13 · **ปุ่มขึ้นบน LINE จริงแล้ว** · จอง/ยกเลิกผ่านด้วย Gemini
- **กฎขีดฆ่าแถวที่ยกเลิก** (PR #7) — `setupSheets` สร้างกฎเอง · ชีต Demo ขีดฆ่าแล้ว
- **Gemini เป็น AI หลัก + ข้อ 8 ผ่าน** (12 ธ.ค. ค่ำ) — หลังตั้ง `GEMINI_TIMEOUT_MS=15000`: `answered by gemini` · `propose_booking tool call received` · `draft stored` · บันทึก/ยกเลิกลงชีตสำเร็จ
- **ทดสอบบน LINE หลังงาน production readiness (12 ธ.ค.)** — ถามราคา (1,290 · ไม่แต่งโปรโมชัน) ✓ · "วันมะรืน 11 โมง" คำนวณวันถูก ✓ · จอง → สรุป → "ยืนยัน" → แถวขึ้นชีต ✓ · ยกเลิก 2 ขั้น (แสดงคิว → "ยืนยัน") → ชีต "ยกเลิกแล้ว" ✓ · Apps Script ตัวเดิมใช้กับโค้ดใหม่ได้ · แถวยกเลิกขีดฆ่าเป็นสีเทา ✓ · ข้อ Gemini: ยังไม่พิสูจน์ (ดู Backlog)
- **ตรวจงาน production readiness (12 ธ.ค.)** — push เข้า main ตรง ไม่มีสเปก (ขัด WORKFLOW) · Claude ตรวจย้อนหลัง: เทสต์ครบทุกไฟล์ผ่านบน Python 3.11 · `node apps_script/test_code.js` ผ่าน · ไม่เจอบั๊กที่ต้อง revert · สิ่งที่ต้องตามเก็บอยู่ใน TASK_006
- **CLAUDE.md** (12 ธ.ค.) — กติกาให้ Claude Code: ห้าม push main/merge · ไม่มีสเปก = ไม่แก้โค้ด · ห้ามแก้ prompt/`Code.gs` ถ้าสเปกไม่สั่ง · ส่วน A แล้วหยุด · รายงานลง `reports/TASK_XXX.md`
- **Revoke OpenAI key** ที่หลุดในภาพหน้าจอ 10 ธ.ค. (12 ธ.ค.)
- **TASK_003** ตั้งค่ารายร้านได้ 7 ค่า + ค่ารวมเป็นสำรอง · helper `shop_env.py` (ไม่โหลด `.env`) · `GEMINI_MODELS` default เป็น 3.5 · health แสดงค่าที่ใช้จริง · README แก้ชื่อ OA · merge แล้ว (PR #6) · Claude รันเทสต์ซ้ำบน 3.11 และ 3.13 + ทดสอบว่าเทสต์ไม่ขึ้นกับ `.env` ของเครื่อง · ยังไม่ได้เห็นค่า `settings` บน Render จริง (health ต้องใช้ admin key แล้ว)
- **Deploy Demo (10 ธ.ค.)** — ชีตใหม่ + Apps Script บน Google จริง · Render Free `nailly-demo` · LINE webhook · ทดสอบบน LINE ผ่าน 10/10
- **Apps Script + ชีตใหม่ของ Demo** (`apps_script/`) — ทดสอบกับ Google จริงแล้ว (10 และ 12 ธ.ค.)
- **TASK_002** google-genai 0.3.0 (yanked) → 3.8.0 · merge แล้ว (PR #2) · `smoke_gemini.py` PASS ด้วย `gemini-3.5-flash-lite` บนเครื่อง Human Lead
- **HANDOFF_DEV.md ฉบับ Demo** (PR #3) · **TASK_001** ข้อความ medical guard ตั้งผ่าน env ได้ (PR #1)
- repo `demo-nail-salon-bot` (Private) สร้างจาก template · README · PROJECT_CONTRACT ฉบับ Demo · WORKFLOW + STATUS + สเปก task + ชุดข้อมูล Demo
- LINE OA `Nailly Studio` + Messaging API ใต้ Provider **Next Brain**
- เว็บ nextbrainth.com ปรับตำแหน่ง + หน้าเกี่ยวกับเรา + privacy.html + og-image (repo `nextbrainth-web`)
- Fastwork: งานแชตบอต (ปรับราคา 1,500 / 3,900 / 6,900) และงาน Excel/CSV ด้วย Python (1,000 / 1,900 / 3,500) อนุมัติแล้ว

## ข้อเท็จจริงของระบบ (อย่าเดา ให้ดูที่นี่)
| เรื่อง | ค่า |
| --- | --- |
| Repo ต้นฉบับ (คลินิกทันตกรรม, รันจริง) | `Peterthawong/ai-chatbot-template` · Render แบบเสียเงิน · รัน 2 OA: Demo คลินิก + OA Next Brain (รับลูกค้า) · Provider `Thunder-Dev` · ยังไม่มีงาน 003 / production readiness |
| ชื่อช่องที่ส่งให้ Apps Script | `sheets_service.py` ส่งชื่อลูกค้าในช่อง `patient_name` — **ห้ามเปลี่ยน** ไม่อย่างนั้นต้องแก้ Apps Script ให้ตรงกัน · `actor_type 'patient'` ใน `db.py` ใช้ภายใน |
| Repo Demo ร้านเล็บ | `Peterthawong/demo-nail-salon-bot` · Render **Free** service `nailly-demo` · `https://nailly-demo.onrender.com` · prefix env `DEFAULT_` · webhook `/bot/default/webhook` |
| env บน Render Demo | ใส่จาก `demo-data/env_demo_nailly.txt` เท่านั้น — **อย่าวาง `.env.example` หรือ `.env` ทั้งไฟล์** · `AI_PROVIDER_ORDER=gemini,groq` · `GEMINI_TIMEOUT_MS=15000` (**ห้ามลบ** — ต่ำกว่า 10000 Gemini ใช้ไม่ได้) · มี OpenAI key ค้าง (ลบได้) · ยังไม่มี `ADMIN_API_KEY` / `DEFAULT_ADMIN_IDS` |
| `/health/{shop_id}` | ไม่ส่ง header `X-Admin-Key` = ได้แค่ `{"status":"ok"}` (ใช้ปลุก service ได้) · ส่ง key ที่ตรง `ADMIN_API_KEY` หรือ `{PREFIX}_ADMIN_API_KEY` = เห็นรายละเอียด + `settings` 7 ค่าพร้อมที่มา (`shop`/`global`/`default`) |
| Apps Script | โค้ดใน Google **ไม่ดึงจาก GitHub เอง** — แก้ `apps_script/Code.gs` แล้วต้องวางใหม่ + Deploy → Manage deployments → ดินสอ → New version (ห้าม New deployment = URL เปลี่ยน) · ต้องตั้ง Script property `APPS_SCRIPT_SECRET` (ไม่ตั้ง = ปฏิเสธทุก POST) |
| แท็บ คิว | ยกเลิก = เปลี่ยนคอลัมน์ สถานะ เป็น "ยกเลิกแล้ว" แถวไม่หาย · ขีดฆ่า/สีเทาด้วยกฎจัดรูปแบบตามเงื่อนไข `=$H2="ยกเลิกแล้ว"` ช่วง A2:J (สร้างโดย `setupSheets` · รันซ้ำได้) · คอลัมน์ J = LINE userId จริง ⇒ ซ่อนก่อนอัดคลิป (สัญญาข้อ 8) |
| พฤติกรรมแชต (production readiness + TASK_008) | ปุ่ม Quick Reply ตอนสรุปการจองและตอนถามยกเลิก (ปุ่มส่งคำว่า "ยืนยัน" / "ขอแก้ไข" / "ไม่ยกเลิก") · รวมข้อความที่ส่งติดกันภายใน 1 วินาทีเป็นคำตอบเดียว · ยกเลิกคิวต้องยืนยันอีกครั้ง · พิมพ์ "ยืนยัน" ตอนไม่มีร่าง = "ไม่พบข้อมูลการจอง" (TASK_009) · ข้อความที่มี "?" / "ไหม" / "หรือ" ไม่นับเป็นยืนยัน · ร่างการจองหมดอายุ 30 นาที · ส่งรูป/ไฟล์ = ตอบว่าได้รับแล้ว + แจ้งแอดมิน · ไม่ตอบในกลุ่ม · บอทจำชื่อ/เบอร์/บริการล่าสุดของลูกค้า (หายเมื่อ Render หลับ) |
| Render Free | หลับหลังไม่มีคนใช้ 15 นาที · **ปลุกด้วยการเปิด `/health/default` ในเบราว์เซอร์ก่อนอัดคลิป** · SQLite หายทุกครั้งที่หลับหรือ deploy (คิวในชีตยังอยู่) · **ไม่มี Shell/SSH** ⇒ ทุกบริการนับ 60 นาที · รายละเอียดใน HANDOFF §0 |
| ผลต่อคลิป (Render Free) | คิวที่จองก่อน service หลับ **ยกเลิกผ่านแชตไม่ได้** และ **ไม่ถูกนับตอนเช็กคิวเต็ม** ⇒ จองและยกเลิกให้จบในช่วงที่ยังตื่น · อย่าทำคลิปโชว์คิวเต็ม/คิวยาวทับกัน |
| AI | Demo ตั้ง `gemini,groq` (ค่าเริ่มต้นในโค้ด = `groq,gemini`) · Gemini `gemini-3.5-flash-lite` ตอบ ~3–5 วินาที ฟรีแต่มีโควตา (เกินแล้วสลับ Groq เอง) · Groq `openai/gpt-oss-120b` (`DEFAULT_GROQ_API_KEY`, ตั้งรุ่นด้วย `GROQ_MODELS`) ตอบ ~1 วินาที แต่ถามซ้ำ/แข็ง · ผู้ให้บริการที่โดน 429 พัก 60 วินาที (`gemini-2.5-*` → 404) · Gemini ส่งเครื่องมือจองคิวด้วย (`AI_BOOKING_TOOL` ไม่ตั้ง = เปิด) · โค้ดรองรับแค่ `openai`/`groq`/`gemini` |
| ทดสอบ Gemini จริง | `smoke_gemini.py` (Human Lead รัน · key ผ่าน `Read-Host` เท่านั้น) — ยังไม่ครอบเส้นทางเครื่องมือจองคิว (TASK_006) |
| ค่ารายร้าน (TASK_003) | `PRICE_GUARD_MODE`, `MEDICAL_GUARD_MODE`, `BOOKING_CLAIM_GUARD_MODE`, `MEDICAL_GUARD_MESSAGE`, `KNOWLEDGE_CACHE_TTL`, `SHOP_CAPACITY`, `DEFAULT_SERVICE_MINUTES` ตั้งเป็น `{PREFIX}_{ชื่อ}` ได้ → ค่ารวม → ค่าเริ่มต้นในโค้ด · helper `shop_env.py` (ห้าม `load_dotenv`) · `DEFAULT_SERVICE_MINUTES` คือค่ารวมเสมอ (ของร้าน default = `DEFAULT_DEFAULT_SERVICE_MINUTES`) |
| LINE userId | แยกตาม Provider — ADMIN_IDS ของคลินิก (Thunder-Dev) ใช้กับ Nailly (Next Brain) ไม่ได้ |
| Python | เซิร์ฟเวอร์ 3.11 (Dockerfile) · NB 3.11 · PC 3.13 — Claude รันเทสต์ซ้ำบน 3.11 ทุกครั้งที่ตรวจ |
| เทสต์ | `test_*.py` เป็นสคริปต์ `python` ธรรมดา ไม่ใช่ pytest · Apps Script: `node apps_script/test_code.js` · `test_dates` ล้มเฉพาะใน sandbox ของ DeepSeek (`mkdtemp`) ไม่ใช่บั๊ก |
| เครื่องมือ | **Claude Code ใน VS Code** = คนเขียนโค้ด (กติกาใน `CLAUDE.md`) · **Claude แชต** = เขียนสเปก + ตรวจ: อ่าน repo ผ่าน GitHub และอ่านไฟล์ในโฟลเดอร์ `D:\Projects\demo-nail-salon-bot` ผ่านแอป Claude desktop (shell บนเครื่องยังใช้ไม่ได้ ⇒ รันเทสต์จากโค้ดบน GitHub) · DeepSeek harness: เลิกใช้เป็นหลักแล้ว |
| ความลับ | `Documents\nailly-secrets.txt` บนเครื่อง · env บน Render · **ไม่อยู่ใน repo** |

## การตัดสินใจที่ทำไปแล้ว (ไม่ต้องถามซ้ำ)
- **ตำแหน่งแบรนด์:** "Next Brain — ผู้ช่วย AI บน LINE สำหรับธุรกิจที่ต้องนัดหมาย" · Automation หลังบ้าน (Excel/Python) เป็นบริการรอง
- **ความน่าเชื่อถือ:** ไม่ใช้รีวิว/ตัวเลขที่ไม่จริง · ใช้ Demo + เรื่องผู้ก่อตั้งแทน · ใช้ "เรา" กับแบรนด์ "ผม" กับผู้ก่อตั้ง ไม่อ้างว่ามีทีม
- **ร้านสมมติ:** ชื่อ OA `Nailly Studio` (ไม่มีคำว่า Demo เพื่อคลิปสมจริง) แต่บอกว่าเป็นร้านตัวอย่างในข้อความสถานะ ข้อความต้อนรับ ข้อมูลร้าน และแคปชันคลิป
- **Provider LINE ใหม่ใช้ชื่อ Next Brain** — ร้านลูกค้าในอนาคตอยู่ใต้ Provider เดียวกัน
- **Demo รันบน Render Free แยก service** — ไม่รวมกับเซิร์ฟเวอร์คลินิกเพราะค่ารวมชนกัน
- **ทดลองของใหม่ที่ repo Demo ก่อน** แล้วค่อยนำไป template (ข้อยกเว้นที่อนุมัติ: template = ระบบที่รันจริง)
- **ยังไม่ย้ายไป PostgreSQL (8 ธ.ค.)** — ตัดสินใจอีกครั้งตอนเข้าระดับ 2
- **google-genai 3.8.0** (8 ธ.ค.) — pin เลขตรงตัว · Gemini ใช้ `gemini-3.5-flash-lite`
- **งานอัปเดต dependency ต้องรัน smoke test ด้วย key จริงก่อน merge** ไม่ใช่หลัง merge
- **Groq เป็น AI หลักของ Demo** (8 ธ.ค.) — ฟรีและตอบเร็ว · key แยก `nailly-demo` · โควตานับรวมทั้ง organization
- **ยอมรับข้อจำกัด Render Free สำหรับระดับ 1** (8 ธ.ค.) — ไม่จ่าย Render หรือแก้โค้ดเพื่อเรื่องนี้
- **Medical guard ของ Demo คง `block`** (8 ธ.ค.) — ข้อความอยู่ใน `env_demo_nailly.txt`
- **TASK_003 ขอบเขต** (11 ธ.ค.) — อนุญาตแตะ `config.py`/`db.py`/`ai_agent.py` + `main.py` (health) + ไฟล์ใหม่ `shop_env.py` · ไม่รวมเวลาบริการจากชีตและเรื่องฐานข้อมูล · helper ห้ามโหลด `.env` เพื่อไม่ให้เทสต์ขึ้นกับเครื่อง
- **Claude Code แทน DeepSeek เป็นคนเขียนโค้ด** (12 ธ.ค.) — คนตรวจต้องเป็น Claude อีก session · ส่งงานผ่าน branch + `reports/TASK_XXX.md` · Claude แชตเข้าถึงโฟลเดอร์ repo บนเครื่องได้
- **เก็บงาน production readiness ไว้ ไม่ revert** (12 ธ.ค.) — เทสต์ผ่านและทดสอบบน LINE ผ่าน · ตามเก็บใน TASK_006 แทน
- **ขีดฆ่าแถวที่ยกเลิกด้วยกฎจัดรูปแบบของชีต ไม่ใช่ให้สคริปต์ขีดตอนยกเลิก** (12 ธ.ค.) — คนในร้านแก้สถานะเองก็ขีด · เปลี่ยนกลับเส้นก็หาย · ไม่แตะเส้นทางจอง/ยกเลิก
- **วาง `Code.gs` ใน Google ให้ตรงกับ repo เสมอ** (12 ธ.ค.) — โค้ดใน repo ต้องเป็นตัวที่รันจริง
- **ถ่ายคลิปหลังมีปุ่มยืนยัน (TASK_008)** (12 ธ.ค.) — ปุ่มแบบ message action ส่งคำที่ระบบรู้จักอยู่แล้ว ไม่ใช้ postback
- **Gemini เป็น AI หลักของ Demo** (12 ธ.ค. ค่ำ) — แทน Groq: ตอบเป็นธรรมชาติกว่าและสรุปการจองได้ในรอบเดียว · ฟรี · Groq เป็นสำรอง · OpenAI พักไว้ (429) · ก่อนใช้กับร้านจริงต้องตัดสินใจเรื่องข้อมูลผ่าน Gemini แบบฟรี + เขียนใน `privacy.html`

## งานธุรกิจค้าง
- [ ] ถ่ายคลิป TikTok 1–5 ตามเอกสาร "สคริปต์ TikTok 5 คลิปแรก" หลัง TASK_008 (คลิปจอง/ยกเลิก: โชว์การกดปุ่ม)
- [ ] เติม `[ชื่อของคุณ]` และพื้นหลังในหน้า "เกี่ยวกับเรา" ของ nextbrainth.com (ทั้ง TH/EN)
- [ ] เติม `[ ]` ใน `privacy.html` (ผู้ให้บริการ AI, เซิร์ฟเวอร์, ระยะเวลาเก็บข้อมูล) — ผู้ให้บริการ AI ตอนนี้: Google Gemini (หลัก) + Groq (สำรอง)
- [ ] เช็กว่า nextbrainth.com อัปเดตแล้ว + ปุ่ม LINE เปิดหน้าเพิ่มเพื่อนถูกบัญชี
- [ ] Lead ร้านตัดผม (กลุ่ม Facebook หาจ้างทำเว็บไซต์) — คอมเมนต์ + DM ตามที่ร่างไว้ · ถามเรื่องเลือกช่าง
- [ ] แก้โปรไฟล์ Fastwork ที่เขียนว่าใช้ n8n → เขียนด้วย Python

## คำถามที่ยังเปิดอยู่
- Render `nailly-demo` deploy อัตโนมัติทุกครั้งที่ main เปลี่ยนหรือไม่ (หลัง merge PR #7/#8 โค้ดใหม่ขึ้นภายในไม่กี่นาที — น่าจะ auto แต่ยังไม่ยืนยันในหน้า Settings)
- nextbrainth.com โฮสต์ที่ไหน (deploy อัตโนมัติจาก GitHub หรือไม่)
- ชีตคลินิกทันตกรรมมีแท็บ/คอลัมน์อะไร (Apps Script ของคลินิกไม่อยู่ใน repo) — ต้องรู้ก่อน TASK_004
