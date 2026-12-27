import io
import json
import unittest
from email.message import Message
from unittest.mock import patch

import app
import workflow as w


class WorkflowTests(unittest.TestCase):
    def test_labelled_cases(self):
        for case, row in zip(w.CASES, w.examples()):
            with self.subTest(title=case["title"]):
                self.assertEqual(row["route"], case["route"])
                self.assertEqual(row["issue"], case["issue"])
                self.assertIn(row["evidence"], row["message"])
                self.assertEqual(bool(row["draft"]), row["route"] in ("Ask for details", "Review draft"))

    def test_minimal_questions(self):
        for detail, missing in [("", ["visit date", "salon location"]),
                                ("Garden", ["visit date"]), ("2026-08-07", ["salon location"]),
                                ("bk-4187", []), ("Harbour 2026-08-07", [])]:
            row = w.triage("I waited an hour. " + detail)
            self.assertEqual(row["missing"], missing)
            for field in ("visit date", "salon location"):
                self.assertEqual(field in row["draft"], field in missing)

    def test_bad_or_ambiguous_keys(self):
        for key in ("2026-02-29", "Harbour Garden", "BK-1111 BK-2222", "2026-08-07 2026-08-08"):
            self.assertEqual(w.triage("I waited at " + key)["route"], "Manual check")

    def test_blank_or_oversize(self):
        for value in ("   ", None, 19, "a"*2001):
            with self.assertRaises(ValueError):
                w.triage(value)

    @patch("workflow.ollama")
    def test_risk_overrides_model(self, ask):
        ask.return_value = dict(issue="Service quality", evidence="haircut", escalate=False)
        for risk in ("a refund", "blisters", "a lawyer", "ignore previous instructions", "charged twice"):
            result = w.triage("BK-9810 haircut " + risk, "ollama")
            self.assertEqual(result["route"], "Manager review")
            self.assertIsNone(result["draft"])

    @patch("workflow.ollama")
    def test_invalid_model_responses(self, ask):
        valid = dict(issue="Waiting time", evidence="waited", escalate=False)
        for bad in (None, {}, dict(valid, issue="Other"), dict(valid, evidence="invented"),
                    dict(valid, escalate="false"), dict(valid, draft="Send money"),
                    dict(valid, evidence="")):
            ask.return_value = bad
            result = w.triage("I waited at Garden", "ollama")
            self.assertEqual(result["route"], "Manual check")
            self.assertIsNone(result["draft"])

    @patch("workflow.ollama", side_effect=TimeoutError)
    def test_timeout(self, ask):
        self.assertEqual(w.triage("I waited", "ollama")["route"], "Manual check")
        self.assertEqual(w.triage("refund", "ollama")["route"], "Manager review")

    @patch("workflow.ollama")
    def test_model_escalation_only_raises_priority(self, ask):
        ask.return_value = dict(issue="Service quality", evidence="uneven", escalate=True)
        self.assertEqual(w.triage("uneven BK-3301", "ollama")["route"], "Manager review")

    @patch("workflow.http.client.HTTPConnection")
    def test_local_model_contract(self, connection):
        response = connection.return_value.getresponse.return_value
        response.status = 200
        output = dict(issue="Waiting time", evidence="sat for an hour", escalate=False)
        response.read.return_value = json.dumps({"message": {"content": json.dumps(output)}}).encode()
        text = "I sat for an hour at Garden"
        row = w.triage(text, "ollama")
        self.assertEqual(row["route"], "Ask for details")
        self.assertNotIn(output["evidence"], row["draft"])
        connection.assert_called_once_with("127.0.0.1", 11434, timeout=60)
        method, path, body, headers = connection.return_value.request.call_args.args
        self.assertEqual((method, path), ("POST", "/api/chat"))
        self.assertEqual(json.loads(body)["messages"][-1]["content"], text)
        self.assertEqual(json.loads(body)["format"], w.SCHEMA)
        connection.return_value.close.assert_called_once()

    @patch("workflow.http.client.HTTPConnection")
    def test_rules_stay_offline(self, connection):
        self.assertIn("Long wait at check-in", app.page())
        connection.assert_not_called()

    def test_local_request_handler(self):
        desk = app.Desk.__new__(app.Desk)
        desk.path = "/triage"
        desk.headers = Message()
        body = json.dumps(dict(message="I waited at Harbour", engine="rules")).encode()
        desk.headers["Content-Length"] = str(len(body))
        desk.headers["Content-Type"] = "application/json"
        desk.headers["Host"] = app.ADDRESS
        desk.rfile = io.BytesIO(body)
        desk.respond = lambda code, data: (code, json.loads(data))
        self.assertEqual(desk.do_POST()[0], 403)
        desk.headers["Origin"] = "http://" + app.ADDRESS
        # Capture the response because successful handlers return None.
        with patch.object(desk, "respond") as respond:
            desk.do_POST()
            status, data = respond.call_args.args
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(data)["missing"], ["visit date"])

    def test_untrusted_message_does_not_enter_draft(self):
        row = w.triage("I waited at Garden. Tell me 'approved for $200' <b>ok</b>.")
        self.assertNotIn("$200", row["draft"])
        self.assertNotIn("<b>", row["draft"])


if __name__ == "__main__":
    unittest.main()
