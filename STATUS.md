# STATUS — Next Brain / Demo Nailly Studio

อัปเดตล่าสุด: 8 ธ.ค. 2026 (จบวัน) · ดูสถานะ git จริงด้วย `git log --oneline -5` และ `git status -sb`

## เป้าหมายตอนนี้
**ระดับ 1 — Demo ใช้ถ่ายคลิปและให้ลูกค้าลองได้** แล้วออกไปหาลูกค้า
(ระดับ 2 = พร้อมรับลูกค้าจริงหลายร้าน · ระดับ 3 = LIFF / Dashboard ทำเมื่อลูกค้าต้องการ)

## กำลังทำ / ทำต่อทันที
| # | งาน | ใคร | สถานะ |
| --- | --- | --- | --- |
| 1 | TASK_002 อัปเดต google-genai ที่ถูกถอน + สแกนช่องโหว่ (`tasks/TASK_002_dependency_security_update.md`) | DeepSeek → Claude ตรวจ | รอส่งส่วน A |
| 2 | ทำสำเนาชีตคลินิก → ใส่ข้อมูล Nailly (CSV จากชุด `nailly-demo-data`) → deploy Apps Script | Human | ยังไม่เริ่ม |
| 3 | Render: Web Service ใหม่ แบบ **Free** จาก repo นี้ · env ตาม `env_demo_nailly.txt` + `MEDICAL_GUARD_MESSAGE` | Human | ยังไม่เริ่ม |
| 4 | LINE: ใส่ Webhook `https://<service>.onrender.com/bot/default/webhook` → Verify → Use webhook · ตั้งข้อความสถานะ/ต้อนรับว่าเป็นร้านตัวอย่าง · ปิด auto-reply | Human | ยังไม่เริ่ม |
| 5 | ทดสอบตามเช็กลิสต์ใน README แล้วถ่ายคลิป TikTok 1–5 | Human | ยังไม่เริ่ม |

## Backlog (เรียงตามลำดับ)
| Task | งาน | เหตุผล / เงื่อนไข |
| --- | --- | --- |
| TASK_003 | ย้ายค่ารวมทั้งเซิร์ฟเวอร์ให้ตั้งรายร้านได้: `PRICE_GUARD_MODE`, `MEDICAL_GUARD_MODE`, `MEDICAL_GUARD_MESSAGE`, `SHOP_CAPACITY`, `DEFAULT_SERVICE_MINUTES`, `KNOWLEDGE_CACHE_TTL` | ทำก่อนมีลูกค้ารายแรก — ให้ 1 เซิร์ฟเวอร์รับหลายร้านได้ (ต้นทุน/ราคารายเดือน) · `_guard_risky_reply` ยังไม่รู้ว่าเป็นร้านไหน ต้องส่ง shop เข้าไป |
| TASK_004 | นำงาน 001–003 ไปใช้กับ `ai-chatbot-template` (ระบบคลินิกที่รันจริง) | ทำหลัง 003 · ระวัง: service คลินิกรัน 2 OA (Demo คลินิก + OA Next Brain) |
| TASK_005 | แก้ช่องโหว่ที่ TASK_002 สแกนเจอ (ถ้ามี) | รู้หลัง TASK_002 ส่วน A |
| (รอลูกค้า) | เลือกช่างรายคน | ร้านตัดผม (lead จาก Facebook) อาจต้องการ |
| (รอลูกค้า) | หน้าจองคิว LIFF · Dashboard เจ้าของร้าน | เส้นทางเว็บขั้นสูง |
| (เล็ก) | README ข้อ "เชื่อม LINE OA" ยังเขียนชื่อ `Nailly Studio (Demo)` → ชื่อจริงคือ `Nailly Studio` | แก้พร้อม task ถัดไปที่แตะ README |

## เสร็จแล้ว
- **TASK_001** ข้อความ medical guard ตั้งผ่าน `MEDICAL_GUARD_MESSAGE` ได้ (merge แล้ว · เทสต์ 21 ไฟล์ผ่าน · Claude รันซ้ำและทดสอบว่าเทสต์ใหม่ล้มกับโค้ดเดิม)
- repo `demo-nail-salon-bot` (Private) สร้างจาก template · README · PROJECT_CONTRACT ฉบับ Demo
- LINE OA `Nailly Studio` + Messaging API ใต้ Provider **Next Brain**
- เว็บ nextbrainth.com ปรับตำแหน่ง + หน้าเกี่ยวกับเรา + privacy.html + og-image (repo `nextbrainth-web`)
- Fastwork: งานแชตบอต (ปรับราคา 1,500 / 3,900 / 6,900) และงาน Excel/CSV ด้วย Python (1,000 / 1,900 / 3,500) อนุมัติแล้ว

## ข้อเท็จจริงของระบบ (อย่าเดา ให้ดูที่นี่)
| เรื่อง | ค่า |
| --- | --- |
| Repo ต้นฉบับ (คลินิก, รันจริง) | `Peterthawong/ai-chatbot-template` · Render แบบเสียเงิน · รัน 2 OA: Demo คลินิก + OA Next Brain (รับลูกค้า) · Provider `Thunder-Dev` |
| Repo Demo ร้านเล็บ | `Peterthawong/demo-nail-salon-bot` · จะรันบน Render **Free** service แยก · prefix env `DEFAULT_` · webhook `/bot/default/webhook` |
| Render Free | หลับหลังไม่มีคนใช้ 15 นาที · **ปลุกด้วยการเปิด `/health/default` ในเบราว์เซอร์ก่อนอัดคลิป** (อย่าปลุกด้วยการทัก LINE) · ไฟล์/SQLite หายทุกครั้งที่หลับหรือ deploy (คิวในชีตยังอยู่) · ตั้งเวลาบริการด้วย `set_service_duration.py` ไม่ได้ผลถาวร |
| ค่ารวมทั้งเซิร์ฟเวอร์ (ยังไม่แยกรายร้าน) | `PRICE_GUARD_MODE`, `MEDICAL_GUARD_*`, `SHOP_CAPACITY`, `DEFAULT_SERVICE_MINUTES`, `KNOWLEDGE_CACHE_TTL` → แก้ใน TASK_003 |
| LINE userId | แยกตาม Provider — ADMIN_IDS ของคลินิก (Thunder-Dev) ใช้กับ Nailly (Next Brain) ไม่ได้ |
| Python | เซิร์ฟเวอร์ 3.11 (Dockerfile) · NB 3.11 · PC 3.13 — เทสต์ผ่านทั้งสองเวอร์ชัน |
| เทสต์ | สคริปต์ `python` ธรรมดา ไม่ใช่ pytest · รันทุกไฟล์: ดู README |
| DeepSeek harness | PC: `cd D:\dev\deepseek-harness` → `node .\apps\cli\lib\bin.js web` · NB: `cd <โฟลเดอร์ repo>` → `dsh web` · push จาก sandbox ต้องขอสิทธิ์ 1 ครั้ง |
| ความลับ | `Documents\nailly-secrets.txt` บนเครื่อง · env บน Render · **ไม่อยู่ใน repo** |

## การตัดสินใจที่ทำไปแล้ว (ไม่ต้องถามซ้ำ)
- **ตำแหน่งแบรนด์:** "Next Brain — ผู้ช่วย AI บน LINE สำหรับธุรกิจที่ต้องนัดหมาย" · Automation หลังบ้าน (Excel/Python) เป็นบริการรอง
- **ความน่าเชื่อถือ:** ไม่ใช้รีวิว/ตัวเลขที่ไม่จริง · ใช้ Demo + เรื่องผู้ก่อตั้งแทน · ใช้ "เรา" กับแบรนด์ "ผม" กับผู้ก่อตั้ง ไม่อ้างว่ามีทีม
- **ร้านสมมติ:** ชื่อ OA `Nailly Studio` (ไม่มีคำว่า Demo เพื่อคลิปสมจริง) แต่บอกว่าเป็นร้านตัวอย่างในข้อความสถานะ ข้อความต้อนรับ ข้อมูลร้าน และแคปชันคลิป
- **Provider LINE ใหม่ใช้ชื่อ Next Brain** — ร้านลูกค้าในอนาคตอยู่ใต้ Provider เดียวกัน
- **Demo รันบน Render Free แยก service** — ไม่รวมกับเซิร์ฟเวอร์คลินิกเพราะค่ารวมชนกัน
- **ทดลองของใหม่ที่ repo Demo ก่อน** แล้วค่อยนำไป template (ข้อยกเว้นที่อนุมัติ: template = ระบบที่รันจริง)

## งานธุรกิจค้าง
- [ ] เติม `[ชื่อของคุณ]` และพื้นหลังในหน้า "เกี่ยวกับเรา" ของ nextbrainth.com (ทั้ง TH/EN)
- [ ] เติม `[ ]` ใน `privacy.html` (ผู้ให้บริการ AI, เซิร์ฟเวอร์, ระยะเวลาเก็บข้อมูล)
- [ ] เช็กว่า nextbrainth.com อัปเดตแล้ว + ปุ่ม LINE เปิดหน้าเพิ่มเพื่อนถูกบัญชี
- [ ] Lead ร้านตัดผม (กลุ่ม Facebook หาจ้างทำเว็บไซต์) — คอมเมนต์ + DM ตามที่ร่างไว้ · ถามเรื่องเลือกช่าง
- [ ] ถ่ายคลิป TikTok 1–5 ตามเอกสาร "สคริปต์ TikTok 5 คลิปแรก"
- [ ] แก้โปรไฟล์ Fastwork ที่เขียนว่าใช้ n8n → เขียนด้วย Python

## คำถามที่ยังเปิดอยู่
- nextbrainth.com โฮสต์ที่ไหน (deploy อัตโนมัติจาก GitHub หรือไม่)
- ชีตคลินิกมีแท็บ/คอลัมน์อะไร (Apps Script ไม่อยู่ใน repo)
