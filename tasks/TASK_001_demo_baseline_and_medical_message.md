# TASK 001 — Baseline ของ Demo + ข้อความ medical guard ที่ตั้งได้

อนุมัติโดย: Human Lead (ส่ง task นี้ = อนุญาตแตะ `ai_agent.py` ตามขอบเขตด้านล่างเท่านั้น — PROJECT_CONTRACT ข้อ 5)
Repo: demo-nail-salon-bot · branch ใหม่: `task-001-medical-message` (ห้ามทำบน main)
อ่านก่อนเริ่ม: `PROJECT_CONTRACT.md` ทั้งไฟล์ · `README.md` · `HANDOFF_DEV.md` ส่วนที่พูดถึง guard (FB-07)

ทำทีละส่วนตามลำดับ ส่งผลของแต่ละส่วนก่อนไปส่วนถัดไป

---

## ส่วน A — Baseline (ห้ามแก้ไฟล์ใด ๆ)

เป้าหมาย: รู้สภาพจริงของ test ก่อนแก้อะไร จะได้แยกออกว่าอะไรพังเพราะงานนี้

1. `git status -sb` และ `git log --oneline -5` — แนบ output
2. ติดตั้งตาม README (`.venv` + `pip install -r requirements.txt`)
3. รันทุกไฟล์ทดสอบ แล้วแนบ output **เต็ม** (ห้ามสรุปเอง):
   ```powershell
   Get-ChildItem test_*.py | ForEach-Object { Write-Host "== $($_.Name)"; python $_.Name; Write-Host "exit=$LASTEXITCODE" }
   ```
4. ทำตารางจาก output จริง: ชื่อไฟล์ · exit code · ผ่าน/ล้ม · ถ้าล้ม ให้คัดบรรทัด error แรกมา
   ห้ามนับ PASS/FAIL ด้วย regex ที่ยังไม่ทดสอบ (บทเรียนข้อ 6) — ใช้ exit code ที่โปรแกรมคืนมา

**หยุดตรงนี้ ส่งผลส่วน A ให้ Human Lead ก่อน**

---

## ส่วน B — แก้ข้อ pytest ในสัญญา (เอกสารอย่างเดียว)

ปัญหา: `PROJECT_CONTRACT.md` บรรทัด Definition of Done เขียนว่า `Code รันผ่าน pytest ทั้งหมด`
แต่ไฟล์ทดสอบเป็นสคริปต์ Python ธรรมดา (ดูหัวไฟล์ `test_guard.py`: "Plain script, no pytest") และ pytest ไม่อยู่ใน requirements

แก้: แทนบรรทัดนั้นด้วย
```
- [ ] รัน `test_*.py` ทุกไฟล์ด้วย `python` แล้วผ่าน (ไฟล์ทดสอบเป็นสคริปต์ธรรมดา ไม่ได้ใช้ pytest — ดู README) ·
      ไฟล์ที่ล้มเพราะข้อจำกัดเดิมที่บันทึกไว้ใน HANDOFF_DEV.md ให้ระบุชื่อไฟล์และเหตุผล
```
- ใช้การนับ anchor: ข้อความเดิมต้องพบ **1 ครั้งพอดี** ถ้าไม่ใช่ 1 ให้หยุดและรายงาน (บทเรียนข้อ 1 ส่วน .md)
- commit แยก: `docs(contract): run test scripts with python, not pytest`
- `git add PROJECT_CONTRACT.md` เท่านั้น แล้ว `git show --stat HEAD` ต้องเห็น 1 file changed

---

## ส่วน C — ข้อความ medical guard ที่ตั้งผ่าน env

### ปัญหา
`ai_agent.py` มีข้อความคงที่:
```
_MSG_MEDICAL_GUARD_CUSTOMER = "ขออภัยค่ะ เรื่องการวินิจฉัยโรคและการใช้ยา ทางร้านให้คุณหมอเป็นผู้ประเมินโดยตรงนะคะ ..."
```
ร้านเล็บไม่มี "คุณหมอ" ถ้าลูกค้าถามเรื่องยาหรืออาการ บอทจะตอบว่าคุณหมอจะประเมิน ซึ่งไม่จริงสำหรับร้านนี้

### สเปก
1. เพิ่มฟังก์ชันใน `ai_agent.py` (ใกล้ `_guard_mode`):
   ```python
   def _medical_guard_message() -> str:
       """Customer text for a blocked medical reply. MEDICAL_GUARD_MESSAGE overrides; read on every call."""
       value = (os.getenv("MEDICAL_GUARD_MESSAGE") or "").strip()
       return value or _MSG_MEDICAL_GUARD_CUSTOMER
   ```
2. ใน `_guard_risky_reply` เปลี่ยน **เฉพาะ** บรรทัด
   `return _MSG_MEDICAL_GUARD_CUSTOMER, GUARD_KIND_MEDICAL, medical_mode`
   เป็น
   `return _medical_guard_message(), GUARD_KIND_MEDICAL, medical_mode`
3. ห้ามแก้: ค่า `_MSG_MEDICAL_GUARD_CUSTOMER` เดิม · `_MEDICAL_TOKENS` · ลำดับการตรวจ guard · โหมด warn/off · price guard · booking claim guard
4. อ่าน env ทุกครั้งที่เรียก (ไม่อ่านตอน import) — เหมือน `_guard_mode`
5. ไม่ตั้งหรือค่าว่าง/มีแต่ช่องว่าง = ข้อความเดิมทุกตัวอักษร ⇒ repo คลินิกที่ไม่ตั้ง env นี้ทำงานเหมือนเดิม

### วิธีแก้ไฟล์
- ใช้ patch script: ประกอบไฟล์ทั้งไฟล์ → `compile(out, "ai_agent.py", "exec")` → ผ่านแล้วค่อย `write_text()` (บทเรียนข้อ 1)
- anchor แต่ละจุดต้องพบ 1 ครั้งพอดี · loop ใช้ `for i, (old, new) in enumerate(PAIRS, 1)` (บทเรียนข้อ 7)
- ตั้งชื่อสคริปต์ `patch_*.py` (`.gitignore` กันไว้แล้ว) ห้าม commit สคริปต์

### เทสต์ใหม่: `test_medical_message.py`
สไตล์เดียวกับ `test_guard.py`: สคริปต์ธรรมดา พิมพ์ PASS/FAIL ต่อเคส, exit 1 เมื่อมีเคสล้ม, ข้อความไทยเขียนเป็น `\uXXXX`
คืนค่า env เดิมหลังแต่ละเคส (ห้ามให้เคสหนึ่งรั่วไปอีกเคส)

| เคส | env | ข้อความที่ส่งเข้า `_guard_risky_reply` | ต้องได้ |
| --- | --- | --- | --- |
| M1 | ไม่ตั้ง `MEDICAL_GUARD_MESSAGE` | ข้อความที่มีคำว่า "กินยา" | kind=`medical`, text == `_MSG_MEDICAL_GUARD_CUSTOMER` |
| M2 | ตั้งเป็นข้อความทดสอบ X | เหมือน M1 | kind=`medical`, text == X |
| M3 | ตั้งเป็น `"   "` (ช่องว่างล้วน) | เหมือน M1 | text == `_MSG_MEDICAL_GUARD_CUSTOMER` |
| M4 | ตั้ง X + `MEDICAL_GUARD_MODE=warn` | เหมือน M1 | kind=`medical`, text == ข้อความที่ส่งเข้า (ไม่ถูกแทน) |
| M5 | ตั้ง X → เรียก → เปลี่ยนเป็น Y → เรียกซ้ำ | เหมือน M1 | ครั้งแรกได้ X ครั้งที่สองได้ Y (อ่านทุกครั้ง) |
| M6 | ตั้ง X | ข้อความราคา "ราคา 500 บาท" (ไม่มีคำแพทย์) | kind=`price` ไม่ใช่ medical, text ไม่ใช่ X |

- รัน `test_medical_message.py` **ก่อนแก้** `ai_agent.py` → ต้องล้มที่ M2/M5 (บันทึก output ไว้)
- หลังแก้ → ต้องผ่านทุกเคส และ `test_guard.py` ต้องผ่านเหมือนใน baseline ส่วน A

### เอกสาร
- `README.md` ตารางค่าตั้ง: เพิ่มแถว `MEDICAL_GUARD_MESSAGE` = "ข้อความแทนเมื่อบอทถูกกันเรื่องยา/อาการ (ไม่ตั้ง = ข้อความเดิมที่อ้างถึงคุณหมอ)"
- `HANDOFF_DEV.md`: เพิ่มหัวข้อใหม่ต่อท้ายไฟล์ (อ่านท้ายไฟล์จริงก่อน — บทเรียนข้อ 5) บอกว่าเพิ่มอะไร, ค่า default, ชื่อเทสต์
  ห้ามจด SHA หรือจำนวนเทสต์ (บทเรียนข้อ 10)

### Commit
- `feat(ai_agent): allow MEDICAL_GUARD_MESSAGE override` → `ai_agent.py`
- `test(ai_agent): cover MEDICAL_GUARD_MESSAGE override` → `test_medical_message.py`
- `docs(readme): document MEDICAL_GUARD_MESSAGE` → `README.md`, `HANDOFF_DEV.md`
- `git add` ระบุชื่อไฟล์ทุกครั้ง · หลังทุก commit แนบ `git show --stat HEAD`
- push branch แล้วหยุด **ห้าม merge เข้า main** — รอตรวจ

---

## สิ่งที่ต้องส่งกลับ (ครบทุกข้อถึงจะถือว่าเสร็จ)
1. ตาราง baseline ส่วน A + output เต็ม
2. output ของ `test_medical_message.py` ก่อนแก้ (ล้ม) และหลังแก้ (ผ่าน)
3. output ของการรันเทสต์ทุกไฟล์หลังแก้ เทียบกับ baseline: ไฟล์ไหนเปลี่ยนสถานะ (ต้องไม่มีไฟล์ที่ผ่านใน baseline แล้วล้มหลังแก้)
4. `git show --stat` ของทุก commit
5. `git diff main -- ai_agent.py` เต็ม
6. สิ่งที่เบี่ยงจากสเปก (ถ้ามี) พร้อมเหตุผล — ถ้าไม่มีให้เขียนว่า "ไม่มี"

## หลัง merge (Human Lead ทำเอง ไม่ใช่ DeepSeek)
ตั้ง env บนเซิร์ฟเวอร์ Demo:
```
MEDICAL_GUARD_MESSAGE=ขออภัยค่ะ เรื่องอาการผิดปกติและการใช้ยา ทางร้านไม่สามารถให้คำแนะนำได้ แนะนำให้ปรึกษาแพทย์นะคะ รบกวนรอสักครู่ เดี๋ยวทีมงานติดต่อกลับไปค่ะ
```
แล้วทดสอบใน LINE OA Demo: ถาม "เล็บอักเสบกินยาอะไรดี"
- guard ตรวจที่ **คำตอบของบอท** ไม่ใช่คำถามของลูกค้า ⇒ ถ้าบอทตอบโดยมีคำใน `_MEDICAL_TOKENS` (เช่น "ทานยา") จะได้ข้อความใหม่นี้ ไม่มีคำว่า "คุณหมอ"
- ถ้าบอทตอบเลี่ยงไปเองโดยไม่มีคำในรายการ = guard ไม่ทำงานในรอบนั้น ถือว่าปกติ (ยังไม่พิสูจน์บน LINE — บทเรียนข้อ 9) ·
  ดู log หา `GUARD_KIND_MEDICAL` / คำว่า medical เพื่อยืนยัน
