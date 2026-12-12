# รายงาน TASK_007 — Claude เป็นผู้ให้บริการ AI + ตั้งลำดับ/รุ่นรายร้าน

branch: `task-007-claude-provider` (แตกจาก `main` ที่ `5204da1`) · ผู้เขียน: Claude Code · **ยังไม่ merge — รอ Claude แชตตรวจและ Human Lead merge**

---

## 1. `git show --stat` ทุก commit

```
260777d feat(config): read AI provider keys and models per shop
 config.py | 47 +++++++++++++++++++++++++++++++++++++++++++++++++++++++++++----
 1 file changed, 43 insertions(+), 4 deletions(-)
225c5c2 feat(ai_agent): read AI provider order per shop
 ai_agent.py | 30 +++++++++++++++++++++++++++---
 1 file changed, 27 insertions(+), 3 deletions(-)
8e5106c feat(ai_agent): add Claude provider with booking tool
 ai_agent.py | 170 ++++++++++++++++++++++++++++++++++++++++++++++++++++++++++--
 1 file changed, 167 insertions(+), 3 deletions(-)
974d26c test(ai_agent): cover Claude provider and per-shop AI settings
 test_claude_provider.py | 445 ++++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 445 insertions(+)
62e31f2 test(ai_agent): add live Claude smoke script
 smoke_claude.py | 107 ++++++++++++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 107 insertions(+)
5b200ae docs(readme): document Claude provider and per-shop AI settings
 .env.example   |  6 ++++++
 HANDOFF_DEV.md | 27 +++++++++++++++++++++++++++
 README.md      | 25 +++++++++++++++++++++++++++
 3 files changed, 58 insertions(+)
```

(commit `docs(report): TASK_007` ที่เพิ่มไฟล์นี้ดูด้วย `git log --oneline -8`)

ไม่ได้แตะ: prompt ของ AI, `main.py`, `db.py`, `sheets_service.py`, `shop_env.py`, `apps_script/`, `demo-data/`, `SHOP_ENV_SUFFIXES`, `requirements.txt` (ไม่เพิ่ม dependency — ใช้ `httpx` เดิม)

## 2. ผลเทสต์ (exit code จริง)

`python --version` = **Python 3.13.3** (`.venv` บนเครื่อง Claude Code) · ไม่ได้รันบน 3.11 (เวอร์ชันของเซิร์ฟเวอร์) — ให้ Claude แชตรันซ้ำบน 3.11

| ไฟล์ | ก่อนแก้ (baseline บน `main`) | หลังแก้ |
| --- | --- | --- |
| test_admin_bookings | 0 | 0 |
| test_booking | 0 | 0 |
| test_cancel | 0 | 0 |
| test_capacity | 0 | 0 |
| test_claim_failure | 0 | 0 |
| test_claim_race | 0 | 0 |
| **test_claude_provider** (ใหม่) | — | **0** (79 checks, 0 failed) |
| test_commits | 0 | 0 |
| test_commit_validation | 0 | 0 |
| test_config | 0 | 0 |
| test_confirm | 0 | 0 |
| test_dates | 0 | 0 |
| test_db_slot | 0 | 0 |
| test_draft_safety | 0 | 0 |
| test_guard | 0 | 0 |
| test_health | 0 | 0 |
| test_medical_message | 0 | 0 |
| test_production_readiness | 0 | 0 |
| test_propose_booking | 0 | 0 |
| test_propose_fix | 0 | 0 |
| test_quick_reply | 0 | 0 |
| test_retry_guard | 0 | 0 |
| test_set_service | 0 | 0 |
| test_sheets_contract | 0 | 0 |
| test_shop_settings | 0 | 0 |
| `node apps_script/test_code.js` | 0 | 0 |

ไม่มีไฟล์ที่เคยผ่านแล้วล้ม · ไม่ได้ลบ/แก้เทสต์เดิม
`python smoke_claude.py` ไม่มี key → `SKIP: no key` exit 0 · **ยังไม่ได้รันกับ key จริง** (Human Lead รัน)

ข้อสังเกต: ระหว่างทำ ผมรันเทสต์ผ่าน Git Bash แล้ว `test_quick_reply` ล้มด้วย `UnicodeEncodeError` (console cp874 พิมพ์ emoji ไม่ได้) ไม่เกี่ยวกับโค้ด — รันซ้ำด้วย `PYTHONUTF8=1` ผ่าน และตัวเลขในตารางด้านบนมาจากการรันผ่าน PowerShell ตามคำสั่งใน `CLAUDE.md`

## 3. สิ่งที่เบี่ยงจากสเปก / ข้อตัดสินใจที่ควรตรวจ

ไม่มีการเบี่ยงจากสเปกหรือคำตอบที่อนุมัติ ยกเว้นรายการเล็กต่อไปนี้ที่แจ้งไว้เพื่อให้ตรวจ:
1. `_provider_order(shop_id)`: ค่าลำดับที่ไม่มีชื่อผู้ให้บริการที่รู้จักเลย (เช่นพิมพ์ผิดทั้งหมด) ถือว่า "ไม่ได้ตั้ง" แล้วถอยไประดับถัดไป — ส่วน A เสนอไว้ ไม่ขัดสเปก (สเปกไม่ระบุกรณีนี้) · `PROVIDER_ORDER` ที่อ่านตอน import คงไว้เป็นค่าสำรองสุดท้าย
2. `_call_groq` เพิ่มพารามิเตอร์ท้ายสุด `models=None` (ไม่ส่ง = `GROQ_PRIMARY_MODELS` เดิม) เพื่อให้รุ่น Groq รายร้านทำงานโดยเทสต์เดิมที่เรียก `_call_groq` ตรง ๆ ไม่พัง
3. `_call_claude` เรียก `_cool_if_fatal` เฉพาะเมื่อ status ∈ {401,402,403,404,429} — ไม่ปล่อยให้ regex สำรองใน `_cool_if_fatal` (ที่ดู `repr(exc)`) ทำงานกับ 400/5xx/timeout ของ Claude เพื่อรับประกัน "ไม่พัก"
4. `smoke_claude.py` import ฟังก์ชันภายในของ `config` (`_model_list`, `_claude_effort`) เพื่อใช้โค้ดอ่านค่าตัวเดียวกับเซิร์ฟเวอร์ (ตามข้อกำหนด "ค่าเดียวกับเซิร์ฟเวอร์") แทนการเขียนซ้ำ · system prompt ในสคริปต์สั้นกว่าของเซิร์ฟเวอร์
5. ไม่ได้อัปเดต `STATUS.md` (งานของ Claude แชต/Human Lead ตาม WORKFLOW)
6. Git แจ้ง `LF will be replaced by CRLF` ตอน add ไฟล์ใหม่ 2 ไฟล์ (ตั้งค่า autocrlf ของเครื่อง) — ไม่กระทบเนื้อหา

## 4. สิ่งที่ยังไม่พิสูจน์ + สิ่งที่ Human Lead ต้องทำหลัง merge

ยังไม่พิสูจน์:
- **ยังไม่เคยเรียก Claude API จริงเลย** — เทสต์ทั้งหมด mock `httpx` · รูปแบบ response/ error body ที่ใช้อิงเอกสาร
- **400 เรื่องวงเงินที่ตั้งเอง: ยังไม่พิสูจน์** — 400 ทุกแบบไม่พัก (ตามที่อนุมัติ) และ log `error_type=` จาก body เพื่อดูรูปแบบจริงทีหลัง
- ค่า `error.type` ของ 429/529/402 (`rate_limit_error`/`overloaded_error`/`billing_error`) ยังไม่ได้ยืนยันกับเอกสาร — การพักยึด status code ไม่พึ่งค่านี้
- effort `low` จะเรียก `propose_booking` สม่ำเสมอกับ system prompt จริง (ยาว) หรือไม่ — smoke ใช้ prompt สั้น · ถ้าไม่สม่ำเสมอ ลอง `CLAUDE_EFFORT=medium`
- `max_tokens = max(AI_MAX_TOKENS, 2048)` พอสำหรับ thinking + คำตอบ + แท็กหรือไม่ — ยังไม่วัด
- `/health/{shop_id}` ยังไม่แสดง `claude` ใน `providers` และเตือน "no AI provider key set" ผิดถ้าร้านมีแต่ key ของ Claude (`main.py` นอกขอบเขต — จดใน HANDOFF_DEV.md แล้ว) · ยืนยันด้วย log `answered by claude`
- ไม่ได้รันบน Python 3.11 · ไม่ได้ทดสอบบน LINE จริง

Human Lead ต้องทำ (ตามสเปก "หลัง merge"):
1. Claude Console: สร้าง API key ใหม่ + **ตั้งวงเงินรายเดือน (spend limit)** ก่อนใช้ · เก็บใน `Documents\nailly-secrets.txt`
2. รัน `smoke_claude.py` บนเครื่อง (key ผ่าน `Read-Host`) → ต้อง `PASS` ทั้ง `general` และ `booking-tool` **ก่อน**ตั้งบน Render
3. Render `nailly-demo`: เพิ่ม `DEFAULT_ANTHROPIC_API_KEY` · ทดลอง `DEFAULT_AI_PROVIDER_ORDER=claude,gemini,groq` → log ต้องเห็น `answered by claude` และตอนจองได้สรุปพร้อมปุ่ม (Render ไม่ต้องแก้ env เดิม — ไม่ตั้งอะไรใหม่ = พฤติกรรมเดิม)
4. เทียบกับ Gemini ด้วยข้อความชุดเดิมแล้วเลือกลำดับ
5. `apps_script/` ไม่ได้แก้ — ไม่ต้องวางโค้ดใหม่ใน Google

---

## 5. ผลส่วน A ฉบับเต็ม (7 ข้อ)

### 5.1 สถานะ git
`git checkout main` + `git pull` → `Already up to date` · `git status -sb` = `## main...origin/main` ไม่มีไฟล์ค้าง · HEAD = `5204da1 docs(tasks): add TASK_007 Claude provider spec` (ก่อนแตก branch)

### 5.2 ผู้ให้บริการเดิมและ provider loop
(เลขบรรทัดเป็นของ `main` ก่อนแก้)

**history**: `_trim_history_budget` (`ai_agent.py:1832`) คืน `{"role","text"}` role = `user` / `model` เท่านั้น (บันทึกที่ `_save_turn_history` :1863) · openai/groq แปลง `model`→`assistant` (:1562, :1686) · Gemini ใช้ role เดิม · `claude` ใช้การแปลงแบบเดียวกัน + รวม turn ซ้ำ role + ตัด turn นำที่ไม่ใช่ user (ข้อ 6 ของคำตอบ)

**แปลงเครื่องมือเป็นแท็กร่างการจอง**: `_booking_draft_tag_from_tool_calls(tool_calls, shop_id)` (:1514) รับ `[{"function":{"name","arguments"}}]` (`arguments` เป็น str หรือ dict ก็ได้ :1538) คืน `[BOOKING_DRAFT:{json}]` และ log `propose_booking tool call received` · **`claude` ใช้ซ้ำ** โดยห่อ block `tool_use` เป็น `{"function":{"name":..,"arguments":input}}` ไม่เขียนตัวแปลงใหม่ · schema เครื่องมือสร้างจาก `_propose_booking_tool()` (:1488) แปลงชื่อ field (`parameters`→`input_schema`) ไม่เขียน schema ซ้ำ

**`_cool_if_fatal` / `_provider_ready`** (:1628-1671): ใช้กับ `claude` ได้ตรง ๆ · 404/401/403 พักยาว `COOLDOWN_AUTH` (900s) · 429 พักสั้น `COOLDOWN_RATE` (60s) · 529/5xx ไม่ถูกพัก · **402 ยังไม่มีแขน** ⇒ เพิ่มในส่วน B (อนุมัติแล้ว) · 400 ไม่พัก

**loop `ask_shop_ai`** (:1971-2029): key มาจาก `config[...]` · `pkey` เป็น conditional ซ้อน (:1977) ⇒ เพิ่มกรณี `claude` · timeout อ่านจาก env ทุกครั้ง (`OPENAI_TIMEOUT`, `GROQ_TIMEOUT`, `GEMINI_TIMEOUT_MS`)

### 5.3 จุดที่อ่านค่าที่เกี่ยวข้อง
| ค่า | ที่ไหน (ก่อนแก้) |
| --- | --- |
| `PROVIDER_ORDER` | `ai_agent.py:40-44` อ่านตอน import · ใช้ที่ :1976, :2028 · **ไม่มีเทสต์อ้างชื่อนี้โดยตรง** |
| `AI_PROVIDER_ORDER` | `ai_agent.py:42` · เทสต์ 6 ไฟล์ตั้ง `os.environ["AI_PROVIDER_ORDER"]="groq"` ก่อน import: `test_commit_validation`, `test_production_readiness`, `test_propose_booking`, `test_propose_fix`, `test_quick_reply`, `test_retry_guard` |
| `GROQ_MODELS` | `ai_agent.py:32-38` (`_load_groq_models` → `GROQ_PRIMARY_MODELS` ตอน import) ใช้ใน `_call_groq` :1569 · ไม่อยู่ใน `config.py` |
| `GEMINI_MODELS` | `config.py:139` → `config["models"]` (ค่ารวมเท่านั้น) |
| `OPENAI_MODELS` | `config.py:131` → `config["openai_models"]` (ค่ารวมเท่านั้น) |
| เอกสาร | `.env.example`:3,21,22 · `README.md`:56 · `HANDOFF_DEV.md`:682-774 · `demo-data/env_demo_nailly.txt`:23,28 (ห้ามแก้) · `STATUS.md` |

เทสต์ที่เรียก `_call_groq` ตรง ๆ: `test_production_readiness` (:291), `test_propose_booking` (:349) · `test_quick_reply` patch `_call_groq` (:103) — ทั้งหมดยังผ่านเพราะพารามิเตอร์ใหม่ `models` เป็นค่าเริ่มต้น `None`

### 5.4 รายการ env ใน `config.py` / `inspect_shop_env`
- `SHOP_ENV_SUFFIXES` (`config.py:28`): ใช้ค้นหาร้านจาก env — สเปกห้ามเพิ่ม ⇒ ไม่เพิ่ม
- `inspect_shop_env` (`config.py:63-74`): เก็บแค่ `SET`/`MISSING` ⇒ เพิ่ม `ANTHROPIC_API_KEY` ที่นี่ (ทำแล้ว)
- **ไม่พบ blocklist ซ่อนค่า key ที่ใดในโค้ด** (`logging_config.py` ไม่มี redact key · health แสดง `SET`/`MISSING` · redact ใน `ai_agent.py:405-411` เป็นของเบอร์โทร) ⇒ ข้อกำหนด "ซ่อนค่า" = ไม่ log key เลย (ยืนยันแล้วในคำตอบข้อ 5)
- `main.py:561-565` `providers` มีแค่ openai/groq/gemini — นอกขอบเขต (ดูคำตอบข้อ 1)
- `config.py` มี `load_dotenv()` (:6) อยู่เดิม · `shop_env.shop_setting` ไม่โหลด `.env` ⇒ การอ่านรายร้านใหม่ใช้ `shop_setting`

### 5.5 ยืนยันกับเอกสาร Claude API (ดึงจริง 12 ธ.ค. 2026)
| ข้อ | ผล | URL + ข้อความอ้างอิง |
| --- | --- | --- |
| `anthropic-version` | `2026-10-21` (ล่าสุด) | `https://platform.claude.com/docs/en/api/versioning.md` — "you must send an `anthropic-version` request header. For example, `anthropic-version: 2026-10-21`." · "Anthropic recommends using the latest API version whenever possible." |
| ตัด temperature/top_p/top_k | ยืนยัน | versioning.md — "The `temperature`, `top_p`, and `top_k` request parameters are removed. A request that sends any of them returns a 400 error on every model." |
| `system` | field บนสุด | `https://platform.claude.com/docs/en/api/messages/create.md` — "`system: optional string or array of TextBlockParam` — System prompt." |
| `max_tokens` | required · thinking นับรวม | create.md — "`max_tokens: number` — The maximum number of tokens to generate before stopping." · `https://platform.claude.com/docs/en/build-with-claude/effort` — "Thinking counts toward `max_tokens` even when the thinking content isn't returned." (Sonnet 5.5) · "Thinking is on by default and counts toward `max_tokens`, so leave room for it." (Haiku 5.5) |
| ชื่อ/ตำแหน่ง effort + ค่าที่รับ | `output_config.effort` · `low`/`medium`/`high`/`xhigh`/`max` | effort — "**Messages API**: Set `output_config.effort` on the request. With no value, the model's default level applies." · ตาราง Effort levels: `max` `xhigh` `high` `medium` `low` · ค่าเริ่มต้น "`medium` on Claude Opus 5.5 and Claude Haiku 5.5, `high` on other models" · "Don't pass `adaptive` as an `effort` value: `adaptive` is a thinking mode, not an effort level." |
| effort `low` กับ Haiku 5.5 | เหมาะกับ chat แต่เสี่ยงข้ามขั้นตอนในพรอมต์ยาว | effort — "Use `low`, the cheapest and fastest level, for chat, short tool tasks, and simple, high-volume requests. In long agent prompts, the model is more likely to skip a search, stop early, or skip a check at `low`." |
| `stop_reason` ตอนเรียกเครื่องมือ | `"tool_use"` | create.md — "`"tool_use"`: the model invoked one or more tools" (ค่าอื่น: `end_turn`, `max_tokens`, `stop_sequence`, `pause_turn`, `refusal`, `model_context_window_exceeded`) |
| block `tool_use` | `{"type":"tool_use","id","name","input"}` | create.md — `{"type": "tool_use", "id": "toolu_01D7FLrfh4GYq7yT1ULFeyMV", "name": "get_stock_price", "input": {"ticker": "^GSPC"}}` |
| block `thinking` | `type:"thinking"`, `thinking: string`, `signature: string` | create.md (response schema) — "`thinking: string` — The text of Claude's thinking process for this block." · "`signature: string` — A value used to verify that this thinking block was generated by Claude…" |
| tool schema | `name`, `description`, `input_schema` (type object) | create.md — "`input_schema` — JSON schema for the tool `input` shape that the model will produce in `tool_use` output content blocks." |

ที่ยืนยันไม่ได้: ตัวอย่างเต็มของ block `thinking` ใน response (เห็นแต่สคีมา) · รูปแบบ body ของ error 429/529/402 และค่า `error.type` ที่สเปกระบุ — จึงไม่พึ่งค่านี้ในการตัดสินพัก

### 5.6 การออกแบบที่เสนอ (และสิ่งที่ทำจริง)
- `_call_claude(api_key, models, system_instruction, history, user_message, shop_id, timeout_sec=15.0, enable_booking_tool=False, effort="low")` คืนข้อความหรือ `None` แบบเดียวกับ `_call_openai`
- body: `model`, `max_tokens`, `system`, `messages`, `tools` (เมื่อเปิด), `output_config:{effort}` (เมื่อค่าถูกต้อง) · ไม่ส่ง temperature/top_p/top_k/thinking/tool_choice
- ลำดับรายร้าน: `_provider_order(shop_id)` อ่านทุกครั้ง (รายร้าน → ค่ารวม → `PROVIDER_ORDER` ค่าสำรอง) · รุ่น/key/effort รายร้านอ่านใน `config.get_shop_config` ผ่าน `shop_setting`
- การพัก: ตามตารางใน HANDOFF_DEV.md (ตัดสินจาก status code เท่านั้น)
- `max_tokens = max(AI_MAX_TOKENS, 2048)` · effort ค่าเริ่มต้น `low` (เร็ว/ถูก เหมาะแชต · ความเสี่ยงอยู่ในตารางข้างบน)
- log: ชนิด exception + `status` + `error.type` เท่านั้น

### 5.7 baseline
Python 3.13.3 · เทสต์ 24 ไฟล์ทั้งหมด exit 0 · `node apps_script/test_code.js` exit 0 (ตารางในหัวข้อ 2 คอลัมน์ "ก่อนแก้")

---

## 6. คำตอบของ Human Lead ต่อส่วน A (6 ข้อ) และสิ่งที่ทำ

1. **health / main.py** → ไม่แก้ `main.py` · ใช้ log `answered by claude` ยืนยันแทน · จดใน `HANDOFF_DEV.md` ว่า `/health/{shop_id}` ยังไม่แสดง `claude` ใน `providers` (ทำแล้ว — task ถัดไปที่แตะ `main.py`)
2. **400 เรื่องวงเงิน** → พักเฉพาะ 402 · 400 ทุกแบบไม่พัก · log `error.type` จาก body ของ 400 (ไม่ log ข้อความลูกค้า/prompt) · รายงานว่า **"400 เรื่องวงเงิน: ยังไม่พิสูจน์"** (ข้อ 4) — ทำแล้ว เทสต์ C5/C8
3. **ค่าเริ่มต้น** → `CLAUDE_EFFORT=low` · `max_tokens = max(AI_MAX_TOKENS, 2048)` · ใช้ `output_config.effort` ตามเอกสาร · `smoke_claude.py` ใช้ค่าเดียวกัน (อ่านจาก `config._claude_effort` และ `CLAUDE_MIN_MAX_TOKENS` เดียวกับเซิร์ฟเวอร์) — ทำแล้ว
4. **`_cool_if_fatal` แขน 402** → พักยาว `COOLDOWN_AUTH` ตรวจจาก status code เท่านั้น ไม่มี regex "402" · เทสต์: 402 พัก claude + groq + openai + gemini · 400 ไม่พัก (ทั้ง claude และ groq) · 500 ที่ข้อความมี "402/429/401" ไม่พัก — ทำแล้ว
5. **ซ่อน key** → ไม่ log key + เพิ่มใน `inspect_shop_env` · เทสต์ C8 เรียก `_call_claude` ที่ล้ม 401/429/529/400/timeout แล้วตรวจว่า log ทั้งหมดไม่มี key, ข้อความลูกค้า, system prompt, `x-api-key` · ไม่ log request/headers — ทำแล้ว
6. **รวม turn role ซ้ำ** → รวมด้วย `"\n"` · ตัด turn แรกที่ไม่ใช่ user · เทสต์ C2 ครอบทั้งสองกรณี (และกรณีมีแต่ assistant) — ทำแล้ว
