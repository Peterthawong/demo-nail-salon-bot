/**
 * Apps Script ของ Google Sheet ร้าน Demo Nailly Studio
 *
 * สัญญากับบอท (sheets_service.py · HANDOFF §28):
 *   GET  ?shop_id=...             → ข้อความข้อมูลร้าน (จากแท็บ ข้อมูลร้าน / บริการ / FAQ)
 *   POST JSON (ไม่มี action)       → เพิ่มคิวในแท็บ คิว · booking_uid ซ้ำ = ไม่เพิ่มแถวใหม่
 *   POST JSON {"action":"cancel"} → เปลี่ยนสถานะแถวที่ booking_uid ตรงเป็น "ยกเลิกแล้ว"
 *   ตอบเป็นข้อความล้วน: SUCCESS | NOT_FOUND | UNAUTHORIZED | ERROR
 *   (บอทถือว่าสำเร็จเมื่อได้ SUCCESS ตรงทุกตัวอักษรเท่านั้น)
 *
 * secret: ตั้ง Script property ชื่อ APPS_SCRIPT_SECRET ให้ตรงกับ env APPS_SCRIPT_SECRET ของบอท
 *   **ต้องตั้ง** — secret ไม่ตรง หรือไม่ได้ตั้ง Script property = ทุกคำขอ POST ได้ UNAUTHORIZED
 *
 * แถวที่ยกเลิก: setupSheets สร้างกฎจัดรูปแบบตามเงื่อนไขให้ขีดฆ่าทั้งแถวเมื่อ สถานะ = ยกเลิกแล้ว
 *   (ชีตเดิมรัน setupSheets ซ้ำได้ ไม่ลบข้อมูล และไม่สร้างกฎซ้ำ)
 *
 * วิธีติดตั้ง: apps_script/README.md
 */

var SHEET_SHOP = 'ข้อมูลร้าน';
var SHEET_SERVICES = 'บริการ';
var SHEET_FAQ = 'FAQ';
var SHEET_QUEUE = 'คิว';

var HEADERS = {};
HEADERS[SHEET_SHOP] = ['หัวข้อ', 'ข้อมูล'];
HEADERS[SHEET_SERVICES] = ['บริการ', 'ราคา (บาท)', 'ใช้เวลา (นาที)', 'รายละเอียด'];
HEADERS[SHEET_FAQ] = ['คำถาม', 'คำตอบ'];
HEADERS[SHEET_QUEUE] = ['เวลาบันทึก', 'ชื่อลูกค้า', 'เบอร์โทร', 'บริการ', 'วันที่', 'เวลา',
                        'หมายเหตุ', 'สถานะ', 'booking_uid', 'user_id'];

// ตำแหน่งคอลัมน์ในแท็บ คิว (เริ่มที่ 0)
var Q_STATUS = 7;
var Q_UID = 8;

var STATUS_BOOKED = 'จองแล้ว';
var STATUS_CANCELLED = 'ยกเลิกแล้ว';

var MAX_FIELD_LENGTH = 300;
var CANCELLED_FONT_COLOR = '#9e9e9e';


// ---------- GET: ข้อมูลร้าน ----------

function doGet(e) {
  try {
    return text_(buildKnowledge_());
  } catch (err) {
    console.error('doGet failed: ' + err);
    return text_('');
  }
}

function buildKnowledge_() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var shop = dataRows_(ss.getSheetByName(SHEET_SHOP));
  var services = dataRows_(ss.getSheetByName(SHEET_SERVICES));
  var faq = dataRows_(ss.getSheetByName(SHEET_FAQ));

  var shopName = '';
  shop.forEach(function (r) { if (str_(r[0]) === 'ชื่อร้าน') shopName = str_(r[1]); });

  var lines = [];
  lines.push('ข้อมูลร้าน' + (shopName ? ' ' + shopName : ''));
  lines.push('');
  shop.forEach(function (r) {
    if (str_(r[0])) lines.push('- ' + str_(r[0]) + ': ' + str_(r[1]));
  });

  if (services.length) {
    lines.push('');
    lines.push('บริการและราคา (เวลาจองคิว ให้ใช้ชื่อบริการตามรายการนี้ทุกตัวอักษร):');
    services.forEach(function (r) {
      var name = str_(r[0]);
      if (!name) return;
      var line = '- ' + name;
      if (str_(r[1])) line += ': ' + formatPrice_(r[1]) + ' บาท';
      if (str_(r[2])) line += ' (ประมาณ ' + str_(r[2]) + ' นาที)';
      if (str_(r[3])) line += ' — ' + str_(r[3]);
      lines.push(line);
    });
  }

  if (faq.length) {
    lines.push('');
    lines.push('คำถามที่พบบ่อย:');
    faq.forEach(function (r) {
      if (!str_(r[0])) return;
      lines.push('ถาม: ' + str_(r[0]));
      lines.push('ตอบ: ' + str_(r[1]));
    });
  }

  return lines.join('\n');
}


// ---------- POST: จอง / ยกเลิก ----------

function doPost(e) {
  var data;
  try {
    data = JSON.parse(e && e.postData && e.postData.contents);
  } catch (err) {
    return text_('ERROR');
  }
  if (!data || typeof data !== 'object') return text_('ERROR');

  var expected = PropertiesService.getScriptProperties().getProperty('APPS_SCRIPT_SECRET') || '';
  if (!expected || !constantTimeEquals_(str_(data.secret), expected)) return text_('UNAUTHORIZED');

  var lock = LockService.getScriptLock();
  try {
    lock.waitLock(10000);
  } catch (err) {
    return text_('ERROR');
  }
  try {
    var action = str_(data.action || 'create').toLowerCase();
    if (action === 'create') return text_(createBooking_(data));
    if (action === 'cancel') return text_(cancelBooking_(data));
    return text_('ERROR');
  } catch (err) {
    console.error('doPost failed: ' + err);
    return text_('ERROR');
  } finally {
    lock.releaseLock();
  }
}

function createBooking_(data) {
  var sheet = queueSheet_();
  var uid = str_(data.booking_uid);

  var row = [
    Utilities.formatDate(new Date(), 'Asia/Bangkok', 'yyyy-MM-dd HH:mm:ss'),
    pick_(data, ['customer_name', 'patient_name']),
    pick_(data, ['phone']),
    pick_(data, ['service_name', 'service']),
    pick_(data, ['booking_date', 'date']),
    pick_(data, ['booking_time', 'time', 'preferred_time']),
    pick_(data, ['note']),
    STATUS_BOOKED,
    uid,
    pick_(data, ['user_id'])
  ].map(safeCell_);

  if (uid) {
    var existingRow = findRowByUid_(sheet, uid);
    if (existingRow > 0) {
      var existingStatus = str_(sheet.getRange(existingRow, Q_STATUS + 1).getValues()[0][0]);
      if (existingStatus !== STATUS_CANCELLED) return 'SUCCESS';  // ส่งซ้ำ (retry/resync) ไม่เพิ่มแถว
      // เคยยกเลิกไว้แล้วกลับมาจองซ้ำด้วย uid เดิม → เปิดคิวกลับมาเป็นจองแล้ว
      var reopenTarget = sheet.getRange(existingRow, 1, 1, row.length);
      reopenTarget.setNumberFormat('@');
      reopenTarget.setValues([row]);
      return 'SUCCESS';
    }
  }

  var target = sheet.getRange(sheet.getLastRow() + 1, 1, 1, row.length);
  target.setNumberFormat('@');  // เก็บเป็นข้อความ: เบอร์ขึ้นต้น 0 / วันที่ ISO ไม่ถูกแปลง
  target.setValues([row]);
  return 'SUCCESS';
}

function cancelBooking_(data) {
  var sheet = queueSheet_();
  var uid = str_(data.booking_uid);
  if (!uid) return 'NOT_FOUND';

  var rowIndex = findRowByUid_(sheet, uid);
  if (rowIndex < 1) return 'NOT_FOUND';

  sheet.getRange(rowIndex, Q_STATUS + 1).setValue(STATUS_CANCELLED);  // ยกเลิกซ้ำ = ผลเดิม
  return 'SUCCESS';
}

/** คืนเลขแถวในชีต (เริ่ม 1) ของแถวที่ booking_uid ตรง หรือ 0 ถ้าไม่เจอ */
function findRowByUid_(sheet, uid) {
  var last = sheet.getLastRow();
  if (last < 2) return 0;
  var values = sheet.getRange(2, Q_UID + 1, last - 1, 1).getValues();
  for (var i = 0; i < values.length; i++) {
    if (str_(values[i][0]) === uid) return i + 2;
  }
  return 0;
}


// ---------- ตั้งค่าครั้งแรก ----------

/** รันครั้งเดียวจากหน้า Apps Script: สร้างแท็บที่ขาดและใส่หัวคอลัมน์ (ไม่ลบข้อมูลที่มีอยู่) */
function setupSheets() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  Object.keys(HEADERS).forEach(function (name) {
    var sheet = ss.getSheetByName(name) || ss.insertSheet(name);
    if (sheet.getLastRow() === 0) {
      sheet.getRange(1, 1, 1, HEADERS[name].length).setValues([HEADERS[name]]);
      sheet.setFrozenRows(1);
    }
  });
  var queue = ss.getSheetByName(SHEET_QUEUE);
  queue.getRange(1, 1, queue.getMaxRows(), HEADERS[SHEET_QUEUE].length).setNumberFormat('@');
  ensureCancelledStrike_(queue);
}

/**
 * ขีดฆ่าทั้งแถวในแท็บ คิว เมื่อคอลัมน์ สถานะ เป็น "ยกเลิกแล้ว" (กฎจัดรูปแบบตามเงื่อนไข)
 * ใช้กฎของชีตแทนการขีดตอนยกเลิก: แถวที่คนในร้านแก้สถานะเองก็ขีด และเปลี่ยนกลับเป็นจองแล้วเส้นก็หาย
 * คืน true เมื่อเพิ่มกฎใหม่ · false เมื่อมีกฎเดิมอยู่แล้ว (รันซ้ำได้)
 */
function ensureCancelledStrike_(sheet) {
  var formula = '=$' + String.fromCharCode(65 + Q_STATUS) + '2="' + STATUS_CANCELLED + '"';
  var rules = sheet.getConditionalFormatRules();
  for (var i = 0; i < rules.length; i++) {
    var cond = rules[i].getBooleanCondition();
    if (cond && cond.getCriteriaType() === SpreadsheetApp.BooleanCriteria.CUSTOM_FORMULA
        && String(cond.getCriteriaValues()[0]) === formula) {
      return false;
    }
  }
  var range = sheet.getRange(2, 1, Math.max(1, sheet.getMaxRows() - 1), HEADERS[SHEET_QUEUE].length);
  var rule = SpreadsheetApp.newConditionalFormatRule()
    .whenFormulaSatisfied(formula)
    .setStrikethrough(true)
    .setFontColor(CANCELLED_FONT_COLOR)
    .setRanges([range])
    .build();
  rules.push(rule);
  sheet.setConditionalFormatRules(rules);
  return true;
}


// ---------- helpers ----------

function queueSheet_() {
  var sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(SHEET_QUEUE);
  if (!sheet) throw new Error('missing sheet: ' + SHEET_QUEUE);
  return sheet;
}

function dataRows_(sheet) {
  if (!sheet || sheet.getLastRow() < 2) return [];
  return sheet.getRange(2, 1, sheet.getLastRow() - 1, sheet.getLastColumn()).getValues();
}

function pick_(data, keys) {
  for (var i = 0; i < keys.length; i++) {
    var v = str_(data[keys[i]]);
    if (v) return v;
  }
  return '';
}

function str_(v) {
  return v === null || v === undefined ? '' : String(v).trim();
}

/**
 * ตัดความยาว และกันข้อความจากแชตถูกตีความเป็นสูตร (CSV/Spreadsheet formula injection)
 */
function safeCell_(v) {
  var s = str_(v).slice(0, MAX_FIELD_LENGTH);
  if (!s) return s;
  var ch = s.charAt(0);
  if (ch === '=' || ch === '+' || ch === '@' || ch === '\t' || ch === '\r') {
    return "'" + s;
  }
  if (ch === '-' && s.length > 1) {
    return "'" + s;
  }
  return s;
}

function constantTimeEquals_(a, b) {
  if (typeof a !== 'string' || typeof b !== 'string') return false;
  var diff = a.length ^ b.length;
  var len = Math.max(a.length, b.length);
  for (var i = 0; i < len; i++) {
    var ca = i < a.length ? a.charCodeAt(i) : 0;
    var cb = i < b.length ? b.charCodeAt(i) : 0;
    diff |= (ca ^ cb);
  }
  return diff === 0;
}

function formatPrice_(v) {
  var s = str_(v).replace(/,/g, '');
  return /^\d+$/.test(s) ? s.replace(/\B(?=(\d{3})+(?!\d))/g, ',') : str_(v);
}

function text_(s) {
  return ContentService.createTextOutput(s).setMimeType(ContentService.MimeType.TEXT);
}
