# TASK 003 — ตั้งค่ารวมทั้งเซิร์ฟเวอร์ให้ตั้งรายร้านได้ (มีค่ารวมเป็นค่าสำรอง)

อนุมัติโดย: Human Lead (11 ธ.ค. 2026) — ส่ง task นี้ = อนุญาตแก้ core **3 ไฟล์**: `config.py` · `db.py` · `ai_agent.py`
(PROJECT_CONTRACT ข้อ 5) · **ไม่รวม** `main.py` และ `sheets_service.py` (ดูหัวข้อ "ส่วน B-เสริม")
Repo: demo-nail-salon-bot · branch ใหม่: `task-003-per-shop-settings` แตกจาก `main` ล่าสุด
อ่านก่อนเริ่ม: `PROJECT_CONTRACT.md` · `README.md` · `STATUS.md` · `HANDOFF_DEV.md` §0, §1, §29 · ไฟล์นี้ทั้งไฟล์

**ข้อยกเว้นที่อนุมัติแล้ว:** ทดลองที่ repo Demo ก่อน แล้ว Human Lead นำไปใช้กับ template (ระบบคลินิก) ใน TASK_004

ทำทีละส่วน ส่งผลของแต่ละส่วนก่อนไปส่วนถัดไป

---

## ปัญหา

ค่าเหล่านี้อ่านจาก env ชื่อรวม (ไม่มี prefix ร้าน) ⇒ ทุกร้านบนเซิร์ฟเวอร์เดียวกันต้องใช้ค่าเดียวกัน
ร้านลูกค้ารายแรกจะอยู่บนเซิร์ฟเวอร์เดียวกับร้านอื่นไม่ได้ ถ้าต้องการค่าต่างกัน (เช่น ร้านเล็บ `PRICE_GUARD_MODE=warn` แต่คลินิก `block`)

| ค่า | อ่านที่ (ณ วันเขียนสเปก — ยืนยันในส่วน A) | ค่าเริ่มต้นในโค้ด |
| --- | --- | --- |
| `PRICE_GUARD_MODE` | `ai_agent._guard_risky_reply` ผ่าน `_guard_mode()` | `warn` |
| `MEDICAL_GUARD_MODE` | `ai_agent._guard_risky_reply` ผ่าน `_guard_mode()` | `block` |
| `BOOKING_CLAIM_GUARD_MODE` | `ai_agent._guard_risky_reply` ผ่าน `_guard_mode()` | `block` |
| `MEDICAL_GUARD_MESSAGE` | `ai_agent._medical_guard_message()` | ข้อความเดิมของต้นแบบ (`_MSG_MEDICAL_GUARD_CUSTOMER`) |
| `KNOWLEDGE_CACHE_TTL` | `ai_agent.CACHE_TTL_SECONDS` — **อ่านครั้งเดียวตอน import** | `60` |
| `SHOP_CAPACITY` | `db._shop_capacity()` | `1` |
| `DEFAULT_SERVICE_MINUTES` | `db._service_minutes()` (ค่าสำรองเมื่อไม่มีแถวในตาราง `services`) | `60` |

หมายเหตุ: `BOOKING_CLAIM_GUARD_MODE` ไม่อยู่ในรายการเดิมของ STATUS แต่อยู่ในฟังก์ชันเดียวกันกับ guard อีกสองตัว จึงรวมไว้ด้วยเพื่อไม่ให้เหลือ guard ตัวเดียวที่ยังเป็นค่ารวม

---

## ผลลัพธ์ที่ต้องการ

### กติกาการอ่านค่า (ทุกค่าในตารางข้างบน)
1. **ค่ารายร้าน:** `{PREFIX}_{ชื่อเดิม}` — `PREFIX` = `shop_id.strip().upper()` แบบเดียวกับ `get_shop_config`
2. ถ้าไม่มี หรือเป็นค่าว่าง / มีแต่ช่องว่าง / ค่าไม่ถูกต้อง → **ค่ารวม** `{ชื่อเดิม}`
3. ถ้าไม่มี หรือค่าไม่ถูกต้อง → **ค่าเริ่มต้นในโค้ด** (ตามตารางข้างบน ห้ามเปลี่ยน)
4. **อ่านใหม่ทุกครั้งที่เรียก** ไม่ cache — เทสต์เดิมเปลี่ยน env ระหว่างรันและพึ่งพฤติกรรมนี้
   (`KNOWLEDGE_CACHE_TTL` ตอนนี้อ่านครั้งเดียวตอน import → เปลี่ยนเป็นอ่านทุกครั้ง)
5. `shop_id` ว่าง (`""`) → ข้ามขั้น 1 ใช้ค่ารวมเลย (= พฤติกรรมเดิมทุกอย่าง)

"ค่าไม่ถูกต้อง" ใช้นิยามเดิมของแต่ละค่า: guard mode ต้องอยู่ใน `GUARD_MODES` · ตัวเลขต้อง parse เป็น int ได้และ
`SHOP_CAPACITY`/`DEFAULT_SERVICE_MINUTES` ต้อง > 0 · `KNOWLEDGE_CACHE_TTL` ต้อง >= 0 · ข้อความต้องไม่ว่าง

### ตารางชื่อ env (ร้าน `default` ของ Demo เป็นตัวอย่าง)
| ค่ารวม (เดิม) | ค่ารายร้าน ร้าน `default` | ค่ารายร้าน ร้าน `nailly` |
| --- | --- | --- |
| `PRICE_GUARD_MODE` | `DEFAULT_PRICE_GUARD_MODE` | `NAILLY_PRICE_GUARD_MODE` |
| `MEDICAL_GUARD_MODE` | `DEFAULT_MEDICAL_GUARD_MODE` | `NAILLY_MEDICAL_GUARD_MODE` |
| `BOOKING_CLAIM_GUARD_MODE` | `DEFAULT_BOOKING_CLAIM_GUARD_MODE` | `NAILLY_BOOKING_CLAIM_GUARD_MODE` |
| `MEDICAL_GUARD_MESSAGE` | `DEFAULT_MEDICAL_GUARD_MESSAGE` | `NAILLY_MEDICAL_GUARD_MESSAGE` |
| `KNOWLEDGE_CACHE_TTL` | `DEFAULT_KNOWLEDGE_CACHE_TTL` | `NAILLY_KNOWLEDGE_CACHE_TTL` |
| `SHOP_CAPACITY` | `DEFAULT_SHOP_CAPACITY` | `NAILLY_SHOP_CAPACITY` |
| `DEFAULT_SERVICE_MINUTES` | `DEFAULT_DEFAULT_SERVICE_MINUTES` | `NAILLY_DEFAULT_SERVICE_MINUTES` |

**กับดัก:** ชื่อรวม `DEFAULT_SERVICE_MINUTES` ขึ้นต้นด้วย `DEFAULT_` ซึ่งเป็น prefix ของร้าน `default` ด้วย
ห้ามตีความ `DEFAULT_SERVICE_MINUTES` ว่าเป็นค่ารายร้านของร้าน `default` — มันคือค่ารวมเสมอ
ไม่อย่างนั้นร้านอื่นจะได้ค่าของร้าน `default` ไปใช้ · ต้องมีเทสต์ครอบข้อนี้

### ข้อห้ามของงานนี้
- **ไม่ตั้ง key รายร้าน = พฤติกรรมเหมือนเดิมทุกอย่าง** ⇒ env บน Render ของ Demo และคลินิกไม่ต้องแก้สักบรรทัด
- ห้ามเพิ่มชื่อใหม่ลง `SHOP_ENV_SUFFIXES` — ค่าเหล่านี้อย่างเดียวไม่ควรทำให้ระบบเห็นเป็นร้านใหม่
- ห้ามแตะ `main.py`, `sheets_service.py`, Apps Script, ตาราง `services`, ระบบกันจองชน (`BEGIN IMMEDIATE`)
- ห้ามเพิ่ม dependency · ห้ามแก้ prompt ของ AI · ห้าม refactor นอกฟังก์ชันที่ระบุ
- ห้ามแก้เทสต์เดิม ถ้าพบว่าจำเป็นต้องแก้ → **หยุดและรายงานในส่วน A** พร้อมเหตุผล
- ระวังชื่อซ้ำ: ในฟังก์ชันที่เรียก `_guard_risky_reply` (ราวบรรทัด 1776) มีตัวแปร local ชื่อ `_guard_mode`
  ซึ่งบังฟังก์ชัน `_guard_mode()` ระดับโมดูล — ห้ามเรียก `_guard_mode()` ในฟังก์ชันนั้นหลังบรรทัดดังกล่าว

---

## ส่วน A — สำรวจ (ห้ามแก้ไฟล์)

1. `git status -sb` + `git log --oneline -3` — ต้องอยู่บน `main` ล่าสุด ไม่มีไฟล์ค้าง
2. `grep` หาชื่อ env ทั้ง 7 ตัวในไฟล์ `.py`, `.md`, `.example`, `.txt` ทั้งหมด (ไม่รวม `.venv`)
   ยืนยันว่าจุดที่อ่านค่าตรงกับตารางข้างบน ถ้าเจอจุดอ่านอื่น **หยุดและรายงาน**
   แยกรายงานจุดที่เป็นเอกสาร (README / HANDOFF / `.env.example` / `env_demo_nailly.txt`) ที่ต้องอัปเดต
3. ไล่ทางเรียกว่า `shop_id` ไปถึงแต่ละจุดได้ไหม — ตารางฟังก์ชัน · ผู้เรียกทุกตัว (ไฟล์:บรรทัด) · มี `shop_id` อยู่ในขอบเขตหรือไม่
   - `_guard_risky_reply` · `_medical_guard_message` · `_guard_mode`
   - `_get_cached_knowledge` (มี `shop_id` อยู่แล้ว)
   - `db._shop_capacity` · `db._service_minutes` · `db._slot_taken` และผู้เรียก `_slot_taken` ทุกตัว
   - รายงานรูปแบบ `shop_id` ที่ส่งเข้ามาแต่ละจุด (ตัวเล็ก/ตัวใหญ่) — `db` เก็บเป็นตัวเล็ก ส่วน env prefix เป็นตัวใหญ่
4. ถ้าจะให้ `db.py` เรียก helper ใน `config.py`: เช็กว่าเกิด import วนหรือไม่ (`config` → ? → `db`) และการ import `config`
   จาก `db` ทำให้ `load_dotenv()` ทำงานเร็วขึ้นหรือเปลี่ยนลำดับอะไรไหม — รายงานพร้อมหลักฐาน
5. เทสต์ที่ตั้งค่าเหล่านี้อยู่แล้ว (อย่างน้อย `test_capacity.py`, `test_claim_race.py`, `test_guard.py`, `test_medical_message.py`):
   ตั้ง env แบบไหน · เรียกฟังก์ชันด้วยอาร์กิวเมนต์อะไร · ยืนยันว่าแบบที่เสนอในข้อ 7 จะไม่ต้องแก้เทสต์เหล่านี้
6. รันเทสต์ทุกไฟล์เก็บเป็น baseline (`python --version` + exit code ทีละไฟล์)
7. เสนอการออกแบบ (ยังไม่เขียนโค้ด):
   - helper กลาง 1 ตัว เช่น `config.shop_setting(shop_id, name) -> str` คืนค่าดิบ (strip แล้ว) ของขั้น 1 หรือ 2 หรือ `""`
     — ผู้เรียกแต่ละจุด parse และตรวจความถูกต้องเอง ⇒ **ระวัง:** ถ้าค่ารายร้านไม่ถูกต้อง ต้องไปขั้น 2 ได้ ไม่ใช่ข้ามไปขั้น 3
     ⇒ helper อาจต้องคืนทั้งสองค่า หรือรับ validator — เสนอแบบที่ตรงกติกาที่สุดพร้อมเหตุผล
   - signature ใหม่ของทุกฟังก์ชันที่จะแก้ — พารามิเตอร์ใหม่ต้องเป็น keyword ที่มีค่าเริ่มต้น `shop_id: str = ""`
     เพื่อให้ผู้เรียกเดิมและเทสต์เดิมทำงานเหมือนเดิม
   - รายการเทสต์ใหม่ที่จะเขียน (ดูส่วน B ข้อ 5)
   - สิ่งที่จะเบี่ยงจากสเปกนี้ (ถ้ามี)

**หยุดตรงนี้ ส่งผลส่วน A ให้ Human Lead ก่อน**

---

## ส่วน B — แก้ไข (หลังได้รับอนุมัติส่วน A)

1. สร้าง branch `task-003-per-shop-settings`
2. `config.py`
   - เพิ่ม helper ตามที่อนุมัติในส่วน A
   - ค่าเริ่มต้นของ `GEMINI_MODELS` ใน `get_shop_config`: `"gemini-2.5-flash-lite,gemini-2.5-flash"` → `"gemini-3.5-flash-lite"`
     (Google ปิด `gemini-2.5-*` สำหรับผู้ใช้ใหม่ — STATUS แถว "core เล็ก") · anchor ต้องพบ 1 ครั้งพอดี
3. `db.py` — `_shop_capacity` และค่าสำรองใน `_service_minutes` อ่านตามกติกา · `_slot_taken` ส่ง `shop_id` ต่อ
   ห้ามเปลี่ยนตรรกะนับคิวซ้อน / ขอบเวลา / SQL
4. `ai_agent.py`
   - `_guard_risky_reply(text, shop_id="")` → `_guard_mode` และ `_medical_guard_message` อ่านตามกติกา
   - ผู้เรียก `_guard_risky_reply` ในเส้นทางตอบแชตส่ง `shop_id` ของร้านเข้าไป
   - `KNOWLEDGE_CACHE_TTL` อ่านรายร้านทุกครั้งใน `_get_cached_knowledge` (ลบค่าคงที่ระดับโมดูลได้ถ้าส่วน A ยืนยันว่าไม่มีใครใช้)
   - แก้ด้วย patch script + `compile()` ก่อน `write_text()` (บทเรียนข้อ 1) · รายงาน anchor ที่ผิดจริง (บทเรียนข้อ 7)
5. เทสต์ใหม่ `test_shop_settings.py` (สคริปต์ `python` ธรรมดาแบบเทสต์เดิม ไม่ใช่ pytest · ใช้ข้อมูลสมมติ) ครอบอย่างน้อย:
   - ทุกค่าทั้ง 7: มีค่ารายร้าน → ใช้ค่ารายร้าน · มีแต่ค่ารวม → ใช้ค่ารวม · ไม่มีทั้งคู่ → ค่าเริ่มต้นเดิม
   - ค่ารายร้านไม่ถูกต้อง (เช่น `NAILLY_SHOP_CAPACITY=abc`, `NAILLY_PRICE_GUARD_MODE=xyz`) → ใช้ค่ารวม ไม่ใช่ค่าเริ่มต้น
   - ค่ารายร้านเป็นช่องว่างล้วน → ใช้ค่ารวม
   - **สองร้านค่าต่างกันในเซิร์ฟเวอร์เดียว** ไม่ปนกัน (เช่น ร้าน A `block` ร้าน B `warn` ข้อความเดียวกันได้ผลต่างกัน)
   - `shop_id=""` ได้ผลเท่ากับก่อนแก้
   - กับดัก `DEFAULT_SERVICE_MINUTES`: ตั้งเฉพาะ `DEFAULT_SERVICE_MINUTES=45` → ร้าน `nailly` ได้ 45 (เป็นค่ารวม) ·
     ตั้ง `DEFAULT_DEFAULT_SERVICE_MINUTES=30` → ร้าน `default` ได้ 30 ร้าน `nailly` ยังได้ 45
   - `_slot_taken` ใช้ capacity ของร้านนั้น (ร้าน A capacity 1 เต็มที่ 1 คิว · ร้าน B capacity 2 ยังว่าง) —
     ใช้ฐานข้อมูลชั่วคราวแบบเดียวกับ `test_capacity.py`
   - TTL รายร้าน: ร้านที่ TTL 0 ดึงใหม่ทุกครั้ง ร้านที่ TTL 60 ใช้ cache (mock `get_shop_knowledge` ห้ามเรียก Apps Script จริง)
   - ค่าเริ่มต้น `GEMINI_MODELS` เมื่อไม่ตั้ง env = `["gemini-3.5-flash-lite"]`
   - เทสต์ต้องคืนค่า env ที่ตั้งไว้กลับเหมือนเดิมเมื่อจบ เพื่อไม่ให้กระทบไฟล์อื่น
6. ไฟล์ไม่ใช่ core (แก้เล็ก ๆ ที่ค้างใน Backlog):
   - `smoke_gemini.py`: `DEFAULT_MODEL` → `gemini-3.5-flash-lite` · docstring ที่มีตัวอย่างพิมพ์ key ลงคำสั่งตรง ๆ → ใช้ `Read-Host` ตาม HANDOFF §31
   - `.env.example`: เพิ่มบรรทัด `MEDICAL_GUARD_MESSAGE` (ค่าตัวอย่างเดียวกับ `env_demo_nailly.txt`) + คอมเมนต์อธิบายค่ารายร้าน 1–2 บรรทัด (ตัวอย่าง `DEFAULT_SHOP_CAPACITY=2`) · **ห้ามใส่ค่าจริงหรือ key**
   - `demo-data/env_demo_nailly.txt`: **ไม่แก้** (ค่ารวมเดิมยังใช้ได้ ไม่ต้องให้ Human Lead แก้ Render)
7. รันเทสต์ทุกไฟล์เทียบ baseline ส่วน A — ต้องไม่มีไฟล์ที่เคยผ่านแล้วล้ม และ `test_shop_settings.py` ผ่าน
8. `HANDOFF_DEV.md` ต่อท้ายไฟล์ (อ่านท้ายไฟล์จริงก่อน · ห้ามจด SHA หรือจำนวนที่เปลี่ยนได้):
   กติกาการอ่านค่ารายร้าน · ตารางชื่อ env · กับดัก `DEFAULT_SERVICE_MINUTES` · สิ่งที่ TASK_004 ต้องทำต่อที่ template

### ส่วน B-เสริม (ทำเฉพาะเมื่อข้อความอนุมัติส่วน A เขียนว่า "รวม health")
`/health/{shop_id}` ใน `main.py` แสดงค่าที่ใช้จริงของร้านนั้นทั้ง 7 ค่า พร้อมที่มา (`shop` / `global` / `default`)
— ช่วยเช็กหลัง deploy ว่าตั้ง env ถูก · ห้ามแสดงข้อความ `MEDICAL_GUARD_MESSAGE` เต็ม (แสดงแค่ความยาวและที่มา) · มีเทสต์ใน `test_health.py` แบบเพิ่มเคส ไม่แก้เคสเดิม
ถ้าไม่ได้รับอนุมัติ **ห้ามแตะ `main.py`**

### Commit (ลำดับนี้ · 1 เรื่องต่อ 1 commit)
- `feat(config): add per-shop setting lookup with global fallback` → `config.py`
- `fix(config): default GEMINI_MODELS to gemini-3.5-flash-lite` → `config.py`
- `feat(db): read shop capacity and default service minutes per shop` → `db.py`
- `feat(ai_agent): read guard modes, medical message and cache ttl per shop` → `ai_agent.py`
- `test(config): cover per-shop settings and global fallback` → `test_shop_settings.py`
- `feat(main): show effective per-shop settings in health` → `main.py`, `test_health.py` (เฉพาะเมื่อได้รับอนุมัติ B-เสริม)
- `chore(demo): update gemini default and env example` → `smoke_gemini.py`, `.env.example`
- `docs(handoff): record per-shop settings` → `HANDOFF_DEV.md`
- `git add` ระบุชื่อไฟล์ทุกครั้ง · หลังทุก commit แนบ `git show --stat HEAD`
- push branch แล้วหยุด **ห้าม merge เข้า main**

---

## สิ่งที่ต้องส่งกลับ
1. ผลส่วน A ครบ 7 ข้อ (ส่งก่อน แล้วรออนุมัติ) พร้อม `python --version`
2. `git show --stat` ของทุก commit + `git diff main -- config.py db.py ai_agent.py` เต็ม
3. ผลเทสต์ทุกไฟล์หลังแก้ เทียบ baseline ทีละไฟล์ (exit code)
4. ยืนยันด้วยหลักฐานว่าไม่ตั้ง key รายร้าน = พฤติกรรมเดิม (ชี้เทสต์ที่พิสูจน์)
5. สิ่งที่เบี่ยงจากสเปก พร้อมเหตุผล — ถ้าไม่มีให้เขียนว่า "ไม่มี"
6. สิ่งที่ "ยังไม่พิสูจน์" (บทเรียนข้อ 9) — เช่น พฤติกรรมบน Render จริง

## หลัง merge (Human Lead)
1. Render `nailly-demo` deploy ใหม่ **ไม่ต้องแก้ env** → เปิด `/health/default?ping=true` ต้องผ่านเหมือนเดิม
2. ทักบอทบน LINE ตาม DoD: ถาม FAQ 1 ข้อ (ราคาต้องยังตอบได้ = price guard ยัง `warn`) + จองคิว 1 ครั้ง + ถามเรื่องที่ไม่มีข้อมูล 1 ข้อ
3. (ถ้าต้องการพิสูจน์ค่ารายร้าน) ตั้ง `DEFAULT_PRICE_GUARD_MODE=block` ชั่วคราว → ถามราคา → บอทต้องไม่บอกราคา → ลบ key ออก
4. นำไปใช้กับ `ai-chatbot-template` ใน TASK_004