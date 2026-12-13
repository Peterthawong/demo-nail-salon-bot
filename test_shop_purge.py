import logging
import os
import sqlite3
import sys
import tempfile
import types
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

# config.py calls load_dotenv() on import: stub it so this test never reads .env
_dotenv = types.ModuleType("dotenv")
_dotenv.load_dotenv = lambda *args, **kwargs: False
sys.modules["dotenv"] = _dotenv

fd, path = tempfile.mkstemp(suffix=".db")
os.close(fd)
os.environ["BOOKING_DB_PATH"] = path
os.environ["ADMIN_API_KEY"] = "test-admin-key"
os.environ["SHOPB_ADMIN_API_KEY"] = "test-shopb-key"

import db
import main
from fastapi.testclient import TestClient

assert str(db.DB_PATH) == str(db.Path(path)), db.DB_PATH
db.init_db()

RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append(bool(ok))
    line = ("PASS  " if ok else "FAIL  ") + label
    if not ok:
        line += "   <- " + repr(detail)[:200]
    print(line)


class Capture(logging.Handler):
    def __init__(self):
        super().__init__()
        self.lines = []

    def emit(self, record):
        self.lines.append(record.getMessage())


LOG = Capture()
logging.getLogger().addHandler(LOG)
logging.getLogger().setLevel(logging.INFO)

TABLES = ("bookings", "kv_state", "processed_events", "appointment_commits", "services")
NAMESPACES = (
    "chat_history",
    "pending_booking",
    "pending_cancel",
    "slot_blocked",
    "customer_profile",
    "appointment_stream",
)
DAY = (datetime.now(timezone.utc).date() + timedelta(days=20)).isoformat()


def name_of(shop):
    return "Zed-%s-end" % shop


def phone_of(shop):
    return "08%08d" % (sum(ord(c) * (i + 1) for i, c in enumerate(shop)))


def user_of(shop, n):
    return "Ufake-%s-%d" % (shop, n)


def seed(shop, ledger=True):
    """2 users: 2 bookings (1 cancelled), all 6 namespaces, 2 ledger streams of 4 commits."""
    for n, at in ((1, "09:00"), (2, "11:00")):
        booking = {
            "customer_name": name_of(shop),
            "phone": phone_of(shop),
            "service_name": "cleaning",
            "booking_date": DAY,
            "booking_time": at,
            "note": "-",
        }
        uid, state = db.claim_booking(shop, user_of(shop, n), booking)
        assert state == "new", state
        if n == 1:
            db.cancel_booking_by_uid(shop, user_of(shop, n), uid)
        db.claim_webhook_event(shop, "evt-%s-%d" % (shop, n))
        for namespace in NAMESPACES[:-1]:
            db.SqliteDict(namespace)[(shop, user_of(shop, n))] = {"name": name_of(shop)}
        if not ledger:
            continue
        stream = db.stream_id_for(shop, user_of(shop, n))
        for step, action in enumerate(("CREATE", "RESCHEDULE", "RESCHEDULE", "CANCEL")):
            db.append_commit(
                stream,
                actor_type="ai",
                actor_id=user_of(shop, n),
                action=action,
                new_state={"customer_name": name_of(shop), "phone": phone_of(shop), "step": step},
            )
    with db._connect() as conn:
        conn.execute("INSERT OR IGNORE INTO services VALUES (?, 'cleaning', 60)", (shop,))


def expected(ledger=True):
    kv = {namespace: 2 for namespace in NAMESPACES[:-1]}
    if ledger:
        kv["appointment_stream"] = 2
    return {
        "bookings": 2,
        "kv_state": kv,
        "processed_events": 2,
        "appointment_commits": 8 if ledger else 0,
    }


def dump():
    conn = sqlite3.connect(path)
    try:
        return {t: sorted(map(repr, conn.execute("SELECT * FROM " + t).fetchall())) for t in TABLES}
    finally:
        conn.close()


def without(snapshot, shop):
    """The dump minus one shop's rows, matched by the fake values that carry the shop name."""
    marks = ("'%s'," % shop, "'%s|" % shop, name_of(shop), "Ufake-%s-" % shop)
    return {
        table: rows if table == "services" else [r for r in rows if not any(m in r for m in marks)]
        for table, rows in snapshot.items()
    }


def triggers_block():
    conn = sqlite3.connect(path)
    try:
        for sql in ("UPDATE appointment_commits SET actor_id = 'x'", "DELETE FROM appointment_commits"):
            try:
                conn.execute(sql)
                return False
            except sqlite3.DatabaseError as exc:
                if "append-only" not in str(exc):
                    return False
        return True
    finally:
        conn.rollback()
        conn.close()


def file_has(text):
    blob = b""
    for suffix in ("", "-wal"):
        if os.path.exists(path + suffix):
            with open(path + suffix, "rb") as handle:
                blob += handle.read()
    return text.encode("utf-8") in blob


class Spy:
    """Connection wrapper: records SQL and raises when a statement starts with fail_on."""

    def __init__(self, conn, seen, fail_on):
        self.conn, self.seen, self.fail_on = conn, seen, fail_on

    def execute(self, sql, *args):
        self.seen.append(sql)
        if self.fail_on and sql.startswith(self.fail_on):
            raise sqlite3.OperationalError("injected")
        return self.conn.execute(sql, *args)


@contextmanager
def spy(fail_on=""):
    seen = []
    real = db._connect

    @contextmanager
    def wrapped(write_lock=False):
        with real(write_lock) as conn:
            yield Spy(conn, seen, fail_on)

    db._connect = wrapped
    try:
        yield seen
    finally:
        db._connect = real


for shop_name in ("shopa", "shopab", "shopb", "shop_a", "shopxa"):
    seed(shop_name)
seed("noledger", ledger=False)

# --- dry run -----------------------------------------------------------------
before = dump()
LOG.lines.clear()
result = db.purge_shop("shopa")
check("dry run is the default and counts every table", result == expected(), result)
check("dry run changes nothing", dump() == before)
check("dry run: one log line", len(LOG.lines) == 1 and "dry_run=True" in LOG.lines[0], LOG.lines)

# --- bad shop_id: rejected before the database is opened ---------------------
for bad in ("", None, "shopa|", "shop%", "shopa ", "shopa\n", "a" * 65):
    with spy() as seen:
        try:
            db.purge_shop(bad, dry_run=False)
            raised = False
        except ValueError:
            raised = True
    check("bad shop_id %r raises before any SQL" % (bad if bad is None else bad[:12]), raised and not seen, seen)

# --- an error inside the transaction deletes nothing -------------------------
for stage in (
    "DELETE FROM appointment_commits",
    "CREATE TRIGGER",
    "DELETE FROM processed_events",
):
    with spy(fail_on=stage):
        try:
            db.purge_shop("shopa", dry_run=False)
            raised = False
        except sqlite3.OperationalError:
            raised = True
    check("error at '%s': raised and nothing deleted" % stage, raised and dump() == before)
    check("error at '%s': triggers still block" % stage, triggers_block())

# --- real purge --------------------------------------------------------------
check("fake name is in the file before the purge", file_has(name_of("shopa") + '"'))
LOG.lines.clear()
result = db.purge_shop("shopa", dry_run=False)
after = dump()
check("purge returns the deleted counts", result == dict(expected(), vacuum="ok"), result)
check(
    "purge leaves 0 shopa rows in every table",
    db.purge_shop("shopa") == {"bookings": 0, "kv_state": {}, "processed_events": 0, "appointment_commits": 0},
)
check("purge: every other shop is identical, services kept", after == without(before, "shopa"))
check("purge: shopab untouched", db.purge_shop("shopab") == expected())
check("purge: no shopa value left in the file", not file_has(name_of("shopa")) and not file_has(user_of("shopa", 1)))
check("purge: other shop still in the file", file_has(name_of("shopb")))
check("purge: append-only triggers block again", triggers_block())
purge_lines = [line for line in LOG.lines if line.startswith("purge shop=shopa dry_run=False")]
check(
    "purge: one log line with counts, triggers and vacuum",
    len(purge_lines) == 1
    and "appointment_commits=8" in purge_lines[0]
    and "triggers_dropped=True" in purge_lines[0]
    and "vacuum=ok" in purge_lines[0],
    purge_lines,
)
check(
    "log has no name, phone or userId",
    not any(v in line for line in LOG.lines for v in ("Zed-", "Ufake-", phone_of("shopa"))),
)

# the other shops' ledger still works after VACUUM (it orders by rowid)
conn = sqlite3.connect(path)
broken = conn.execute(
    "SELECT COUNT(*) FROM appointment_commits c JOIN appointment_commits p"
    " ON c.parent_commit_id = p.commit_id WHERE p.rowid >= c.rowid"
).fetchone()[0]
conn.close()
stream_b = db.stream_id_for("shopb", user_of("shopb", 1))
check("after VACUUM parents still come before children", broken == 0, broken)
check("after VACUUM latest_commit is the last step", db.latest_commit(stream_b)["action"] == "CANCEL")

LOG.lines.clear()
result = db.purge_shop("shopa", dry_run=False)
check("purge of an empty shop: no vacuum", "vacuum" not in result and "vacuum=skipped" in LOG.lines[-1], result)

# --- '_' is a normal character, not a wildcard -------------------------------
before = dump()
result = db.purge_shop("shop_a", dry_run=False)
check("shop_a is purged", result["bookings"] == 2 and result["appointment_commits"] == 8, result)
check("shop_a purge leaves shopxa untouched", dump() == without(before, "shop_a"))
check("shopxa still has all its rows", db.purge_shop("shopxa") == expected())

# --- no ledger rows: triggers are not touched --------------------------------
LOG.lines.clear()
with spy() as seen:
    result = db.purge_shop("noledger", dry_run=False)
check("no ledger: rows deleted", result == dict(expected(ledger=False), vacuum="ok"), result)
check("no ledger: no DROP or CREATE TRIGGER", not any("TRIGGER" in sql for sql in seen), seen)
check("no ledger: log says triggers_dropped=False", "triggers_dropped=False" in LOG.lines[-1], LOG.lines)

# --- stored case does not matter ---------------------------------------------
conn = sqlite3.connect(path)
conn.execute("INSERT INTO processed_events VALUES ('ShopM', 'evt-m', 'x')")
conn.execute("INSERT INTO kv_state VALUES ('chat_history', 'ShopM|Ufake', '[]', 'x')")
conn.commit()
conn.close()
result = db.purge_shop("SHOPM", dry_run=False)
check(
    "mixed-case rows are matched",
    result["processed_events"] == 1 and result["kv_state"] == {"chat_history": 1},
    result,
)

# --- VACUUM fails: the delete stays -------------------------------------------
seed("shopv")
reader = sqlite3.connect(path, isolation_level=None)
reader.execute("BEGIN")
reader.execute("SELECT COUNT(*) FROM bookings").fetchone()
db._VACUUM_TIMEOUT_SEC = 0.2
LOG.lines.clear()
result = db.purge_shop("shopv", dry_run=False)
reader.close()
db._VACUUM_TIMEOUT_SEC = 10.0
check("vacuum blocked by a reader is reported as failed", result.get("vacuum") == "failed", result)
check("vacuum failed: rows stay deleted", db.purge_shop("shopv")["bookings"] == 0)
check("vacuum failed: log says so", any("vacuum=failed" in line for line in LOG.lines), LOG.lines)

# --- endpoint ----------------------------------------------------------------
client = TestClient(main.app)
KEY = {"X-Admin-Key": "test-admin-key"}


def post(shop, query="", headers=KEY):
    return client.post("/admin/%s/purge%s" % (shop, query), headers=headers)


before = dump()
check("endpoint: no key = 401", post("shopb", "?confirm=shopb", {}).status_code == 401)
check("endpoint: wrong key = 401", post("shopb", "?confirm=shopb", {"X-Admin-Key": "no"}).status_code == 401)
check(
    "endpoint: a shop key does not open another shop",
    post("shopab", "?confirm=shopab", {"X-Admin-Key": "test-shopb-key"}).status_code == 401,
)
saved = main.ADMIN_API_KEY
main.ADMIN_API_KEY = ""
check("endpoint: no admin key configured = 403", post("shopab", "?confirm=shopab", {}).status_code == 403)
main.ADMIN_API_KEY = saved
for query in ("?confirm=shopa", "?confirm=SHOPB", "?confirm=", "?confirm=yes"):
    check("endpoint: %s = 400" % query, post("shopb", query).status_code == 400)
check("endpoint: invalid shop_id = 400", post("shop%7C").status_code == 400)
reply = post("shopb")
check(
    "endpoint: no confirm = dry run",
    reply.status_code == 200 and reply.json() == {"shop_id": "shopb", "dry_run": True, "counts": expected()},
    reply.text,
)
check("endpoint: nothing deleted so far", dump() == before)

with spy(fail_on="DELETE FROM bookings"):
    reply = post("shopb", "?confirm=shopb")
check("endpoint: database error = 500, nothing deleted", reply.status_code == 500 and dump() == before, reply.text)

reply = post("shopb", "?confirm=shopb", {"X-Admin-Key": "test-shopb-key"})
check(
    "endpoint: confirm with the shop's own key deletes",
    reply.status_code == 200
    and reply.json() == {"shop_id": "shopb", "dry_run": False, "vacuum": "ok", "counts": expected()},
    reply.text,
)
check("endpoint: only shopb removed", dump() == without(before, "shopb"))
check("endpoint: triggers block again", triggers_block())

for suffix in ("", "-wal", "-shm"):
    if os.path.exists(path + suffix):
        os.unlink(path + suffix)

failed = RESULTS.count(False)
print("")
print("TOTAL: %d checks, %d failed" % (len(RESULTS), failed))
raise SystemExit(1 if failed else 0)
