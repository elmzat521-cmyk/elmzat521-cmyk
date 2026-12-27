"""Run the local review desk or build its self-contained case replay."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from workflow import ROOT, CASES, examples, triage

ADDRESS = "127.0.0.1:8765"


def page(live=False):
    data = json.dumps({"live": live, "cases": examples()}).replace("<", "\\u003c")
    return (ROOT / "desk.html").read_text(encoding="utf-8").replace("/*DATA*/", data)


class Desk(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def respond(self, status, data, mime="application/json"):
        body = data.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") != ADDRESS or self.path != "/":
            return self.respond(404, "{}")
        self.respond(200, page(True), "text/html")

    def do_POST(self):
        if (self.path != "/triage" or self.headers.get("Host") != ADDRESS
                or self.headers.get("Origin") != "http://" + ADDRESS
                or self.headers.get_content_type() != "application/json"):
            return self.respond(403, "{}")
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 24576:
                raise ValueError
            payload = json.loads(self.rfile.read(size))
            result = triage(payload["message"], payload["engine"])
        except (ValueError, KeyError, TypeError, RecursionError):
            return self.respond(400, "{}")
        self.respond(200, json.dumps(result))


def evaluate(engine):
    rows = examples(engine)
    for row, expected in zip(rows, CASES):
        print(row["title"], row["issue"], row["route"], ", ".join(row["flags"]), sep=" | ")
    for field in ("issue", "route"):
        score = sum(row[field] == c[field] for row, c in zip(rows, CASES))
        print(f"{engine} {field} matches {score}/{len(rows)}")
    failures = sum("Extraction unavailable or invalid" in row["flags"] for row in rows)
    print(f"Extraction failures {failures}/{len(rows)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--export", action="store_true")
    modes.add_argument("--evaluate", choices=["rules", "ollama"])
    modes.add_argument("--message", help="Fictional complaint, up to 2,000 characters")
    parser.add_argument("--engine", choices=["rules", "ollama"], default="rules")
    args = parser.parse_args()
    if args.export:
        (ROOT / "review.html").write_text(page(), encoding="utf-8")
    elif args.evaluate:
        evaluate(args.evaluate)
    elif args.message is not None:
        try:
            print(json.dumps(triage(args.message, args.engine), ensure_ascii=False, indent=2))
        except ValueError as error:
            parser.error(str(error))
    else:
        with ThreadingHTTPServer(("127.0.0.1", 8765), Desk) as server:
            print("Open http://" + ADDRESS + " in your browser. Ctrl+C stops the desk.")
            server.serve_forever()
