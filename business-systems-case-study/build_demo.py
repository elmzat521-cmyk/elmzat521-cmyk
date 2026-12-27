"""Generate deterministic, offline replays from independent SQLite transactions."""
import json
from booking import ROOT, SITES, seed, connect, current, preview, confirm, Rejected


def run(key, site, start, race):
    db = seed(connect())
    try:
        p = preview(db, key, site, start)
        if race:
            assert not p["blocked"]
            db.execute("INSERT INTO busy VALUES(?,?,?)", (p["team"]["Kit"], start, start+30))
        try:
            receipt = confirm(db, key, site, start, 1, "move-"+key)
            result = {"pending": receipt["pending"]}
        except Rejected as error:
            result = {"reason": str(error)}
        saved = current(db, key)
        result.update(start=saved["start"], site=saved["site"], revision=saved["revision"])
        assert ("pending" in result) == (not race and not p["blocked"])
        if "reason" in result:
            assert saved == p["old"]
            assert not db.execute("SELECT 1 FROM outbox").fetchone()
        return p, result
    finally:
        db.close()


def generate():
    data = []
    for key, duration in (("R1", 60), ("T1", 90)):
        for site in SITES:
            for start in range(720, 1081-duration, 30):
                p, normal = run(key, site, start, False)
                p["site"] = site
                p["normal"] = normal
                if not p["blocked"]:
                    p["race"] = run(key, site, start, True)[1]
                data.append(p)
    return data


if __name__ == "__main__":
    rows = generate()
    raw = json.dumps(rows, separators=(",", ":")).replace("<", chr(92)+"u003c")
    html = (ROOT / "template.html").read_text().replace("/*SCENARIOS*/", raw)
    (ROOT / "demo.html").write_text(html, encoding="utf-8")
    print(len(rows), "offers,", sum("race" in r for r in rows), "additional lost-offer simulations")
