# Google Sheet + Apps Script ของ Demo Nailly Studio

ชีตใหม่สำหรับร้านเล็บ ไม่ใช้สำเนาของคลินิกทันตกรรม · สคริปต์อยู่ใน repo ที่ `apps_script/Code.gs`

## ชีตมีอะไร (4 แท็บ)
| แท็บ | คอลัมน์ | ใครเขียน |
| --- | --- | --- |
| ข้อมูลร้าน | หัวข้อ · ข้อมูล | คุณ (จาก `demo-data/shop_info.csv`) |
| บริการ | บริการ · ราคา (บาท) · ใช้เวลา (นาที) · รายละเอียด | คุณ (จาก `demo-data/services.csv`) — คลิป TikTok 4 แก้ราคาที่นี่ |
| FAQ | คำถาม · คำตอบ | คุณ (จาก `demo-data/faq.csv`) |
| คิว | เวลาบันทึก · ชื่อลูกค้า · เบอร์โทร · บริการ · วันที่ · เวลา · หมายเหตุ · สถานะ · booking_uid · user_id | บอท (อย่าแก้หัวคอลัมน์หรือย้ายคอลัมน์) |

บอทอ่าน 3 แท็บแรกเป็นข้อมูลร้านทุกข้อความ (`KNOWLEDGE_CACHE_TTL=0`) ⇒ แก้ราคาในชีตแล้วบอทเห็นทันที ไม่ต้อง deploy ใหม่

## ติดตั้ง (ครั้งเดียว ~15 นาที)
1. **สร้างชีต:** เปิด `https://sheets.new` (บัญชี Google ที่จะใช้กับ Demo) · ตั้งชื่อ `Nailly Studio — Demo`
2. **วางสคริปต์:** เมนู Extensions → Apps Script → ลบโค้ดตัวอย่างใน `Code.gs` ทิ้ง → วางเนื้อหา `apps_script/Code.gs` ทั้งไฟล์ → กด Save · ตั้งชื่อโปรเจกต์ `Nailly Demo Script`
3. **สร้างแท็บ:** ในหน้า Apps Script เลือกฟังก์ชัน `setupSheets` ที่ dropdown ด้านบน → กด Run
   - ครั้งแรก Google จะขอสิทธิ์ → Review permissions → เลือกบัญชี → ถ้าขึ้น "Google hasn't verified this app" ให้กด Advanced → Go to Nailly Demo Script (สคริปต์ของคุณเอง) → Allow
   - กลับไปที่ชีต ต้องเห็น 4 แท็บ: ข้อมูลร้าน · บริการ · FAQ · คิว (ลบแท็บ `Sheet1` ทิ้งได้)
   - `setupSheets` ตั้งกฎให้แถวในแท็บ คิว **ขีดฆ่าเองเมื่อ สถานะ = ยกเลิกแล้ว** (ดูได้ที่ Format → Conditional formatting)
4. **ใส่ข้อมูล:** ทำทีละแท็บ ข้อมูลร้าน / บริการ / FAQ — เปิดแท็บนั้น → File → Import → Upload → เลือกไฟล์ CSV ที่ตรงกันใน `D:\Projects\demo-nail-salon-bot\demo-data\` → Import location: **Replace current sheet** → Import data
   - แท็บ **คิว** ไม่ต้อง import (ให้มีแค่หัวคอลัมน์)
5. **ตั้งรหัสลับ:** ในหน้า Apps Script กดรูปเฟือง (Project Settings) → Script properties → Add script property
   - Property: `APPS_SCRIPT_SECRET` · Value: สุ่มใหม่ด้วย PowerShell แล้ววาง:
     ```powershell
     -join ((48..57)+(65..90)+(97..122) | Get-Random -Count 32 | ForEach-Object {[char]$_})
     ```
   - เก็บค่าเดียวกันไว้ใน `Documents\nailly-secrets.txt` (ต้องใส่ใน Render ด้วย) · **อย่าใช้ค่าของคลินิก**
6. **Deploy:** Deploy → New deployment → รูปเฟือง Select type → **Web app**
   - Execute as: **Me** · Who has access: **Anyone** (บอทเรียกโดยไม่ล็อกอิน Google · POST ถูกกันด้วยรหัสลับ · GET เปิดแค่ข้อมูลร้าน ไม่เปิดแท็บคิว)
   - Deploy → คัดลอก **Web app URL** (ลงท้ายด้วย `/exec`)
7. **ทดสอบ:** เปิด Web app URL ในเบราว์เซอร์ → ต้องเห็นข้อความเริ่มด้วย `ข้อมูลร้าน Nailly Studio` และมี `1,290 บาท`
8. **ใส่ใน Render:** `DEFAULT_APPS_SCRIPT_URL=<Web app URL>` · `APPS_SCRIPT_SECRET=<ค่าจากข้อ 5>`

## ถ้าแก้โค้ดสคริปต์ภายหลัง
แก้ข้อมูลในชีต = ไม่ต้องทำอะไร · **แก้โค้ด** = ต้อง Deploy → Manage deployments → ดินสอ (Edit) → Version: **New version** → Deploy
(URL เดิมใช้ต่อได้ · ถ้ากด New deployment จะได้ URL ใหม่ ต้องไปแก้ Render)
· ชีตที่ตั้งไว้ก่อนมีกฎขีดฆ่า: รัน `setupSheets` อีกครั้งได้เลย ไม่ลบข้อมูลและไม่สร้างกฎซ้ำ

## สัญญากับบอท
ดู HANDOFF §28 และหัวไฟล์ `Code.gs` · ตอบ `SUCCESS` / `NOT_FOUND` / `UNAUTHORIZED` / `ERROR` เป็นข้อความล้วน
· booking_uid ซ้ำ = ไม่เพิ่มแถว · ยกเลิก = เปลี่ยนสถานะเป็น "ยกเลิกแล้ว" (ไม่ลบแถว)
· บอทส่งชื่อลูกค้าทั้งใน `customer_name` และ `patient_name` — สคริปต์นี้อ่านทั้งสองชื่อ

## เทสต์ (ไม่เรียก Google จริง)
```powershell
node apps_script/test_code.js
```
ใช้ Google services จำลอง · ตรวจว่า GET คืนข้อความตรงกับ `demo-data/nailly_knowledge.txt` ทุกบรรทัด และ POST ตอบตามสัญญา
