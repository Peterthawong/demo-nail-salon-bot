# WORKFLOW — วิธีทำงานต่อเนื่องทุกวัน

ไฟล์นี้บอกว่าใครทำอะไร ทำตามลำดับไหน และใช้ข้อความแบบไหนสั่งงาน
**ทุกแชตใหม่ (Claude แชต หรือ Claude Code) ต้องอ่าน `STATUS.md` และไฟล์นี้ก่อนเริ่มงาน** — Claude Code อ่านกติกาใน `CLAUDE.md` เองอัตโนมัติ

## หลักข้อเดียว

> **อะไรที่ต้องจำ ต้องอยู่ใน repo ไม่ใช่ในแชต**
> แชตหาย ปิด หรือยาวเกินได้ทุกเมื่อ — ไฟล์ใน repo ไม่หาย

| ต้องจำเรื่องอะไร | เก็บที่ไหน |
| --- | --- |
| ตอนนี้ทำถึงไหน ทำอะไรต่อ ตัดสินใจอะไรไปแล้ว | `STATUS.md` |
| กติกาการแก้โค้ด | `PROJECT_CONTRACT.md` |
| กติกาของ Claude Code | `CLAUDE.md` |
| ระบบทำงานยังไง เคยแก้อะไร | `HANDOFF_DEV.md` |
| สเปกงานแต่ละชิ้น | `tasks/TASK_XXX_*.md` |
| รายงานผลงานแต่ละชิ้น | `reports/TASK_XXX.md` (อยู่ใน branch ของ task) |
| วิธีติดตั้ง ค่า env | `README.md` · Apps Script: `apps_script/README.md` |
| ความลับ (token, key, secret) | **ไม่อยู่ใน repo** — `Documents\` บนเครื่อง และหน้า Environment ของ Render |

## บทบาท

| ใคร | ทำอะไร | ไม่ทำอะไร |
| --- | --- | --- |
| **Human Lead** (เจ้าของ) | ตัดสินใจ · อนุมัติ · merge PR · deploy · ตั้งค่า Render/LINE/ชีต · วาง `Code.gs` ใน Google · คุยลูกค้า | ไม่ต้องเขียนโค้ดเอง |
| **Claude แชต** | เขียนสเปก (`tasks/`) · ตรวจ branch (อ่านรายงาน + diff + รันเทสต์ซ้ำบน Python 3.11) ก่อน merge · อัปเดต `STATUS.md`/`WORKFLOW.md` ตอนจบวัน · งานธุรกิจ (ราคา คอนเทนต์ เว็บ) | ไม่ merge · ไม่ push เข้า main |
| **Claude Code** (VS Code) | เขียนโค้ดตามสเปก · รันเทสต์ · เขียน `reports/TASK_XXX.md` · push branch | ไม่ merge · ไม่ push เข้า main · ไม่แก้โค้ดที่ไม่มีสเปก · ไม่ตรวจงานตัวเองแล้วสรุปว่า merge ได้ · ไม่อ่านไฟล์ความลับ |

DeepSeek เลิกใช้เป็นคนเขียนหลักแล้ว (12 ธ.ค.) — ถ้ากลับมาใช้ ให้ทำตามวงจรเดียวกันแทน Claude Code

## วงจรของ 1 Task

```
Claude แชตเขียนสเปก → Human วาง tasks/TASK_XXX.md ลง main → Claude Code ทำส่วน A (สำรวจ) → หยุด
→ Claude แชตตรวจส่วน A → Human ส่งคำอนุมัติ → Claude Code ทำส่วนที่เหลือบน branch
→ เขียน reports/TASK_XXX.md → push branch → หยุด
→ Claude แชตดึง branch ตรวจ diff + รันเทสต์ซ้ำ → Human merge (Pull request บน GitHub)
→ Human deploy / วาง Code.gs (ถ้ามี) → ทดสอบบน LINE จริง → Claude แชตอัปเดต STATUS.md
```

กฎ: **1 task = 1 branch = 1 Pull request** · ทำทีละ task · task ใหม่แตก branch จาก main ที่ merge task ก่อนแล้วเท่านั้น
**ไม่มีอะไรเข้า main โดยไม่ผ่าน PR ยกเว้น** เอกสารที่ Human commit เอง (`STATUS.md`, `WORKFLOW.md`, `CLAUDE.md`, สเปกใน `tasks/`)

## วันทำงาน 1 วัน

### เริ่มวัน (5 นาที)
```powershell
cd D:\Projects\active\demo-nail-salon-bot
.\.venv\Scripts\Activate.ps1
git checkout main
git pull
git status -sb
```
`git status` ต้องขึ้น `## main...origin/main` และไม่มีไฟล์ค้าง แล้วเปิด Claude แชตด้วย **ข้อความเริ่มวัน** (ด้านล่าง)

### ระหว่างวัน
- งานโค้ด: ตามวงจรข้างบน
- งานที่ไม่ใช่โค้ด (Render, LINE, ชีต, ลูกค้า, คลิป): ทำคู่ขนานระหว่างรอ Claude Code
- เจอเรื่องใหม่ที่ต้องทำ → บอก Claude แชตให้เพิ่มใน Backlog ของ `STATUS.md` อย่าเก็บไว้ในหัว
- แก้ `apps_script/Code.gs` แล้ว → ต้องวางใหม่ใน Google เอง (Deploy → Manage deployments → ดินสอ → New version)

### จบวัน (5 นาที)
1. ส่ง **ข้อความจบวัน** ให้ Claude แชต → ได้ `STATUS.md` (และ `WORKFLOW.md` ถ้าเปลี่ยน) ฉบับใหม่ในโฟลเดอร์ repo
2. แล้ว:
   ```powershell
   git checkout main
   git pull
   git add STATUS.md
   git commit -m "docs(status): end of day"
   git push
   ```
3. branch ที่ Claude Code ทำค้าง ให้ push ไว้ (ไม่ merge)

## เมื่อไหร่ควรเปิดแชตใหม่

- **Claude แชต:** เปิดแชตใหม่เมื่อเริ่มสัปดาห์ใหม่ หรือเมื่อแชตเดิมยาวจนตอบช้าหรือลืมเรื่องต้นแชต
  แยกแชตตามเรื่องได้: แชต **Dev** (โค้ด/ระบบ) กับแชต **ธุรกิจ** (ลูกค้า ราคา คลิป เว็บ)
- **Claude Code:** 1 task ต่อ 1 session — task ใหม่เปิด session ใหม่ · หลังแก้ `CLAUDE.md` ต้องเปิด session ใหม่

## ข้อความสำเร็จรูป

### เริ่มวัน / เปิด Claude แชตใหม่
```
งานโปรเจกต์ Next Brain ต่อจากเมื่อวาน
อ่าน STATUS.md, WORKFLOW.md และ PROJECT_CONTRACT.md จาก repo Peterthawong/demo-nail-salon-bot
(ใช้สิทธิ์อ่าน repo ผ่าน add_repo) แล้วสรุปให้ฉัน 3 อย่าง:
1. ตอนนี้งานค้างอะไรอยู่  2. วันนี้ควรทำอะไรก่อน  3. มีอะไรที่ต้องให้ฉันตัดสินใจไหม
```

### ส่ง task ใหม่ให้ Claude Code
```
ทำ tasks/TASK_XXX_*.md
git checkout main แล้ว git pull ก่อนเริ่ม
ทำส่วน A เท่านั้น ห้ามแก้ไฟล์ใด ๆ ส่งผลตามที่สเปกกำหนดแล้วหยุดรออนุมัติ
```

### อนุมัติให้ Claude Code ทำต่อ (หลัง Claude แชตตรวจส่วน A)
```
ส่วน A ผ่านการตรวจแล้ว [ใส่ข้อสังเกตจาก Claude แชต ถ้ามี]
ทำส่วนที่เหลือตามสเปก บน branch task-XXX-ชื่องาน
เขียน reports/TASK_XXX.md แล้ว push branch และหยุด ห้าม merge เข้า main
```

### ขอให้ Claude แชตตรวจงาน
```
Claude Code push branch task-XXX-ชื่องาน แล้ว ตรวจให้หน่อย
```
(Claude แชตดึง branch อ่าน `reports/TASK_XXX.md` ตรวจ diff เทียบสเปก และรันเทสต์ทุกไฟล์ซ้ำ แล้วบอกว่า merge ได้ไหม)

### จบวัน
```
จบวัน
```
(Claude แชตดึง STATUS.md ล่าสุดจาก repo/โฟลเดอร์ แล้วเขียนฉบับใหม่ลงโฟลเดอร์ให้)

## กฎความปลอดภัย (ย้ำ)
- ความลับไม่เข้า repo ไม่เข้าแชต ไม่อยู่ในภาพหน้าจอที่ส่ง (ภาพหน้า Environment ของ Render ส่งได้เมื่อค่าถูกซ่อนเป็นจุด)
- ตอน Claude Code ขออนุญาตรันคำสั่ง: ปฏิเสธ `git add .` · `git merge` · `git push origin main` · `git push --force` · คำสั่งที่อ่านไฟล์ `.env` หรือไฟล์ความลับ
- `git add` ระบุชื่อไฟล์ทุกครั้ง
- ไฟล์ชั่วคราว (`baseline.txt`, `patch_*.py`, `logs/`) ไม่ commit
- ข้อมูลทดสอบบน LINE / ในชีต / ในคลิป ใช้ชื่อและเบอร์สมมติเท่านั้น (สัญญาข้อ 8)
