# TASK_008 — รายงาน: ปุ่ม Quick Reply ยืนยันจอง / ยืนยันยกเลิก

branch: `task-008-quick-reply-buttons` · ทำเสร็จและ push แล้ว · **ยังไม่ merge** (Human Lead เป็นคน merge)
ข้อมูลทดสอบทั้งหมดเป็นข้อมูลสมมติ (สัญญาข้อ 8)

## 1. ผลส่วน A (ฉบับเต็ม 8 ข้อ — ส่งและได้รับอนุมัติก่อนทำส่วน B)

### A1. สถานะ git
ครั้งแรก `main` ไม่สะอาด (`M STATUS.md`, `?? tasks/TASK_008_...`) เพราะ Human Lead ยังไม่ได้ push · ผมหยุดและแจ้ง · หลัง Human Lead push แล้ว `git status -sb` สะอาดและแตก branch จาก `main` ล่าสุด

### A2. เส้นทางที่บอทขอให้พิมพ์ "ยืนยัน"
| เส้นทาง | ที่ (ก่อนแก้) | ปุ่ม | เหตุผล |
| --- | --- | --- | --- |
| สรุปการจองใหม่ `propose_reply` | `ai_agent.py:2052-2058` · `_MSG_PROPOSE_ASK_CONFIRM` | **มี → `booking`** | โค้ดสร้างข้อความเอง และมีร่างค้างอยู่แน่นอน |
| ถามยืนยันยกเลิก | `ai_agent.py:2023` · `_MSG_CANCEL_ASK_CONFIRM` | **มี → `cancel`** | โค้ดสร้างเอง และตั้ง `PENDING_CANCELS` แล้ว |
| หลังแก้ร่าง (tool call หรือแท็ก `[BOOKING_DRAFT]`) | จุดเดียวกับแถวแรก | มี (ได้เอง) | ผ่านโค้ดเส้นทางเดียวกัน |
| ร่างที่กู้จากประวัติ `_ensure_draft` | `ai_agent.py:622` | ไม่ต้อง | กู้เงียบ ๆ ตอนลูกค้าพิมพ์ยืนยันอยู่แล้ว ไม่มีข้อความขอให้ยืนยัน |
| `_MSG_BAD_DATE_*`, `_MSG_SLOT_TAKEN_CUSTOMER`, `_MSG_BAD_TIME_CUSTOMER` | `ai_agent.py:118-123` | **ไม่ควรมี** | ต้องแจ้งวัน/เวลาใหม่ก่อน ปุ่ม `ยืนยัน` จะยืนยันร่างเดิมที่ผิด · slot_taken ไม่มีร่างเหลือ |
| `_MSG_NEED_CONFIRM_CUSTOMER` | `ai_agent.py:825,997` | **ไม่ควรมี** | guard ดักข้อความ AI ไม่รับประกันว่ามีร่าง |
| `_MSG_PROPOSE_RETRY`, `_MSG_PROPOSE_BAD_FIELD`, `_MSG_NO_DRAFT` | — | ไม่ควรมี | ไม่มีร่างที่ใช้ได้ |

### A3. ทางส่งข้อความใน main.py
- `_reply_or_push` สร้าง `TextMessage` สองที่ (reply และ fallback push) แนบ `quick_reply=` ได้ทั้งคู่
- `_process_user_text` เป็นจุดเดียวที่ส่งคำตอบจาก AI · coalesce (`_enqueue_user_message` → `_flush_coalesce_buffer`) เรียก `_process_user_text` ทางเดียวกัน ปุ่มจึงขึ้นตามข้อความสุดท้าย
- `_send_quick_reply` / `_process_non_text_event` / ข้อความ error ไม่ส่งปุ่ม

### A4. line-bot-sdk (รันจริงใน .venv)
```
Python 3.13.3
line-bot-sdk 3.13.0
imports OK  (QuickReply, QuickReplyItem, MessageAction, TextMessage, ReplyMessageRequest, PushMessageRequest)
{"type": "text", "quickReply": {"items": [{"action": {"type": "message", "label": "✅ ...", "text": "ยืนยัน"}, "type": "action"}]}, "text": "x"}
```

### A5. `_looks_like_confirm` (รันจริง)
```
'ยืนยัน'       True   deny-hit: []
'ยืนยันยกเลิก'  False  deny-hit: ['ยกเลิก']
'ขอแก้ไข'      False  deny-hit: ['ขอแก้']
'ไม่ยกเลิก'     False  deny-hit: ['ไม่', 'ยกเลิก']
```
กับดักข้อ 1 ยืนยันแล้ว · ความยาวป้าย (`len()`): 11 / 8 / 14 / 12 (≤ 20 ทั้งหมด)

### A6. `ไม่ยกเลิก` ไปถึงไหน (ก่อนแก้)
`ai_agent.py` fast-path pending cancel: เข้าสาขา `elif any(d in ... _DENY_WORDS)` → ล้าง `PENDING_CANCELS` แล้วไม่ `return` → ไหลต่อไปเรียก AI → AI อาจใส่ `[CANCEL_BOOKING]` แล้วถามยกเลิกซ้ำ กับดักข้อ 2 ยืนยันแล้ว
**ยืนยันซ้ำด้วยการรันในส่วน B:** ปิด fast-path ใหม่ (ล้าง `_CANCEL_DECLINE_EXACT`) แล้วรัน `test_quick_reply.py` → 7 checks ล้ม (บอทตอบคำถามยกเลิกซ้ำและเรียก AI เพิ่ม 1 ครั้ง) ตรงกับที่วิเคราะห์

### A7. การออกแบบที่อนุมัติ
- `ai_agent.confirm_buttons(reply_text)` คืน `"booking"` / `"cancel"` / `""` ตรวจจากส่วนท้ายของค่าคงที่ (ไม่ hard-code ซ้ำ) · `ask_shop_ai` ยังคืน tuple 3 ค่า
- fast-path คำปฏิเสธ: ตอบข้อความคงที่เมื่อข้อความหลัง `_normalize_thai` **เท่ากับ** `ไม่ยกเลิก` · `ไม่ต้องยกเลิก` · `ยังไม่ยกเลิก` · `ไม่` · `ไม่แล้ว` · คำปฏิเสธอื่นและ `ไม่เป็นไร` คงพฤติกรรมเดิม
- ข้อความคงที่ถ้อยคำตามที่ Human Lead กำหนดตรงตัว · grep ยืนยันว่าเทสต์เดิมอ้างค่าคงที่ (`test_propose_booking.py`, `test_propose_fix.py`) ไม่ hard-code ถ้อยคำ → ไม่ต้องแก้เทสต์เดิม
- ผลจริง: ไม่มีเทสต์เดิมไฟล์ใดต้องแก้ แต่ `test_production_readiness.py` ล้มชั่วคราวตอนแรก (ดูหัวข้อ 4)

### A8. Baseline (ก่อนแก้, Python 3.13.3)
เทสต์ทั้ง 23 ไฟล์ exit 0 · `node apps_script/test_code.js` → `TOTAL: 35 checks, 0 failed`, exit 0

## 2. commit (`git show --stat`)
```
fcca031 feat(ai_agent): mark replies that need confirm buttons
 ai_agent.py | 19 +++++++++++++++++--
 1 file changed, 17 insertions(+), 2 deletions(-)
```
```
e884934 fix(ai_agent): answer "not cancel" without calling the AI
 ai_agent.py | 12 ++++++++++++
 1 file changed, 12 insertions(+)
```
```
5de80c5 feat(main): attach LINE quick reply buttons to confirm prompts
 main.py | 48 ++++++++++++++++++++++++++++++++++++++++++------
 1 file changed, 42 insertions(+), 6 deletions(-)
```
```
09575e8 test(main): cover quick reply buttons and cancel decline
 test_quick_reply.py | 318 ++++++++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 318 insertions(+)
```
```
8985c1a docs(readme): document confirm buttons
 HANDOFF_DEV.md | 28 ++++++++++++++++++++++++++++
 README.md      |  3 +++
 2 files changed, 31 insertions(+)
```

(commit `docs(report): TASK_008` ที่เพิ่มไฟล์นี้อยู่ถัดจากรายการข้างบน — ดู `git log --oneline main..HEAD`)

## 3. diff เต็ม `git diff main -- ai_agent.py main.py`
```diff
diff --git a/ai_agent.py b/ai_agent.py
index d93bebf..a0b4270 100644
--- a/ai_agent.py
+++ b/ai_agent.py
@@ -761,7 +761,7 @@ _MSG_DUPLICATE_CUSTOMER = "\u0e04\u0e34\u0e27\u0e19\u0e35\u0e49\u0e16\u0e39\u0e0
 _MSG_PENDING_ADMIN = "\u26a0\ufe0f \u0e1a\u0e31\u0e19\u0e17\u0e36\u0e01\u0e04\u0e34\u0e27\u0e43\u0e19\u0e23\u0e30\u0e1a\u0e1a\u0e41\u0e25\u0e49\u0e27 \u0e41\u0e15\u0e48\u0e2a\u0e48\u0e07\u0e40\u0e02\u0e49\u0e32 Google Sheets \u0e44\u0e21\u0e48\u0e2a\u0e33\u0e40\u0e23\u0e47\u0e08 [%(shop)s]\n%(summary)s\n\u0e2a\u0e32\u0e40\u0e2b\u0e15\u0e38: %(error)s\n\u0e23\u0e30\u0e1a\u0e1a\u0e08\u0e30\u0e25\u0e2d\u0e07\u0e2a\u0e48\u0e07\u0e43\u0e2b\u0e21\u0e48\u0e2d\u0e31\u0e15\u0e42\u0e19\u0e21\u0e31\u0e15\u0e34 \u0e01\u0e23\u0e38\u0e13\u0e32\u0e15\u0e23\u0e27\u0e08\u0e2a\u0e2d\u0e1a\u0e0a\u0e35\u0e15\u0e14\u0e49\u0e27\u0e22\u0e04\u0e23\u0e31\u0e1a"
 _MSG_NO_DRAFT = 'ไม่พบข้อมูลการจองที่รอยืนยันค่ะ กรุณาแจ้งชื่อ เบอร์โทร บริการ และวัน-เวลาที่ต้องการอีกครั้งนะคะ'
 _MSG_PROPOSE_INTRO = "ขอทวนรายละเอียดการจองคิวให้ตรวจสอบนะคะ"
-_MSG_PROPOSE_ASK_CONFIRM = 'หากข้อมูลทั้งหมดถูกต้อง กรุณาพิมพ์คำว่า "ยืนยัน" เพื่อบันทึกคิว หรือแจ้งสิ่งที่ต้องการแก้ไขได้เลยค่ะ'
+_MSG_PROPOSE_ASK_CONFIRM = 'หากข้อมูลถูกต้อง กดปุ่ม "ยืนยันจอง" ด้านล่าง หรือพิมพ์คำว่า "ยืนยัน" เพื่อบันทึกคิว ถ้าต้องการแก้ไข กด "แก้ไข" หรือพิมพ์บอกได้เลยค่ะ'
 _MSG_PROPOSE_BAD_FIELD = "ขออภัยค่ะ ข้อมูล%(field)sยังไม่ถูกต้อง รบกวนแจ้งข้อมูลนี้ใหม่อีกครั้งนะคะ 🙏"
 _MSG_PROPOSE_RETRY = "ขออภัยค่ะ ระบบยังบันทึกรายละเอียดการจองไม่สำเร็จ รบกวนพิมพ์ ชื่อ เบอร์โทร บริการ วัน และเวลา ในข้อความเดียวอีกครั้งนะคะ 🙏"
 _MSG_SUMMARY = 'ชื่อลูกค้า: %(name)s\nเบอร์โทร: %(phone)s\nบริการ: %(service)s\nวัน-เวลา: %(date)s เวลา %(time)s\nหมายเหตุ: %(note)s'
@@ -1169,7 +1169,28 @@ def _validate_propose_draft(draft: dict, shop_id: str = ""):
     return validated.model_dump(), ""
 
 
-_MSG_CANCEL_ASK_CONFIRM = 'พบรายการนัดหมายของคุณค่ะ:\n\n%(summary)s\n\nหากต้องการยกเลิกนัดนี้ กรุณาพิมพ์คำว่า "ยืนยัน" นะคะ'
+_MSG_CANCEL_ASK_TAIL = 'หากต้องการยกเลิกนัดนี้ กดปุ่ม "ยืนยันยกเลิก" ด้านล่าง หรือพิมพ์คำว่า "ยืนยัน" นะคะ'
+_MSG_CANCEL_ASK_CONFIRM = 'พบรายการนัดหมายของคุณค่ะ:\n\n%(summary)s\n\n' + _MSG_CANCEL_ASK_TAIL
+
+
+_MSG_CANCEL_DECLINED = "ได้เลยค่ะ คิวเดิมของคุณยังอยู่นะคะ 🙏"
+# Compared with the whole message after _normalize_thai (which also drops
+# particles such as ค่ะ/นะ), so "ไม่ยกเลิกค่ะ" matches but "ขอเลื่อนได้ไหม" does not.
+_CANCEL_DECLINE_EXACT = {"ไม่ยกเลิก", "ไม่ต้องยกเลิก", "ยังไม่ยกเลิก", "ไม่", "ไม่แล้ว"}
+
+
+def confirm_buttons(reply_text: str) -> str:
+    """Which LINE quick-reply buttons a reply needs: "booking", "cancel" or "".
+
+    Both prompts are fixed texts built by this module (not by the AI), so an
+    exact match on the tail is enough. Everything else gets no buttons.
+    """
+    text = (reply_text or "").strip()
+    if text.endswith(_MSG_PROPOSE_ASK_CONFIRM):
+        return "booking"
+    if text.endswith(_MSG_CANCEL_ASK_TAIL):
+        return "cancel"
+    return ""
 _MSG_CANCEL_OK_CUSTOMER = "ยกเลิกนัดเรียบร้อยแล้วค่ะ 🙏\n\n%(summary)s\n\nขอบคุณที่แจ้งล่วงหน้าค่ะ"
 _MSG_CANCEL_NONE_CUSTOMER = "ไม่พบนัดที่สามารถยกเลิกได้ค่ะ 🙏\nกรุณาติดต่อเจ้าหน้าที่เพื่อตรวจสอบอีกครั้งนะคะ"
 _MSG_CANCEL_ADMIN = "⚠️ ลูกค้ายกเลิกนัด [%(shop)s]\n%(summary)s\n%(note)s"
@@ -1872,6 +1893,12 @@ async def ask_shop_ai(config: dict, user_id: str, user_message: str) -> tuple[st
                 reply_text, cancel_alert = await _cancel_booking(config, session_key, user_id)
                 logger.info(f"[{shop_id}] Fast-path cancel handled in {time.time() - t0:.2f}s")
                 return reply_text, cancel_alert, None
+            elif _normalize_thai(clean_msg) in _CANCEL_DECLINE_EXACT:
+                await _state_pop(PENDING_CANCELS, session_key, None)
+                prior_history = await _state_get(CHAT_HISTORIES, session_key, []) or []
+                await _save_turn_history(session_key, prior_history, bounded_msg, _MSG_CANCEL_DECLINED)
+                logger.info(f"[{shop_id}] Fast-path cancel declined in {time.time() - t0:.2f}s")
+                return _MSG_CANCEL_DECLINED, None, None
             elif any(d in _normalize_thai(clean_msg) for d in _DENY_WORDS):
                 await _state_pop(PENDING_CANCELS, session_key, None)
 
diff --git a/main.py b/main.py
index a3d1ac4..cbcfcca 100644
--- a/main.py
+++ b/main.py
@@ -15,8 +15,11 @@ from linebot.v3.messaging import (
     AsyncApiClient,
     AsyncMessagingApi,
     Configuration,
-    ReplyMessageRequest,
+    MessageAction,
     PushMessageRequest,
+    QuickReply,
+    QuickReplyItem,
+    ReplyMessageRequest,
     TextMessage
 )
 from linebot.v3.webhooks import ImageMessageContent, MessageEvent, TextMessageContent
@@ -27,7 +30,7 @@ from ai_agent import SYSTEM_ERROR_REPLY, BOOKING_SAVE_TIMEOUT
 from sheets_service import save_booking_to_sheets
 from config import discover_shop_ids, get_shop_config, inspect_shop_env
 from logging_config import setup_logging
-from ai_agent import ask_shop_ai, clear_knowledge_cache
+from ai_agent import ask_shop_ai, clear_knowledge_cache, confirm_buttons
 
 setup_logging()
 logger = logging.getLogger(__name__)
@@ -633,7 +636,31 @@ async def log_shops_on_startup():
         logger.error("state prune failed: %r", exc)
 
 
-async def _reply_or_push(line_bot_api, shop_id: str, user_id: str, reply_token: str, text: str) -> None:
+# (ป้าย, ข้อความที่ส่งเข้าแชตเมื่อกด) — ป้ายยาวไม่เกิน 20 ตัวอักษร
+# ปุ่มยกเลิกต้องส่ง "ยืนยัน": "ยืนยันยกเลิก" มีคำว่า "ยกเลิก" ซึ่งอยู่ใน _DENY_WORDS
+# ทำให้ _looks_like_confirm เป็น False และคิวจะไม่ถูกยกเลิก
+_CONFIRM_BUTTONS = {
+    "booking": (("✅ ยืนยันจอง", "ยืนยัน"), ("✏️ แก้ไข", "ขอแก้ไข")),
+    "cancel": (("✅ ยืนยันยกเลิก", "ยืนยัน"), ("↩️ ไม่ยกเลิก", "ไม่ยกเลิก")),
+}
+
+
+def _buttons_for(reply_text: str):
+    """QuickReply for a confirm prompt, or None for any other reply."""
+    spec = _CONFIRM_BUTTONS.get(confirm_buttons(reply_text))
+    if not spec:
+        return None
+    return QuickReply(
+        items=[
+            QuickReplyItem(action=MessageAction(label=label, text=sent_text))
+            for label, sent_text in spec
+        ]
+    )
+
+
+async def _reply_or_push(
+    line_bot_api, shop_id: str, user_id: str, reply_token: str, text: str, quick_reply=None
+) -> None:
     clean_text = (text or "").strip()
     if not clean_text:
         return
@@ -642,7 +669,7 @@ async def _reply_or_push(line_bot_api, shop_id: str, user_id: str, reply_token:
             await line_bot_api.reply_message(
                 ReplyMessageRequest(
                     reply_token=reply_token,
-                    messages=[TextMessage(text=clean_text)],
+                    messages=[TextMessage(text=clean_text, quick_reply=quick_reply)],
                 )
             )
             return
@@ -650,7 +677,9 @@ async def _reply_or_push(line_bot_api, shop_id: str, user_id: str, reply_token:
             logger.warning("[%s] reply_message failed, falling back to push: %r", shop_id, reply_exc)
     if user_id:
         await line_bot_api.push_message(
-            PushMessageRequest(to=user_id, messages=[TextMessage(text=clean_text)])
+            PushMessageRequest(
+                to=user_id, messages=[TextMessage(text=clean_text, quick_reply=quick_reply)]
+            )
         )
         PUSH_COUNTER[shop_id] = PUSH_COUNTER.get(shop_id, 0) + 1
 
@@ -725,7 +754,14 @@ async def _process_user_text(config: dict, user_id: str, user_text: str, reply_t
         try:
             async with AsyncApiClient(line_config) as api_client:
                 line_bot_api = AsyncMessagingApi(api_client)
-                await _reply_or_push(line_bot_api, shop_id, user_id, reply_token, reply_text)
+                # ส่ง quick_reply เฉพาะเมื่อมีปุ่ม — คำตอบอื่นเรียกเหมือนเดิมทุกประการ
+                buttons = _buttons_for(reply_text)
+                if buttons is not None:
+                    await _reply_or_push(
+                        line_bot_api, shop_id, user_id, reply_token, reply_text, quick_reply=buttons
+                    )
+                else:
+                    await _reply_or_push(line_bot_api, shop_id, user_id, reply_token, reply_text)
 
                 if booking_alert and config["admin_ids"]:
                     if isinstance(booking_alert, tuple):
```

## 4. ผลเทสต์ ก่อน / หลัง (exit code จริง)
`python --version` = **Python 3.13.3** (เครื่อง Human Lead · เซิร์ฟเวอร์เป็น 3.11 — ยังไม่ได้รันบน 3.11)

| ไฟล์ | ก่อน | หลัง |
| --- | --- | --- |
| test_admin_bookings.py | 0 | 0 |
| test_booking.py | 0 | 0 |
| test_cancel.py | 0 | 0 |
| test_capacity.py | 0 | 0 |
| test_claim_failure.py | 0 | 0 |
| test_claim_race.py | 0 | 0 |
| test_commit_validation.py | 0 | 0 |
| test_commits.py | 0 | 0 |
| test_config.py | 0 | 0 |
| test_confirm.py | 0 | 0 |
| test_dates.py | 0 | 0 |
| test_db_slot.py | 0 | 0 |
| test_draft_safety.py | 0 | 0 |
| test_guard.py | 0 | 0 |
| test_health.py | 0 | 0 |
| test_medical_message.py | 0 | 0 |
| test_production_readiness.py | 0 | 0 |
| test_propose_booking.py | 0 | 0 |
| test_propose_fix.py | 0 | 0 |
| test_quick_reply.py | (ไฟล์ใหม่) | 0 |
| test_retry_guard.py | 0 | 0 |
| test_set_service.py | 0 | 0 |
| test_sheets_contract.py | 0 | 0 |
| test_shop_settings.py | 0 | 0 |
| node apps_script/test_code.js | 0 (35 checks, 0 failed) | 0 (TOTAL: 35 checks, 0 failed) |

`test_quick_reply.py` ใหม่: 68 checks, 0 failed · ไม่มีไฟล์ที่เคยผ่านแล้วล้ม

## 5. สิ่งที่เบี่ยงจากสเปก
1. **`main._process_user_text` ส่ง `quick_reply=` เข้า `_reply_or_push` เฉพาะตอนมีปุ่ม** (คำตอบอื่นเรียกแบบ 5 อาร์กิวเมนต์เหมือนเดิม) — เวอร์ชันแรกส่ง kwarg เสมอ ทำให้ `test_production_readiness.py` (ซึ่ง mock `_reply_or_push` ด้วยฟังก์ชัน 5 พารามิเตอร์) ล้ม · ผมไม่แก้เทสต์เดิมตามสเปก จึงแก้ที่ `main.py` แล้ว amend commit `feat(main)` ที่ยังไม่ได้ push (ไม่มีผลต่อพฤติกรรมที่ลูกค้าเห็น)
2. เพิ่มค่าคงที่ `_MSG_CANCEL_ASK_TAIL` (แยกส่วนท้ายของ `_MSG_CANCEL_ASK_CONFIRM`) เพื่อให้ `confirm_buttons` ตรวจจากค่าคงที่โดยไม่ hard-code ซ้ำ (ตามที่ Human Lead สั่ง) · `_MSG_CANCEL_ASK_CONFIRM` ยังมี placeholder `%(summary)s` เหมือนเดิม
3. ข้อความอื่นตามสเปกและที่ Human Lead อนุมัติทุกประการ ไม่มีเบี่ยงอื่น · ไม่แตะ prompt, `db.py`, `sheets_service.py`, `config.py`, `shop_env.py`, `apps_script/`, `STATUS.md`
4. ไม่ได้แก้ `_looks_like_confirm`, `_CONFIRM_WORDS`, `_DENY_WORDS`, `_commit_booking`, `_cancel_booking`

## 6. สิ่งที่ยังไม่พิสูจน์
- **หน้าตาปุ่มบน LINE จริง** (มือถือและ LINE คอม) — เทสต์ทั้งหมด mock LINE, ตรวจแค่ว่า `ReplyMessageRequest` / `PushMessageRequest` ที่ส่งออกมี `quick_reply` ถูกต้อง
- **LINE รับ quick_reply บน push จริง** (กรณี fallback) และป้ายที่มีอีโมจิ `✏️` `↩️` นับความยาวตามกฎ 20 ตัวของ LINE ไหม (`len()` ใน Python = 8 และ 12)
- พฤติกรรมกดปุ่ม → ข้อความเข้า webhook → fast-path ทำงานจริงบน LINE (เทสต์ครอบแค่ตัวข้อความ `ยืนยัน` ผ่าน `_looks_like_confirm` และ `ask_shop_ai`)
- รันบน Python 3.11 ของเซิร์ฟเวอร์ (ผมรันเฉพาะ 3.13.3)
- ข้อความคงที่ใหม่บนชีต/คลิปจริง (ถ้อยคำอ่านแล้วเป็นธรรมชาติ)

## 7. สิ่งที่ Human Lead ต้องทำหลัง merge
1. Render deploy main ใหม่ → ปลุกด้วย `/health/default` (ไม่แตะ env ไม่แตะ `Code.gs` ⇒ **ไม่ต้องวาง Apps Script ใหม่**)
2. ทดสอบบน LINE มือถือ: จอง → สรุปมีปุ่ม → กด `✅ ยืนยันจอง` → บันทึก + แถวในชีต · จองใหม่ → กด `✏️ แก้ไข` → บอทถามว่าจะแก้อะไร
3. ขอยกเลิก → มีปุ่ม → กด `↩️ ไม่ยกเลิก` → บอทบอกว่าคิวยังอยู่ (แถวไม่ขีด) → ขอยกเลิกอีกครั้ง → กด `✅ ยืนยันยกเลิก` → ชีตขีดฆ่า
4. พิมพ์ "ยืนยัน" เองแทนการกดปุ่ม → ต้องทำงานเหมือนเดิม
5. เปิดแชตเดียวกันบน LINE คอม ดูว่าปุ่มขึ้นไหม (ไม่ขึ้นไม่ถือว่าพัง แต่บันทึกไว้)
