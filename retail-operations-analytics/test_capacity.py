import csv
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from capacity import DURATIONS, analyse, clock, database, export, pooled_slots, simulate


class CapacityTests(unittest.TestCase):
    def setUp(self):
        self.db = database()
        self.addCleanup(self.db.close)

    def shift(self, minutes, events=(), provider="A1", day="2026-06-01"):
        sid = self.db.execute("INSERT INTO shifts VALUES(NULL,'A',?,?,0,?)",
                              (day, provider, minutes)).lastrowid
        self.db.executemany("INSERT INTO events VALUES(?,?,?,?)", [(sid, *e) for e in events])
        return sid

    def test_fragmentation(self):
        self.shift(120, [("confirmed", 20, 50), ("break", 70, 100)])
        self.shift(60, provider="A2")
        a, b = analyse(self.db)
        self.assertEqual([g[3] for g in a["gaps"]], [0, 0, 0])
        self.assertEqual(b["gaps"], [[0, 60, 2, 1, 1]])

    def test_nested_touching_and_overlapping_blocks(self):
        self.shift(180, [("confirmed", 0, 100), ("confirmed", 25, 35),
                         ("confirmed", 75, 115), ("break", 115, 135)])
        self.assertEqual(analyse(self.db)[0]["gaps"], [[135, 180, 1, 1, 0]])

    def test_cancellation_does_not_release_another_booking(self):
        self.shift(90, [("cancelled", 0, 90), ("confirmed", 30, 60)])
        self.assertEqual([g[:2] for g in analyse(self.db)[0]["gaps"]], [[0, 30], [60, 90]])

    def test_fully_blocked_and_separate_days(self):
        self.shift(90, [("confirmed", 0, 90)])
        self.shift(90, day="2026-06-02")
        self.assertEqual([r["gaps"] for r in analyse(self.db)], [[], [[0, 90, 3, 2, 1]]])

    def test_invalid_input(self):
        self.shift(60)
        for event in [(1, "busy", 0, 30), (1, "break", 0, 61), (1, "break", 2, 2),
                      (2, "break", 10, 20), (1, "confirmed", 5.5, 35)]:
            with self.subTest(event=event), self.assertRaises(sqlite3.IntegrityError):
                self.db.execute("INSERT INTO events VALUES(?,?,?,?)", event)

    def test_every_minute_against_independent_calendar(self):
        simulate(self.db)
        rows = analyse(self.db)
        self.assertEqual(len(rows), 168)
        self.assertEqual(pooled_slots(rows, 45), 743)
        for row in rows:
            busy = set()
            for a, b in self.db.execute("""
                SELECT e.lo,e.hi FROM events e JOIN shifts s ON e.shift_id=s.id
                WHERE provider=? AND day=? AND kind!='cancelled'""", (row["provider"], row["day"])):
                busy.update(range(a, b))
            free = set(range(row["lo"], row["hi"])) - busy
            self.assertEqual(free, {m for a,b,*_ in row["gaps"] for m in range(a, b)})
            for i, d in enumerate(DURATIONS):
                run = count = 0
                for m in range(row["lo"], row["hi"]):
                    run = run + 1 if m in free else 0
                    if run == d:
                        count += 1
                        run = 0
                self.assertEqual(count, sum(g[2+i] for g in row["gaps"]))
                remainder = sum((b-a) % d for a,b,*_ in row["gaps"])
                self.assertEqual(len(busy)+count*d+remainder, row["hi"]-row["lo"])

    def test_reproducible_exports_and_ledger(self):
        simulate(self.db)
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp)/"a", Path(tmp)/"b"
            export(self.db, a)
            other = database()
            self.addCleanup(other.close)
            simulate(other)
            export(other, b)
            for name in ("schedule.csv", "gaps.csv", "capacity.html"):
                self.assertEqual((a/name).read_bytes(), (b/name).read_bytes())
            page = (a/"capacity.html").read_text(encoding="utf-8")
            payload = json.loads(page.split('id="data">')[1].split("</script>")[0])
            with (a/"gaps.csv").open(newline="") as f:
                actual = list(csv.reader(f))[1:]
            expected = [[r["site"],r["day"],r["provider"],clock(lo),clock(hi),str(hi-lo),
                         *map(str, counts)] for r in payload["rows"] for lo,hi,*counts in r["gaps"]]
            self.assertEqual(actual, expected)
            self.assertEqual([sum(int(x[i]) for x in actual) for i in (6,7,8)], [877,461,273])


if __name__ == "__main__":
    unittest.main()
