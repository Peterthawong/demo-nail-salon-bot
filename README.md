# Demo: Nailly Studio — AI Chatbot บน LINE OA

> **ร้านสมมติสำหรับทดลองระบบ** ไม่ใช่ร้านจริง ไม่มีลูกค้าจริง
> สร้างจาก template `ai-chatbot-template` · ใช้สำหรับให้ลูกค้าทดลองคุย และอัดคลิปโปรโมต

AI Chatbot ที่ตอบลูกค้าร้านทำเล็บใน LINE OA ตลอด 24 ชั่วโมง ตอบจากข้อมูลร้านใน Google Sheet และรับจองคิวเองได้

## บอททำอะไรได้

- ตอบคำถามจากข้อมูลร้านจริงเท่านั้น (เวลาเปิด บริการ ราคา FAQ) ถ้าไม่มีข้อมูล → ส่งต่อแอดมิน ไม่เดา
- รับจองคิว: ถามชื่อ เบอร์ บริการ วันที่ เวลา → สรุปให้ลูกค้ายืนยัน → บันทึกลงฐานข้อมูลและ Google Sheet
- กันคิวชน: รู้ระยะเวลาของแต่ละบริการ และรับพร้อมกันได้ตามจำนวนช่าง (`SHOP_CAPACITY`)
- ยกเลิกคิวผ่านแชตได้
- แจ้งเตือนแอดมินใน LINE เมื่อมีจองใหม่ หรือระบบมีปัญหา
- แก้ข้อมูลร้านใน Google Sheet แล้วบอทใช้ข้อมูลใหม่ทันที ไม่ต้องแก้โค้ด

## โครงสร้างไฟล์หลัก

| ไฟล์ | หน้าที่ |
| --- | --- |
| `main.py` | เว็บเซิร์ฟเวอร์ (FastAPI): webhook ของ LINE, health check, admin endpoint, rate limit |
| `ai_agent.py` | สมองของบอท: prompt, การจองคิว, ความจำบทสนทนา, ตัวกันคำตอบเสี่ยง (guard) |
| `db.py` | ฐานข้อมูล SQLite: คิว, บันทึกการจอง (append-only), ระยะเวลาบริการ |
| `sheets_service.py` | คุยกับ Google Apps Script: ดึงข้อมูลร้าน, บันทึก/ยกเลิกคิวลงชีต |
| `config.py` | อ่านค่าตั้งของแต่ละร้านจาก env (รองรับหลายร้านในเซิร์ฟเวอร์เดียว) |
| `set_service_duration.py` | ตั้งระยะเวลาของแต่ละบริการ |
| `apps_script/` | Apps Script ของ Google Sheet ร้าน (วางในชีต แล้ว deploy เป็น Web app — ดู `apps_script/README.md`) |
| `test_*.py`, `check_*.py` | ชุดทดสอบ |
| `PROJECT_CONTRACT.md` | กติกาการแก้โค้ด (อ่านก่อนแก้ทุกครั้ง) |
| `HANDOFF_DEV.md` | บันทึกการพัฒนาและพฤติกรรมของระบบ |

## ติดตั้งและรันบนเครื่อง (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env      # แล้วแก้ค่าใน .env
uvicorn main:app --reload --port 8000
```

เปิด `http://localhost:8000/` ต้องเห็น `{"status": "ok", ...}`

## ค่าตั้ง (.env)

ค่าแต่ละร้านขึ้นต้นด้วยชื่อร้าน (prefix) Demo นี้ใช้ `DEFAULT_`

| ค่า | ใช้ทำอะไร |
| --- | --- |
| `DEFAULT_SHOP_NAME` | ชื่อร้านที่บอทใช้ |
| `DEFAULT_LINE_TOKEN` / `DEFAULT_LINE_SECRET` | จาก LINE Developers ของ LINE OA Demo |
| `DEFAULT_APPS_SCRIPT_URL` | URL ของ Apps Script ที่ผูกกับ Google Sheet ของร้าน |
| `DEFAULT_STATIC_KNOWLEDGE` | ข้อมูลร้านแบบข้อความ (ใช้แทนหรือใช้ร่วมกับชีต) |
| `DEFAULT_ADMIN_IDS` | LINE userId ของแอดมินที่รับแจ้งเตือน คั่นด้วย `,` |
| `DEFAULT_ENABLE_SHEETS` / `DEFAULT_ENABLE_BOOKING` | เปิด/ปิดการดึงข้อมูลจากชีต และการจองคิว |
| `GLOBAL_GEMINI_API_KEY`, `DEFAULT_GROQ_API_KEY` | API key ของ AI (ลำดับตาม `AI_PROVIDER_ORDER`) |
| `SHOP_CAPACITY` | จำนวนคิวที่รับพร้อมกันได้ (Demo = 2) — ตั้งรายร้านได้ เช่น `NAILLY_SHOP_CAPACITY=2` |
| `DEFAULT_SERVICE_MINUTES` | ระยะเวลาบริการที่ไม่ได้ตั้งไว้ (ค่าเริ่มต้น 60) |
| `PRICE_GUARD_MODE` | `warn` = บอทบอกราคาได้ · `block` = บอทไม่บอกราคา ให้รอแอดมิน (Demo ใช้ `warn`) |
| `MEDICAL_GUARD_MODE` | `block` = บอทไม่ตอบเรื่องยา/อาการ (ค่าเริ่มต้น) · `warn` = ตอบแต่แจ้งแอดมิน · `off` = ปิด guard นี้ |
| `BOOKING_CLAIM_GUARD_MODE` | `block` = กันข้อความที่บอกว่าจองสำเร็จทั้งที่ยังไม่บันทึก (ค่าเริ่มต้น) |
| `MEDICAL_GUARD_MESSAGE` | ข้อความแทนเมื่อบอทถูกกันเรื่องยา/อาการ (ไม่ตั้ง = ข้อความเดิมที่อ้างถึงคุณหมอ) |
| `KNOWLEDGE_CACHE_TTL` | วินาทีที่จำข้อมูลชีตไว้ (Demo ใช้ `0` = ดึงใหม่ทุกข้อความ) |
| `ADMIN_API_KEY` | ต้องตั้งก่อนใช้ endpoint `/admin/...` (ไม่ตั้ง = ปิด) |
| `APPS_SCRIPT_SECRET` | รหัสลับที่ส่งให้ Apps Script ตรวจ (ต้องตรงกับฝั่งสคริปต์) |

ค่า 7 ตัวที่ตั้งรายร้านได้: `PRICE_GUARD_MODE`, `MEDICAL_GUARD_MODE`, `BOOKING_CLAIM_GUARD_MODE`,
`MEDICAL_GUARD_MESSAGE`, `KNOWLEDGE_CACHE_TTL`, `SHOP_CAPACITY`, `DEFAULT_SERVICE_MINUTES`
ใช้ชื่อ `<PREFIX>_<ชื่อเดิม>` เช่นร้าน `nailly` ตั้ง `NAILLY_SHOP_CAPACITY=2`
— ไม่ตั้งเป็นรายร้าน = ใช้ค่ารวมชื่อเดิม · ไม่ตั้งทั้งคู่ = ค่าเริ่มต้นในโค้ด
· ชื่อรวม `DEFAULT_SERVICE_MINUTES` เป็นค่ารวมเสมอ ไม่ใช่ค่าของร้าน `default`
(ถ้าจะตั้งให้ร้าน `default` เอง ใช้ `DEFAULT_DEFAULT_SERVICE_MINUTES`)

**ห้าม commit ไฟล์ `.env`** (`.gitignore` กันไว้แล้ว) และห้ามใช้ token, ชีต หรือ Apps Script ของร้านอื่น

## เชื่อม LINE OA

1. สร้าง LINE OA ใหม่ชื่อ `Nailly Studio` แล้วเปิด Messaging API
2. นำ Channel access token และ Channel secret มาใส่ `.env`
3. ตั้ง Webhook URL เป็น `https://<โดเมนของเซิร์ฟเวอร์>/bot/default/webhook` แล้วเปิด Use webhook
4. ปิด Auto-reply message ของ LINE OA ไม่ให้ตอบซ้อนกับบอท

## ตรวจสถานะ

| URL | ใช้ทำอะไร |
| --- | --- |
| `GET /` | เซิร์ฟเวอร์ทำงานไหม |
| `GET /health/default` | ค่าตั้งของร้านครบไหม (แสดงแค่ SET/MISSING ไม่แสดงค่าจริง) และคิวที่ยังไม่ซิงก์ |
| `GET /admin/default/bookings.csv` | ดาวน์โหลดรายการคิว (ต้องส่ง header `X-Admin-Key`) |
| `POST /admin/default/resync` | ส่งคิวที่ค้างไปชีตอีกครั้ง (ต้องส่ง header `X-Admin-Key`) |

## ตั้งระยะเวลาบริการ

รันบนเครื่องที่เก็บไฟล์ฐานข้อมูลของบอท ชื่อบริการต้องตรงกับที่บอทบันทึกทุกตัวอักษร

```powershell
python set_service_duration.py --shop default --service "ต่อเล็บเจล (PVC) ทั้งมือ" --minutes 120
python set_service_duration.py --list
```

## รันชุดทดสอบ

ไฟล์ทดสอบเป็นสคริปต์ Python ธรรมดา รันทีละไฟล์ได้ หรือรันทั้งหมด:

```powershell
Get-ChildItem test_*.py | ForEach-Object { Write-Host "== $($_.Name)"; python $_.Name }
```

ดูผลจากข้อความที่แต่ละไฟล์พิมพ์ออกมา ข้อจำกัดของบางไฟล์บันทึกไว้ใน `HANDOFF_DEV.md`

## Deploy

มี `Dockerfile` สำหรับเซิร์ฟเวอร์ที่รัน Docker ได้ (เช่น Render, Railway, Fly.io) เซิร์ฟเวอร์ต้องส่งค่า `PORT` มาให้
และต้องมีพื้นที่เก็บไฟล์ถาวรสำหรับฐานข้อมูล (`/data` หรือกำหนด `BOOKING_DB_PATH`) ไม่อย่างนั้นคิวจะหายทุกครั้งที่ deploy ใหม่

## ก่อนให้ลูกค้าทดลอง / อัดคลิป

- [ ] `GET /health/default` ไม่มีค่า MISSING ที่จำเป็น
- [ ] ถามเวลาเปิด → ตอบตรงกับชีต
- [ ] ถามราคาเจลมือ → ตอบเป็นตัวเลขบาท (ถ้าบอทให้รอแอดมิน = `PRICE_GUARD_MODE` หรือ
      `<PREFIX>_PRICE_GUARD_MODE` ของร้านนั้นเป็น `block`)
- [ ] ถามเรื่องที่ไม่มีในข้อมูล → บอทส่งต่อแอดมิน
- [ ] จองคิว 1 ครั้ง → มีแถวใหม่ในชีต และแอดมินได้แจ้งเตือน
- [ ] ยกเลิกคิวที่จองไว้ → ชีตแสดงว่ายกเลิก
- [ ] ตอนบอทสรุปการจอง → มีปุ่ม `✅ ยืนยันจอง` / `✏️ แก้ไข` เหนือแป้นพิมพ์ · กดยืนยันแล้วบันทึกคิว · พิมพ์ "ยืนยัน" เองก็ยังได้
- [ ] ตอนบอทถามยืนยันยกเลิก → มีปุ่ม `✅ ยืนยันยกเลิก` / `↩️ ไม่ยกเลิก` · กด `↩️ ไม่ยกเลิก` แล้วบอทบอกว่าคิวยังอยู่ (ชีตไม่ขีด)
      (LINE บนคอมอาจไม่แสดงปุ่ม — พิมพ์แทนได้ ไม่ถือว่าพัง)
