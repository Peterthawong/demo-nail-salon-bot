# CLAUDE.md — กติกาสำหรับ Claude Code ใน repo นี้

ตอบเป็นภาษาไทย · เครื่องนี้เป็น Windows (PowerShell) · ใช้ `.venv` ของโปรเจกต์ (`.\.venv\Scripts\python.exe`)

## ก่อนเริ่มทุก session
1. อ่าน `STATUS.md`, `WORKFLOW.md`, `PROJECT_CONTRACT.md` ทั้งไฟล์ — ถ้าจะแตะโค้ด อ่าน `HANDOFF_DEV.md` ส่วนที่เกี่ยวด้วย
2. `git status -sb` และ `git log --oneline -3` — ถ้ามีไฟล์ค้างหรือไม่ได้อยู่บน branch ที่คาดไว้ **บอก Human Lead ก่อนทำอะไรต่อ**

## บทบาท
- Claude Code = **คนเขียนโค้ดตามสเปก** ใน `tasks/TASK_XXX_*.md` (ทำหน้าที่แทน DeepSeek ตามวงจรใน WORKFLOW)
- คนตรวจ = Claude อีก session ที่ไม่ได้เห็นตอนเขียน — **ห้ามตรวจงานตัวเองแล้วสรุปว่า merge ได้**
- Human Lead = ตัดสินใจ · merge · deploy · ตั้งค่า Render / LINE / ชีต

## กฎ git (ห้ามละเมิด)
- **ห้าม push เข้า `main` · ห้าม merge · ห้าม force push · ห้าม rebase branch ที่ push แล้ว**
- 1 task = 1 branch `task-XXX-ชื่องาน` แตกจาก `main` ล่าสุด = 1 Pull request (Human Lead เป็นคน merge)
- `git add` ระบุชื่อไฟล์ทุกครั้ง — ห้าม `git add .` / `git add -A`
- หลังทุก commit รัน `git show --stat HEAD` และตรวจว่าไฟล์ตรงกับที่ตั้งใจ
- commit message: `feat(module):` / `fix(module):` / `test(module):` / `docs(module):` / `chore(demo):` — 1 เรื่องต่อ 1 commit
- ไฟล์ชั่วคราว (`baseline.txt`, `patch_*.py`, `logs/`, `*.out`) ห้าม commit

## ขอบเขตงาน
- ทำเฉพาะสิ่งที่อยู่ในสเปกที่ Human Lead อนุมัติแล้ว — **ไม่มีสเปกใน `tasks/` = ไม่แก้โค้ด** ให้เสนอเป็นข้อความหรือร่างสเปกแทน
- core = `ai_agent.py`, `db.py`, `main.py`, `sheets_service.py`, `config.py`, `shop_env.py` — แตะได้เฉพาะไฟล์ที่สเปกระบุ
- **prompt ของ AI** (system instruction ใน `ai_agent.py`) ห้ามแก้ ถ้าสเปกไม่ได้สั่งตรง ๆ
- `apps_script/Code.gs` ห้ามแก้ถ้าไม่มีสเปก · ถ้าแก้ ต้องเขียนในรายงานว่า Human Lead ต้องวางโค้ดใหม่ใน Google Apps Script และ deploy ใหม่ (repo ไม่ deploy ให้เอง)
- ห้ามเพิ่ม dependency · ห้าม refactor นอกฟังก์ชันที่สเปกระบุ · ห้ามลบเทสต์เดิม
- ทำ **ส่วน A (สำรวจ) แล้วหยุดรออนุมัติ** ทุกครั้ง ก่อนแก้ไฟล์ใด ๆ
- เจอบั๊กนอก scope → จดใน `HANDOFF_DEV.md` หรือรายงาน ห้ามแก้เอง
- เบี่ยงจากสเปก → แจ้งก่อน commit ไม่ใช่แก้เงียบ
- เปลี่ยน interface / env / พฤติกรรมที่ลูกค้าเห็น → อัปเดต `HANDOFF_DEV.md` และ `README.md` ใน task เดียวกัน

## ความลับ
- ห้ามอ่าน แสดง หรือ grep: `.env`, `D:\Projects\_secrets\`, `Documents\nailly-secrets.txt` หรือไฟล์ใดที่มี token / key / secret
- ห้ามพิมพ์ key ลงคำสั่ง (ค้างใน history) — ถ้าต้องใช้ key ให้ Human Lead รันเองด้วย `Read-Host`
- ข้อมูลในเทสต์ / เอกสาร ต้องเป็นข้อมูลสมมติ (สัญญาข้อ 8)

## เทสต์
- ไฟล์ `test_*.py` เป็นสคริปต์ธรรมดา ไม่ใช่ pytest — รันทีละไฟล์:
  `Get-ChildItem test_*.py | ForEach-Object { Write-Host "== $($_.Name)"; .\.venv\Scripts\python.exe $_.Name; Write-Host "exit $LASTEXITCODE" }`
- เก็บผลก่อนแก้ (baseline) และหลังแก้ เทียบ exit code ทีละไฟล์
- "เทสต์ผ่าน" ≠ "ทำงานบน LINE จริง" — อะไรที่ยังไม่เห็นใน log จริง ให้รายงานว่า "ยังไม่พิสูจน์"

## รายงานเมื่อจบงาน
เขียนลงไฟล์ `reports/TASK_XXX.md` ใน branch เดียวกัน แล้ว commit (`docs(report): TASK_XXX`) ก่อน push มีหัวข้อตาม "สิ่งที่ต้องส่งกลับ" ในสเปก อย่างน้อย:
1. `git show --stat` ทุก commit
2. ผลเทสต์ทุกไฟล์ ก่อน/หลัง (exit code จริง ไม่สรุปเอง) + `python --version`
3. สิ่งที่เบี่ยงจากสเปก พร้อมเหตุผล (ไม่มีให้เขียน "ไม่มี")
4. สิ่งที่ยังไม่พิสูจน์ และสิ่งที่ Human Lead ต้องทำหลัง merge (Render env, Apps Script, ทดสอบบน LINE)

จบแล้ว push branch และหยุด — บอก Human Lead ประโยคเดียวว่า push branch อะไรแล้ว
