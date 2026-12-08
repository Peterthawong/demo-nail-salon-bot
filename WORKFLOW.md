# WORKFLOW — วิธีทำงานต่อเนื่องทุกวัน

ไฟล์นี้บอกว่าใครทำอะไร ทำตามลำดับไหน และใช้ข้อความแบบไหนสั่งงาน
**ทุกแชตใหม่ (Claude หรือ DeepSeek) ต้องอ่าน `STATUS.md` และไฟล์นี้ก่อนเริ่มงาน**

## หลักข้อเดียว

> **อะไรที่ต้องจำ ต้องอยู่ใน repo ไม่ใช่ในแชต**
> แชตหาย ปิด หรือยาวเกินได้ทุกเมื่อ — ไฟล์ใน repo ไม่หาย

| ต้องจำเรื่องอะไร | เก็บที่ไหน |
| --- | --- |
| ตอนนี้ทำถึงไหน ทำอะไรต่อ ตัดสินใจอะไรไปแล้ว | `STATUS.md` |
| กติกาการแก้โค้ด | `PROJECT_CONTRACT.md` |
| ระบบทำงานยังไง เคยแก้อะไร | `HANDOFF_DEV.md` |
| สเปกงานแต่ละชิ้น | `tasks/TASK_XXX_*.md` |
| วิธีติดตั้ง ค่า env | `README.md` |
| ความลับ (token, key, secret) | **ไม่อยู่ใน repo** — `Documents\` บนเครื่อง และหน้า Environment ของ Render |

## บทบาท

| ใคร | ทำอะไร | ไม่ทำอะไร |
| --- | --- | --- |
| **Human Lead** (เจ้าของ) | ตัดสินใจ · อนุมัติ · merge · deploy · ตั้งค่า Render/LINE/ชีต · คุยลูกค้า | ไม่ต้องเขียนโค้ดเอง |
| **Claude** | เขียนสเปก (`tasks/`) · ตรวจโค้ดและรันเทสต์ซ้ำก่อน merge · อัปเดต `STATUS.md` · งานธุรกิจ (ราคา คอนเทนต์ เว็บ) | ไม่ merge · ไม่ push เข้า main |
| **DeepSeek** | เขียนโค้ดตาม task · รันเทสต์ · push branch | ไม่ merge · ไม่ทำงานนอก task · ไม่อ่านไฟล์ความลับ |

## วงจรของ 1 Task

```
Claude เขียนสเปก → Human วาง tasks/TASK_XXX.md ลง repo → DeepSeek ทำส่วน A (สำรวจ) → หยุด
→ Claude ตรวจส่วน A → Human ส่งคำอนุมัติ → DeepSeek ทำส่วนที่เหลือ → push branch → หยุด
→ Claude ดึง branch ตรวจ diff + รันเทสต์ซ้ำ → Human merge (Pull request บน GitHub)
→ Claude อัปเดต STATUS.md → Human ทดสอบบน LINE จริง (ถ้าเกี่ยว)
```

กฎ: **1 task = 1 branch = 1 Pull request** · ทำทีละ task · task ใหม่แตก branch จาก main ที่ merge task ก่อนแล้วเท่านั้น

## วันทำงาน 1 วัน

### เริ่มวัน (5 นาที)
```powershell
cd D:\Projects\demo-nail-salon-bot
.\.venv\Scripts\Activate.ps1
git checkout main
git pull
git status -sb
```
`git status` ต้องขึ้น `## main...origin/main` และไม่มีไฟล์ค้าง แล้วเปิด Claude ด้วย **ข้อความเริ่มวัน** (ด้านล่าง)

### ระหว่างวัน
- งานโค้ด: ตามวงจรข้างบน
- งานที่ไม่ใช่โค้ด (Render, LINE, ชีต, ลูกค้า, คลิป): ทำคู่ขนานระหว่างรอ DeepSeek
- เจอเรื่องใหม่ที่ต้องทำ → บอก Claude ให้เพิ่มใน Backlog ของ `STATUS.md` อย่าเก็บไว้ในหัว

### จบวัน (5 นาที)
1. ส่ง **ข้อความจบวัน** ให้ Claude → ได้ `STATUS.md` ฉบับใหม่
2. วางทับไฟล์เดิม แล้ว:
   ```powershell
   git add STATUS.md
   git commit -m "docs(status): end of day"
   git push
   ```
3. ถ้ามี branch ที่ DeepSeek ทำค้าง ให้ push branch นั้นด้วย (ไม่ merge)

## เมื่อไหร่ควรเปิดแชตใหม่

- **Claude:** เปิดแชตใหม่เมื่อเริ่มสัปดาห์ใหม่ หรือเมื่อแชตเดิมยาวจนตอบช้าหรือลืมเรื่องต้นแชต
  แยกแชตตามเรื่องได้: แชต **Dev** (โค้ด/ระบบ) กับแชต **ธุรกิจ** (ลูกค้า ราคา คลิป เว็บ)
- **DeepSeek:** 1 task ต่อ 1 แชต — task ใหม่เปิดแชตใหม่ ไม่ต่อจากแชตเก่า

## ข้อความสำเร็จรูป

### เริ่มวัน / เปิดแชต Claude ใหม่
```
งานโปรเจกต์ Next Brain ต่อจากเมื่อวาน
อ่าน STATUS.md, WORKFLOW.md และ PROJECT_CONTRACT.md จาก repo Peterthawong/demo-nail-salon-bot
(ใช้สิทธิ์อ่าน repo ผ่าน add_repo) แล้วสรุปให้ฉัน 3 อย่าง:
1. ตอนนี้งานค้างอะไรอยู่  2. วันนี้ควรทำอะไรก่อน  3. มีอะไรที่ต้องให้ฉันตัดสินใจไหม
```

### ส่ง task ใหม่ให้ DeepSeek
```
อ่าน PROJECT_CONTRACT.md, README.md, STATUS.md และ tasks/TASK_XXX_*.md ทั้งไฟล์
git checkout main แล้ว git pull ก่อนเริ่ม
ทำส่วน A เท่านั้น ห้ามแก้ไฟล์ใด ๆ ส่งผลตามที่สเปกกำหนดแล้วหยุดรออนุมัติ
ระบุ python --version ที่ใช้ในผลด้วย
```

### อนุมัติให้ DeepSeek ทำต่อ (หลัง Claude ตรวจส่วน A)
```
ส่วน A ผ่านการตรวจแล้ว [ใส่ข้อสังเกตจาก Claude ถ้ามี]
ทำส่วนที่เหลือตามสเปก บน branch task-XXX-ชื่องาน
push branch แล้วหยุด ห้าม merge เข้า main
ส่งผลตามหัวข้อ "สิ่งที่ต้องส่งกลับ" ในสเปก
```

### ขอให้ Claude ตรวจงาน
```
DeepSeek push branch task-XXX-ชื่องาน แล้ว รายงานแนบมา
ดึง branch มาตรวจ diff เทียบกับสเปก และรันเทสต์ทุกไฟล์ซ้ำ แล้วบอกว่า merge ได้ไหม
```

### จบวัน
```
จบวันแล้ว วันนี้ทำ: [สรุปสั้น ๆ]
ค้างอยู่: [ถ้ามี]
อัปเดต STATUS.md ให้ (ส่งไฟล์ทั้งไฟล์) โดยดึงเวอร์ชันล่าสุดจาก repo ก่อน
```

## กฎความปลอดภัย (ย้ำ)
- ความลับไม่เข้า repo ไม่เข้าแชต ไม่อยู่ในภาพหน้าจอที่ส่ง
- ตอน harness ขออนุญาต: ปฏิเสธ `git add .` · `git merge` · `git push origin main` · คำสั่งที่อ่านไฟล์ `.env` หรือไฟล์ความลับ
- `git add` ระบุชื่อไฟล์ทุกครั้ง
- ไฟล์ชั่วคราว (`baseline.txt`, `patch_*.py`, `logs/`) ไม่ commit
