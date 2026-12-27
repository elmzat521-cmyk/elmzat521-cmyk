"""One-day rescheduling reference implementation. All times are local minutes."""
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITES = ("North", "South")
SERVICES = {"Recording": (60, "Studio", "Engineer", "Audio rig"),
            "Training": (90, "Classroom", "Trainer", "Projector")}
KINDS = ("Room", "Staff", "Kit")


def connect(path=":memory:"):
    db = sqlite3.connect(path, isolation_level=None, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


def seed(db):
    db.executescript((ROOT / "schema.sql").read_text())
    for service, (duration, *names) in SERVICES.items():
        db.execute("INSERT INTO service VALUES(?,?)", (service, duration))
        for site in SITES:
            bundle = site + " " + service
            db.execute("INSERT INTO bundle VALUES(?,?,?)", (bundle, site, service))
            for kind, name in zip(KINDS, names):
                resource = site + " " + name
                db.execute("INSERT INTO resource VALUES(?,?,?)", (resource, site, kind))
                db.execute("INSERT INTO member VALUES(?,?,?)", (bundle, kind, resource))
    db.executemany("INSERT INTO booking(id,client,bundle,start) VALUES(?,?,?,?)", [
        ("R1", "Client A", "North Recording", 600),
        ("T1", "Client B", "North Training", 600)])
    db.executemany("INSERT INTO busy VALUES(?,?,?)", [
        ("South Studio", 720, 780), ("South Engineer", 840, 900),
        ("South Audio rig", 780, 840), ("North Studio", 810, 900),
        ("North Engineer", 930, 990), ("North Audio rig", 720, 780),
        ("South Classroom", 720, 780), ("South Trainer", 780, 840),
        ("South Projector", 930, 990), ("North Classroom", 840, 900),
        ("North Trainer", 720, 780), ("North Projector", 960, 1020)])
    return db


class Rejected(Exception):
    pass


def current(db, key):
    row = db.execute("""SELECT b.*, u.site,u.service,s.duration FROM booking b
        JOIN bundle u ON u.id=b.bundle JOIN service s ON s.name=u.service
        WHERE b.id=?""", (key,)).fetchone()
    if not row:
        raise Rejected("Unknown booking")
    return dict(row)


def resources(db, bundle):
    team = dict(db.execute("""SELECT m.kind,m.resource FROM member m
        JOIN bundle b ON b.id=m.bundle JOIN resource r ON r.id=m.resource
        WHERE b.id=? AND r.kind=m.kind AND r.site=b.site""", (bundle,)))
    if set(team) != set(KINDS):
        raise Rejected("Incomplete or invalid resource bundle")
    return team


def preview(db, key, site, start):
    old = current(db, key)
    finish = start + old["duration"] if type(start) is int else None
    if finish is None or start % 30 or start < 540 or finish > 1080:
        raise Rejected("Outside booking hours or off grid")
    target = db.execute("SELECT id FROM bundle WHERE site=? AND service=?",
                        (site, old["service"])).fetchone()
    if not target:
        raise Rejected("Unknown destination")
    if (site, start) == (old["site"], old["start"]):
        raise Rejected("No change")
    team = resources(db, target[0])
    busy = {}
    for name in team.values():
        busy[name] = [list(row) for row in db.execute("""
            SELECT start,finish FROM calendar WHERE resource=?
            AND (owner IS NULL OR owner<>?) ORDER BY start""", (name, key))]
    blocked = [name for name, spans in busy.items()
               if any(a < finish and start < b for a, b in spans)]
    return dict(old=old, target=target[0], start=start, finish=finish,
                team=team, busy=busy, blocked=blocked)


def confirm(db, key, site, start, revision, request, actor="Desk A"):
    """Serialise writers and re-read both the booking and resource calendars."""
    if not isinstance(request, str) or not request.strip():
        raise Rejected("Missing request ID")
    db.execute("BEGIN IMMEDIATE")
    try:
        prior = db.execute("""SELECT l.*,u.site FROM change_log l
            JOIN bundle u ON u.id=l.new_bundle WHERE request=?""", (request,)).fetchone()
        if prior:
            if (prior["booking"], prior["site"], prior["new_start"], prior["revision"], prior["actor"]) != (
                    key, site, start, revision + 1, actor):
                raise Rejected("Request ID already used")
        else:
            if current(db, key)["revision"] != revision:
                raise Rejected("Stale revision")
            plan = preview(db, key, site, start)
            if plan["blocked"]:
                raise Rejected("Unavailable — " + ", ".join(plan["blocked"]))
            old = plan["old"]
            recipients = {old["client"], old["site"]+" desk", site+" desk",
                          resources(db, old["bundle"])["Staff"], plan["team"]["Staff"]}
            db.execute("UPDATE booking SET bundle=?,start=?,revision=revision+1 WHERE id=?",
                       (plan["target"], start, key))
            db.execute("INSERT INTO change_log VALUES(?,?,?,?,?,?,?,?)",
                       (request, key, old["bundle"], old["start"], plan["target"],
                        start, revision + 1, actor))
            db.executemany("INSERT INTO outbox(request,recipient) VALUES(?,?)",
                           [(request, person) for person in sorted(recipients)])
        receipt = dict(db.execute("SELECT * FROM change_log WHERE request=?", (request,)).fetchone())
        receipt["pending"] = [row[0] for row in db.execute(
            "SELECT recipient FROM outbox WHERE request=? ORDER BY recipient", (request,))]
        db.commit()
        return receipt
    except Exception:
        db.rollback()
        raise


if __name__ == "__main__":
    db = seed(connect())
    print("13:00 blockers", preview(db, "R1", "South", 780)["blocked"])
    print("15:00 receipt", confirm(db, "R1", "South", 900, 1, "demo-1"))
