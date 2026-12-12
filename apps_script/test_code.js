// เทสต์ Code.gs ด้วย Google services จำลอง — รัน: node apps_script/test_code.js
// ไม่เรียก Google จริง · ตรวจตามสัญญา HANDOFF §28 และรูปแบบ payload ของ sheets_service.py
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');

let failed = 0, total = 0;
function check(name, cond) {
  total++;
  if (!cond) failed++;
  console.log(`${cond ? 'PASS' : 'FAIL'} ${name}`);
}

// ---------- mocks ----------
function makeSheet(rows) {
  const s = {
    rows: rows.map(r => r.slice()),
    formats: [],
    frozen: 0,
    cfRules: [],
    getConditionalFormatRules() { return this.cfRules.slice(); },
    setConditionalFormatRules(r) { this.cfRules = r.slice(); },
    getLastRow() { return this.rows.length; },
    getLastColumn() { return this.rows.reduce((m, r) => Math.max(m, r.length), 0); },
    getMaxRows() { return 1000; },
    setFrozenRows(n) { this.frozen = n; },
    getRange(row, col, numRows = 1, numCols = 1) {
      const sheet = this;
      return {
        dims: { row, col, numRows, numCols },
        getValues() {
          const out = [];
          for (let i = 0; i < numRows; i++) {
            const r = sheet.rows[row - 1 + i] || [];
            const line = [];
            for (let j = 0; j < numCols; j++) line.push(r[col - 1 + j] === undefined ? '' : r[col - 1 + j]);
            out.push(line);
          }
          return out;
        },
        setValues(vals) {
          vals.forEach((v, i) => {
            while (sheet.rows.length < row + i) sheet.rows.push([]);
            v.forEach((cell, j) => { sheet.rows[row - 1 + i][col - 1 + j] = cell; });
          });
          return this;
        },
        setValue(v) { return this.setValues([[v]]); },
        setNumberFormat(f) { sheet.formats.push({ row, col, numRows, numCols, f }); return this; },
      };
    },
  };
  return s;
}

function makeContext({ secret = '', sheets = {} } = {}) {
  const book = { ...sheets };
  const ctx = {
    console: { error() {}, log() {} },
    SpreadsheetApp: {
      BooleanCriteria: { CUSTOM_FORMULA: 'CUSTOM_FORMULA' },
      newConditionalFormatRule() {
        const r = { formula: '', strike: false, color: '', ranges: [] };
        const b = {
          whenFormulaSatisfied(f) { r.formula = f; return b; },
          setStrikethrough(v) { r.strike = v; return b; },
          setFontColor(c) { r.color = c; return b; },
          setRanges(rs) { r.ranges = rs; return b; },
          build() {
            return { ...r, getBooleanCondition: () => ({ getCriteriaType: () => 'CUSTOM_FORMULA', getCriteriaValues: () => [r.formula] }) };
          },
        };
        return b;
      },
      getActiveSpreadsheet() {
        return {
          getSheetByName: n => book[n] || null,
          insertSheet: n => (book[n] = makeSheet([])),
        };
      },
    },
    PropertiesService: { getScriptProperties: () => ({ getProperty: k => (k === 'APPS_SCRIPT_SECRET' ? secret : null) }) },
    LockService: { getScriptLock: () => ({ waitLock() {}, releaseLock() { ctx.__released = (ctx.__released || 0) + 1; } }) },
    ContentService: {
      MimeType: { TEXT: 'text/plain' },
      createTextOutput: s => ({ body: s, mime: null, setMimeType(m) { this.mime = m; return this; } }),
    },
    Utilities: { formatDate: () => '2026-12-09 10:00:00' },
    __book: book,
  };
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(path.join(__dirname, 'Code.gs'), 'utf8'), ctx);
  return ctx;
}

const csv = f => fs.readFileSync(path.join(__dirname, '..', 'demo-data', f), 'utf8')
  .replace(/^﻿/, '').trim().split(/\r?\n/).map(parseCsvLine);
function parseCsvLine(line) {
  const out = []; let cur = '', q = false;
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (q) { if (c === '"' && line[i + 1] === '"') { cur += '"'; i++; } else if (c === '"') q = false; else cur += c; }
    else if (c === '"') q = true; else if (c === ',') { out.push(cur); cur = ''; } else cur += c;
  }
  out.push(cur); return out;
}

function demoBook() {
  return {
    'ข้อมูลร้าน': makeSheet(csv('shop_info.csv')),
    'บริการ': makeSheet(csv('services.csv').map((r, i) => (i ? [r[0], Number(r[1]), Number(r[2]), r[3]] : r))),
    'FAQ': makeSheet(csv('faq.csv')),
    'คิว': makeSheet([['เวลาบันทึก', 'ชื่อลูกค้า', 'เบอร์โทร', 'บริการ', 'วันที่', 'เวลา', 'หมายเหตุ', 'สถานะ', 'booking_uid', 'user_id']]),
  };
}

// payload เหมือน sheets_service.save_booking_to_sheets ทุกฟิลด์
function bookingPayload(extra = {}) {
  return {
    shop_id: 'default', shop_name: 'Nailly Studio',
    customer_name: 'สมหญิง ทดสอบ', patient_name: 'สมหญิง ทดสอบ',
    phone: '0812345678', service: 'ทาสีเจลมือ (สีพื้น)', service_name: 'ทาสีเจลมือ (สีพื้น)',
    date: '2026-12-10', booking_date: '2026-12-10', time: '14:00', preferred_time: '14:00',
    note: '-', user_id: 'Utest0001', booking_uid: 'uid-aaa', ...extra,
  };
}
const post = (ctx, obj) => ctx.doPost({ postData: { contents: typeof obj === 'string' ? obj : JSON.stringify(obj) } }).body;

// ---------- GET ----------
{
  const ctx = makeContext({ sheets: demoBook() });
  const out = ctx.doGet({ parameter: { shop_id: 'default' } });
  const expected = fs.readFileSync(path.join(__dirname, '..', 'demo-data', 'nailly_knowledge.txt'), 'utf8').replace(/^﻿/, '').trim();
  check('G1 GET returns text/plain', out.mime === 'text/plain');
  check('G2 GET knowledge equals demo-data/nailly_knowledge.txt', out.body.trim() === expected);
  if (out.body.trim() !== expected) {
    const a = out.body.trim().split('\n'), b = expected.split('\n');
    for (let i = 0; i < Math.max(a.length, b.length); i++) if (a[i] !== b[i]) { console.log(`   line ${i + 1}\n   got: ${a[i]}\n   exp: ${b[i]}`); break; }
  }
  check('G3 price 1290 shown as 1,290', out.body.includes('1,290 บาท'));
  check('G4 does not start with { (bot treats as plain text)', !/^[{[]/.test(out.body.trim()));
  const empty = makeContext({ sheets: {} }).doGet({});
  check('G5 GET with no tabs returns text without throwing', typeof empty.body === 'string');
}

// ---------- POST create ----------
{
  const ctx = makeContext({ secret: 's3cret', sheets: demoBook() });
  const q = ctx.__book['คิว'];
  check('C1 create returns SUCCESS', post(ctx, bookingPayload({ secret: 's3cret' })) === 'SUCCESS');
  const row = q.rows[1];
  check('C2 one row added', q.rows.length === 2);
  check('C3 columns mapped', row[1] === 'สมหญิง ทดสอบ' && row[2] === '0812345678' && row[3] === 'ทาสีเจลมือ (สีพื้น)'
    && row[4] === '2026-12-10' && row[5] === '14:00' && row[7] === 'จองแล้ว' && row[8] === 'uid-aaa' && row[9] === 'Utest0001');
  check('C4 row formatted as plain text before write', q.formats.some(f => f.row === 2 && f.f === '@'));
  check('C5 same uid again → SUCCESS, no new row', post(ctx, bookingPayload({ secret: 's3cret' })) === 'SUCCESS' && q.rows.length === 2);
  check('C6 different uid → second row', post(ctx, bookingPayload({ secret: 's3cret', booking_uid: 'uid-bbb' })) === 'SUCCESS' && q.rows.length === 3);
  check('C7 action "create" explicit works', post(ctx, bookingPayload({ secret: 's3cret', booking_uid: 'uid-ccc', action: 'create' })) === 'SUCCESS' && q.rows.length === 4);
  post(ctx, bookingPayload({ secret: 's3cret', booking_uid: 'uid-ddd', note: '=HYPERLINK("http://x")', customer_name: '+66 test', service_name: '-cmd' }));
  const inj = q.rows[q.rows.length - 1];
  check('C8 formula text (=, +, -...) is escaped', inj[6].startsWith("'=") && inj[1].startsWith("'+") && inj[3].startsWith("'-"));
  check('C8b bare dash note kept as -', q.rows[1][6] === '-');
  post(ctx, bookingPayload({ secret: 's3cret', booking_uid: 'uid-eee', note: 'x'.repeat(1000) }));
  check('C9 long field truncated to 300', q.rows[q.rows.length - 1][6].length === 300);
  check('C10 lock released after every POST', ctx.__released === 6);
}

// ---------- POST cancel & re-book ----------
{
  const ctx = makeContext({ secret: 's3cret', sheets: demoBook() });
  const q = ctx.__book['คิว'];
  post(ctx, bookingPayload({ secret: 's3cret' }));
  post(ctx, bookingPayload({ secret: 's3cret', booking_uid: 'uid-bbb' }));
  check('X1 cancel existing → SUCCESS', post(ctx, bookingPayload({ secret: 's3cret', action: 'cancel' })) === 'SUCCESS');
  check('X2 status changed only on matching row', q.rows[1][7] === 'ยกเลิกแล้ว' && q.rows[2][7] === 'จองแล้ว');
  check('X3 cancel adds no new row', q.rows.length === 3);
  check('X4 cancel again → SUCCESS (idempotent)', post(ctx, bookingPayload({ secret: 's3cret', action: 'cancel' })) === 'SUCCESS');
  check('X5 unknown uid → NOT_FOUND', post(ctx, bookingPayload({ secret: 's3cret', action: 'cancel', booking_uid: 'nope' })) === 'NOT_FOUND');
  check('X6 no uid → NOT_FOUND', post(ctx, bookingPayload({ secret: 's3cret', action: 'cancel', booking_uid: '' })) === 'NOT_FOUND');
  check('X7 action CANCEL (case) works', post(ctx, bookingPayload({ secret: 's3cret', action: 'CANCEL', booking_uid: 'uid-bbb' })) === 'SUCCESS' && q.rows[2][7] === 'ยกเลิกแล้ว');
  check('X8 re-book cancelled uid reactivates row', post(ctx, bookingPayload({ secret: 's3cret', booking_uid: 'uid-aaa' })) === 'SUCCESS' && q.rows.length === 3 && q.rows[1][7] === 'จองแล้ว');
}

// ---------- secret / errors ----------
{
  const unsetCtx = makeContext({ secret: '', sheets: demoBook() });
  check('S0 unset script secret fails closed -> UNAUTHORIZED', post(unsetCtx, bookingPayload()) === 'UNAUTHORIZED');
  const ctx = makeContext({ secret: 's3cret', sheets: demoBook() });
  const q = ctx.__book['คิว'];
  check('S1 missing secret → UNAUTHORIZED', post(ctx, bookingPayload()) === 'UNAUTHORIZED' && q.rows.length === 1);
  check('S2 wrong secret → UNAUTHORIZED', post(ctx, bookingPayload({ secret: 'bad' })) === 'UNAUTHORIZED');
  check('S3 right secret → SUCCESS', post(ctx, bookingPayload({ secret: 's3cret' })) === 'SUCCESS' && q.rows.length === 2);
  check('S4 secret not written to sheet', !JSON.stringify(q.rows).includes('s3cret'));
  check('E1 invalid JSON → ERROR', post(ctx, '{not json') === 'ERROR');
  check('E2 unknown action → ERROR', post(ctx, bookingPayload({ secret: 's3cret', action: 'book' })) === 'ERROR');
  const noQueue = makeContext({ secret: 's3cret', sheets: {} });
  check('E3 missing คิว tab → ERROR (not SUCCESS)', post(noQueue, bookingPayload({ secret: 's3cret' })) === 'ERROR');
}

// ---------- setupSheets ----------
{
  const ctx = makeContext({ sheets: {} });
  ctx.setupSheets();
  const b = ctx.__book;
  check('U1 setup creates 4 tabs', ['ข้อมูลร้าน', 'บริการ', 'FAQ', 'คิว'].every(n => b[n]));
  check('U2 queue headers written', b['คิว'].rows[0][1] === 'ชื่อลูกค้า' && b['คิว'].rows[0][8] === 'booking_uid');
  const before = makeSheet([['หัวข้อ', 'ข้อมูล'], ['ชื่อร้าน', 'X']]);
  const ctx2 = makeContext({ sheets: { 'ข้อมูลร้าน': before } });
  ctx2.setupSheets();
  check('U3 setup does not overwrite existing data', before.rows.length === 2 && before.rows[1][1] === 'X');
  const rules = b['คิว'].cfRules;
  check('U4 setup adds strike rule for cancelled rows', rules.length === 1 && rules[0].formula === '=$H2="ยกเลิกแล้ว"'
    && rules[0].strike === true);
  const d = rules.length === 1 && rules[0].ranges[0] && rules[0].ranges[0].dims;
  check('U5 strike rule covers columns A-J from row 2 to the last row',
    !!d && d.row === 2 && d.col === 1 && d.numCols === 10 && d.numRows === 999);
  ctx.setupSheets();
  check('U6 running setup again adds no duplicate rule', b['คิว'].cfRules.length === 1);
}

console.log(`TOTAL: ${total} checks, ${failed} failed`);
process.exit(failed ? 1 : 0);
