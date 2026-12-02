"""Check the user's local OpenCode-to-ledger bridge."""

from __future__ import annotations

import base64
import io
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

import artifact_lock_test_support  # noqa: F401
from practice_opencode import main


class OpenCodeBridgeTests(unittest.TestCase):
    def test_selects_exact_native_batch_and_renders_the_saved_report(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            session = "ses_Synthetic123"
            message = "msg_Synthetic123"
            text = "@blind-practice\n1. What color is the invented tile?"
            ledger = Path(directory) / "source.sqlite"
            saved = "0 answered, 1 unresolved, 0 pending of 1."
            receipt = {
                "id": message, "sessionID": session, "type": "user",
                "payload": {"text": text}, "time": {"created": 20},
            }
            completed = [
                subprocess.CompletedProcess([], 0, b"http://127.0.0.1:49374\n", b""),
                subprocess.CompletedProcess([], 0, json.dumps({"data": receipt}).encode(), b""),
                subprocess.CompletedProcess([], 0, b"", b""),
                subprocess.CompletedProcess([], 0, (saved + "\n").encode(), b""),
            ]
            output = io.StringIO()
            passwords = {"OPENCODE_PASSWORD": "fixture", "OPENCODE_SERVER_PASSWORD": "fixture"}
            with patch("practice_opencode.subprocess.run", side_effect=completed) as run, patch.dict(os.environ, passwords):
                with redirect_stdout(output), redirect_stderr(io.StringIO()):
                    code = main(["--session", session, "--message", message, "--db", str(ledger)])
            self.assertEqual(code, 0)
            self.assertEqual(output.getvalue(), saved + "\n")
            self.assertEqual(run.call_args_list[1].args[0][-2:], ["GET", f"/api/session/{session}/message/{message}"])
            self.assertEqual(run.call_args_list[2].kwargs["input"], b"1. What color is the invented tile?")
            self.assertIn("report", run.call_args_list[-1].args[0])
            for call in run.call_args_list[2:]:
                self.assertTrue(passwords.keys().isdisjoint(call.kwargs["env"]))

    def test_remote_server_and_keyed_message_are_refused(self) -> None:
        errors = io.StringIO()
        session = "ses_Synthetic123"
        with patch("practice_opencode.subprocess.run") as run, redirect_stderr(errors):
            self.assertEqual(main(["--session", session, "--server", "http://192.0.2.1:443"]), 2)
            run.assert_not_called()
        self.assertIn("loopback", errors.getvalue())

        receipt = {"id": "msg_Synthetic123", "sessionID": session, "type": "user", "payload": {
            "text": "@blind-practice\n1. What color is the invented tile?\nAnswer: B",
        }}
        response = subprocess.CompletedProcess([], 0, json.dumps({"data": [receipt]}).encode(), b"")
        with patch("practice_opencode.subprocess.run", return_value=response) as run, redirect_stderr(errors):
            self.assertEqual(main(["--session", session, "--server", "http://127.0.0.1:49374"]), 2)
            self.assertEqual(run.call_count, 1)
        self.assertIn("Remove answer keys", errors.getvalue())

    def test_paste_stages_an_unstarted_session_on_the_selected_local_model(self) -> None:
        question = "1. What color is the made-up tile?"
        prompt_text = "@blind-practice\n" + question
        session, message = "ses_Synthetic123", "msg_Synthetic123"
        model = {"providerID": "lmstudio", "id": "openai/gpt-oss-20b"}
        agents = [{"id": "clinical-skills", "permissions": [
            {"action": "*", "resource": "*", "effect": "allow"},
            {"action": "execute", "resource": "*", "effect": "deny"},
        ]}]
        models = [{**model, "enabled": True, "settings": {"baseURL": "http://127.0.0.1:1234/v1"}}]
        receipt = {"id": message, "sessionID": session, "type": "user", "payload": {
            "text": prompt_text,
        }}
        response = [
            agents, models,
            {"id": session, "agent": "clinical-skills", "model": {**model, "variant": "default"},
             "location": {"directory": str(Path.cwd().resolve())}},
            receipt, [receipt],
        ]
        output, diagnostic = io.StringIO(), io.StringIO()
        with patch("practice_opencode.LocalOpenCode") as service, patch("sys.stdin", io.StringIO(question)):
            requests = service.return_value.request
            requests.side_effect = response
            with patch("practice_opencode._run_ledger", return_value="Saved terminal report") as ledger:
                with redirect_stdout(output), redirect_stderr(diagnostic):
                    self.assertEqual(main(["--paste"]), 0)
            self.assertEqual(requests.call_args_list[2].args[2]["model"], model)
            self.assertEqual(
                requests.call_args_list[3].args,
                ("POST", f"/api/session/{session}/prompt", {"text": prompt_text, "resume": False}),
            )
            ledger.assert_called_once_with(question.encode(), session, message, None, None)
        self.assertEqual(output.getvalue(), "Saved terminal report\n")
        self.assertIn(session, diagnostic.getvalue())
        self.assertIn(message, diagnostic.getvalue())

    def test_paste_with_no_loopback_model_stops_before_any_session_write(self) -> None:
        agents = [{"id": "clinical-skills", "permissions": [
            {"action": "execute", "resource": "*", "effect": "deny"},
        ]}]
        models = [{"providerID": "lmstudio", "id": "openai/gpt-oss-20b", "enabled": True, "settings": {
            "baseURL": "https://example.org/v1",
        }}]
        with patch("practice_opencode.LocalOpenCode") as service:
            with patch("sys.stdin", io.StringIO("1. What color is the made-up tile?")):
                requests = service.return_value.request
                requests.side_effect = [agents, models]
                with redirect_stderr(io.StringIO()):
                    self.assertEqual(main(["--paste"]), 2)
            self.assertEqual([call.args[0] for call in requests.call_args_list], ["GET", "GET"])


@unittest.skipUnless(
    os.environ.get("PRACTICE_TEST_NATIVE_OPENCODE") == "1" and shutil.which("opencode"),
    "set PRACTICE_TEST_NATIVE_OPENCODE=1 with OpenCode v2 installed",
)
class NativeOpenCodeBridgeTests(unittest.TestCase):
    def test_queued_native_message_flows_to_the_private_ledger_without_a_model_turn(self) -> None:
        with tempfile.TemporaryDirectory(prefix="practice-native-opencode-") as directory:
            root = Path(directory).resolve()
            env = {
                **os.environ, "OPENCODE_DB": str(root / "opencode.sqlite"),
                "CLINICAL_SKILLS_LOCK_ROOT": str(root / "locks"),
            }
            for name in ("CONFIG", "DATA", "STATE", "CACHE"):
                env[f"XDG_{name}_HOME"] = str(root / name.lower())
            config = {
                "agents": {"clinical-skills": {
                    "mode": "primary",
                    "permissions": [{"action": "execute", "resource": "*", "effect": "deny"}],
                }}
            }
            (root / "opencode.jsonc").write_text(json.dumps(config), encoding="utf-8")
            password = secrets.token_urlsafe(32)
            env["OPENCODE_PASSWORD"] = password
            authorization = "Basic " + base64.b64encode(f"opencode:{password}".encode()).decode()
            with socket.socket() as listener:
                listener.bind(("127.0.0.1", 0))
                port = listener.getsockname()[1]
            server = f"http://127.0.0.1:{port}"
            process = subprocess.Popen(
                ["opencode", "serve", "--hostname", "127.0.0.1", "--port", str(port)],
                cwd=root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            try:
                def api(path, body=None):
                    timeout = 15 if body is not None else 3
                    with closing(HTTPConnection("127.0.0.1", port, timeout=timeout)) as connection:
                        connection.request(
                            "GET" if body is None else "POST", path,
                            body=json.dumps(body) if body is not None else None,
                            headers={"Authorization": authorization, "Content-Type": "application/json"},
                        )
                        reply = connection.getresponse()
                        if reply.status >= 300:
                            raise ValueError(f"Native OpenCode endpoint failed with HTTP {reply.status}")
                        data = reply.read()
                        return json.loads(data) if data else None

                for _ in range(40):
                    try:
                        api("/api/info")
                        break
                    except OSError:
                        if process.poll() is not None:
                            self.fail("Native OpenCode exited during startup.")
                        time.sleep(0.1)
                else:
                    self.fail("Native OpenCode did not begin listening.")

                session = api("/api/session", {
                    "title": "Synthetic blind practice", "location": {"directory": str(root)},
                })["data"]["id"]
                api(f"/api/session/{session}/agent", {"agent": "clinical-skills"})
                source = api(f"/api/session/{session}/prompt", {
                    "text": (
                        "@blind-practice\n"
                        "1. What shade is the made-up tile?\nA. Gray\nB. Blue\n"
                        "2. What shape is the invented seal?"
                    ),
                    "resume": False,
                })["data"]
                ledger = root / "practice.sqlite"
                corpus = root / "corpus"
                corpus.mkdir()
                (corpus / "manifest.json").write_text("[]", encoding="utf-8")

                bridge = subprocess.run(
                    [
                        sys.executable, str(Path(__file__).with_name("practice_opencode.py")),
                        "--session", session, "--message", source["id"], "--pending",
                        "--server", server, "--db", str(ledger), "--sources", str(corpus),
                    ],
                    cwd=root, env=env, capture_output=True, text=True,
                    encoding="utf-8", errors="replace", timeout=60,
                )
                self.assertEqual(bridge.returncode, 0, bridge.stderr)
                self.assertIn("0 answered, 2 unresolved, 0 pending of 2.", bridge.stdout)
                self.assertIn("2. What shape is the invented seal?", bridge.stdout)
                self.assertTrue(ledger.is_file())
                after = api(f"/api/session/{session}")
                self.assertEqual(after["data"]["tokens"]["input"], 0)
                self.assertEqual(after["data"]["tokens"]["output"], 0)
                self.assertEqual(api(f"/api/session/{session}/inbox")["data"], [source])
            finally:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


if __name__ == "__main__":
    unittest.main()
