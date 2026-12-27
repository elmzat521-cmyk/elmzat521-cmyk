import sqlite3
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from booking import connect, seed, current, preview, confirm, Rejected


class BookingTests(unittest.TestCase):
    def setUp(self):
        self.db = seed(connect())
        self.addCleanup(self.db.close)

    def assert_unchanged(self):
        state = current(self.db, "R1")
        self.assertEqual((state["bundle"], state["start"], state["revision"]),
                         ("North Recording", 600, 1))
        for table in ("outbox", "change_log"):
            self.assertEqual(self.db.execute("SELECT count(*) FROM "+table).fetchone()[0], 0)

    def test_01_exclusive_resources(self):
        for start, name in [(720, "Studio"), (780, "Audio rig"), (840, "Engineer")]:
            self.assertEqual(preview(self.db, "R1", "South", start)["blocked"], ["South "+name])
            with self.assertRaisesRegex(Rejected, name):
                confirm(self.db, "R1", "South", start, 1, "a")
        self.assert_unchanged()

    def test_02_boundaries_and_self(self):
        for site, start in [("South", 660), ("South", 900), ("North", 630)]:
            self.assertFalse(preview(self.db, "R1", site, start)["blocked"])
        self.assertEqual(len(preview(self.db, "R1", "South", 810)["blocked"]), 2)

    def test_03_lost_offer(self):
        self.assertFalse(preview(self.db, "R1", "South", 900)["blocked"])
        self.db.execute("INSERT INTO busy VALUES('South Audio rig',900,930)")
        with self.assertRaisesRegex(Rejected, "Audio rig"):
            confirm(self.db, "R1", "South", 900, 1, "race")
        self.assert_unchanged()

    def test_04_two_writers(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "shared.sqlite"
            seed(connect(path)).close()
            gate = threading.Barrier(2, timeout=5)

            def attempt(start):
                db = connect(path)
                try:
                    version = preview(db, "R1", "South", start)["old"]["revision"]
                    gate.wait()
                    confirm(db, "R1", "South", start, version, str(start), str(start))
                    return "Committed"
                except Rejected as error:
                    return str(error)
                finally:
                    db.close()

            with ThreadPoolExecutor(2) as pool:
                self.assertCountEqual(pool.map(attempt, [900, 960]), ["Committed", "Stale revision"])
            db = connect(path)
            self.assertEqual(current(db, "R1")["revision"], 2)
            self.assertEqual(db.execute("SELECT count(*) FROM outbox").fetchone()[0], 5)
            db.close()

    def test_05_handover(self):
        record = confirm(self.db, "R1", "South", 900, 1, "A")
        self.assertCountEqual(record["pending"], ["Client A","South desk","North desk",
                                                   "North Engineer","South Engineer"])
        self.assertEqual(record["old_start"], 600)
        self.assertEqual(current(self.db, "R1")["start"], 900)
        self.assertEqual(self.db.execute("SELECT count(*) FROM calendar WHERE owner='R1' AND start=600").fetchone()[0], 0)
        self.assertEqual(len(confirm(self.db, "R1", "South", 960, 2, "B")["pending"]), 3)

    def test_06_outbox_failure(self):
        self.db.execute("""CREATE TRIGGER fail BEFORE INSERT ON outbox
            WHEN NEW.recipient='South desk' BEGIN SELECT RAISE(ABORT,'queue down'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "queue down"):
            confirm(self.db, "R1", "South", 900, 1, "A")
        self.assert_unchanged()

    def test_07_retry(self):
        first = confirm(self.db, "R1", "South", 900, 1, "A")
        self.assertEqual(first, confirm(self.db, "R1", "South", 900, 1, "A"))
        with self.assertRaisesRegex(Rejected, "already used"):
            confirm(self.db, "R1", "South", 960, 1, "A")
        self.assertEqual(self.db.execute("SELECT count(*) FROM change_log").fetchone()[0], 1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM outbox").fetchone()[0], 5)

    def test_08_class_duration(self):
        self.assertEqual(preview(self.db, "T1", "South", 870)["blocked"], ["South Projector"])
        self.assertEqual(preview(self.db, "T1", "South", 990)["finish"], 1080)
        with self.assertRaises(Rejected):
            confirm(self.db, "T1", "South", 1020, 1, "A")

    def test_guardrails(self):
        for site, start in [("North", 600), ("East", 840), ("North", 525), ("South", 901)]:
            with self.assertRaises(Rejected):
                confirm(self.db, "R1", site, start, 1, "A")
        self.db.execute("DELETE FROM member WHERE kind='Kit'")
        with self.assertRaisesRegex(Rejected, "Incomplete"):
            confirm(self.db, "R1", "South", 900, 1, "A")
        self.assert_unchanged()

    def test_two_clients_compete_for_same_bundle(self):
        self.db.execute("INSERT INTO booking VALUES('R2','Client C','North Recording',660,1)")
        confirm(self.db, "R1", "South", 900, 1, "A")
        with self.assertRaises(Rejected):
            confirm(self.db, "R2", "South", 930, 1, "B")
        self.assertEqual(current(self.db, "R2")["start"], 660)


if __name__ == "__main__":
    unittest.main()
