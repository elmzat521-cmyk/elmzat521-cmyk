"""Build an offline appointment capacity report with Python and SQLite."""
import csv
import json
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DURATIONS = (30, 45, 60)


def database():
    db = sqlite3.connect(":memory:")
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript((ROOT / "gaps.sql").read_text(encoding="utf-8"))
    return db


def simulate(db, seed=42):
    """Generate two weeks of fictional shifts with a fixed lunch break."""
    rng = random.Random(seed)
    for offset in range(14):
        day = (date(2026, 6, 1) + timedelta(days=offset)).isoformat()
        for site in ("A", "B", "C"):
            for number in range(1, 5):
                provider = site + str(number)
                start = 540 + 30 * (number - 1)
                shift = db.execute("INSERT INTO shifts(site,day,provider,lo,hi) VALUES(?,?,?,?,?)",
                                   (site, day, provider, start, start + 480)).lastrowid
                lunch = start + 240
                events = [(shift, "break", lunch, lunch + 30)]
                for lo, hi in [(start, lunch), (lunch + 30, start + 480)]:
                    while lo < hi:
                        lo += rng.choice([0, 5, 10, 15, 20, 30, 45, 60])
                        length = rng.choice([25, 30, 45, 60, 90])
                        if lo + length > hi:
                            break
                        status = "cancelled" if rng.random() < 0.10 else "confirmed"
                        events.append((shift, status, lo, lo + length))
                        lo += length
                db.executemany("INSERT INTO events VALUES(?,?,?,?)", events)


def clock(minutes):
    return f"{minutes // 60:02}:{minutes % 60:02}"


def analyse(db):
    records = []
    for sid, site, day, provider, lo, hi in db.execute(
            "SELECT * FROM shifts ORDER BY day,site,provider"):
        gaps = []
        for a, b, length in db.execute(
                "SELECT lo,hi,minutes FROM gaps WHERE shift_id=? ORDER BY lo", (sid,)):
            gaps.append([a, b, *[length // d for d in DURATIONS]])
        records.append(dict(site=site, day=day, provider=provider, lo=lo, hi=hi, gaps=gaps))
    return records


def pooled_slots(rows, duration):
    """Counterfactual: ignore fragmentation within a provider shift."""
    return sum(sum(b-a for a, b, *_ in row["gaps"]) // duration for row in rows)


def export(db, directory):
    directory.mkdir(parents=True, exist_ok=True)
    records = analyse(db)
    with (directory / "gaps.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["site", "day", "provider", "start", "end", "minutes",
                         *[f"slots_{d}" for d in DURATIONS]])
        for row in records:
            for a, b, *counts in row["gaps"]:
                writer.writerow([row["site"], row["day"], row["provider"],
                                 clock(a), clock(b), b-a, *counts])
    with (directory / "schedule.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["site", "day", "provider", "kind", "start", "end"])
        for site, day, provider, kind, a, b in db.execute("""
            SELECT site,day,provider,'shift' AS kind,lo,hi FROM shifts
            UNION ALL
            SELECT site,day,provider,kind,e.lo,e.hi FROM shifts s JOIN events e ON s.id=e.shift_id
            ORDER BY day,site,provider,5,4"""):
            writer.writerow([site, day, provider, kind, clock(a), clock(b)])
    payload = json.dumps(dict(durations=DURATIONS, rows=records), separators=(",", ":"))
    template = (ROOT / "report.html").read_text(encoding="utf-8")
    page = template.replace("<!--DATA-->", payload.replace("<", r"\u003c"))
    (directory / "capacity.html").write_text(page, encoding="utf-8")
    return records


def main():
    db = database()
    simulate(db)
    rows = export(db, ROOT / "output")
    gaps = [gap for row in rows for gap in row["gaps"]]
    free = sum(g[1]-g[0] for g in gaps)
    print(f"{len(rows)} shifts | {len(gaps)} gaps | {free:,} free minutes")
    for i, d in enumerate(DURATIONS):
        count = sum(g[2+i] for g in gaps)
        small = sum(b-a for a, b, *_ in gaps if b-a < d)
        print(f"{d} min | {pooled_slots(rows, d)} pooled | {count} feasible | {count*d:,} usable min | {small:,} in short gaps"
              f" | {free-count*d-small:,} leftover min | {count*d/free:.1%} usable")
    print("Open output/capacity.html")


if __name__ == "__main__":
    main()
