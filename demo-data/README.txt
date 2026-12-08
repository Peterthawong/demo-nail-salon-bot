ชุดข้อมูล Demo: Nailly Studio (ร้านทำเล็บสมมติ)

ไฟล์ในชุดนี้
1. nailly_knowledge.txt  ข้อมูลร้านทั้งหมดเป็นข้อความเดียว (ข้อมูลร้าน + บริการและราคา + FAQ 20 ข้อ)
2. shop_info.csv / services.csv / faq.csv  ข้อมูลชุดเดียวกัน แยกเป็นตาราง สำหรับนำเข้า Google Sheet
3. env_demo_nailly.txt  ค่า .env สำหรับ Demo
4. set_durations.sh  คำสั่งตั้งเวลาของแต่ละบริการ (เฉพาะบริการที่ไม่ใช่ 60 นาที)
   ใช้ไม่ได้บน Render Free (ไม่มี Shell) — บน Demo ทุกบริการนับ 60 นาที (ดู HANDOFF §0)

ใส่ข้อมูลร้าน (เลือกทางใดทางหนึ่ง)
ก. ผ่าน Google Sheet ใหม่ (แนะนำ เพราะคลิป TikTok 4 ต้องโชว์การแก้ราคาในชีต)
   - ทำตาม apps_script/README.md: สร้างชีตใหม่ → วาง apps_script/Code.gs → รัน setupSheets
     → import CSV ทั้ง 3 ไฟล์ลงแท็บที่ชื่อตรงกัน → ตั้ง APPS_SCRIPT_SECRET → deploy เป็น Web app
   - ไม่ใช้สำเนาชีตของคลินิกทันตกรรม
   - ข้อมูลที่บอทได้จากชีตตรงกับ nailly_knowledge.txt ทุกบรรทัด (ตรวจด้วย node apps_script/test_code.js)
ข. ไม่ใช้ชีต: วางเนื้อหา nailly_knowledge.txt ทั้งหมดใน DEFAULT_STATIC_KNOWLEDGE
   (แก้ราคาแล้วต้อง restart บอท จึงใช้อัดคลิป 4 ไม่ได้)

ข้อควรรู้จากโค้ด
- PRICE_GUARD_MODE=block จะทำให้บอทไม่บอกราคา Demo จึงตั้ง warn
- เวลาบริการเทียบชื่อแบบตรงทุกตัวอักษร ถ้าบอทบันทึกชื่อบริการต่างไปเล็กน้อย จะใช้ 60 นาทีแทน
  ให้ทดลองจองแต่ละบริการ 1 ครั้งแล้วดูชื่อที่บันทึกจริงในแท็บ คิว
- ห้ามใช้ LINE token, Apps Script URL, APPS_SCRIPT_SECRET หรือ Google Sheet เดียวกับคลินิก
