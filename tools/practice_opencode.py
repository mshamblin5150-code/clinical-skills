"""Stage or read a local OpenCode practice batch and display its saved ledger in the terminal."""

from __future__ import annotations

import argparse
import base64
import hashlib
import http.client
import ipaddress
import json
import os
import re
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from urllib.parse import urlencode, urlsplit

from blind_practice import ledger_path, parse_items
from console_codec import require_python_floor, use_utf8
from practice_solver import MODEL
from repo_root import output_root

PRACTICE_CLI = Path(__file__).with_name("blind_practice.py").resolve()
MAX_TRANSCRIPT_BYTES = 4_000_000
MAX_BATCH_BYTES = 1_000_000
LOCAL_PROVIDER = "lmstudio"
CLINICAL_AGENT = "clinical-skills"
DECLARED_LIMITS = (
    "The bridge stages or selects one exact authorized batch in local OpenCode and does not grant assistant execution.",
    "The terminal result comes from a saved private ledger readback, not from the native chat response.",
)


def _identifier(value: str, prefix: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(rf"{prefix}_[A-Za-z0-9_-]{{1,80}}", value):
        raise ValueError(f"Use the exact native OpenCode {prefix} identifier.")
    return value


def _loopback(url: str) -> str:
    parsed = urlsplit(url)
    if (
        parsed.scheme not in {"http", "https"}
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
        or parsed.hostname is None
        or not ipaddress.ip_address(parsed.hostname).is_loopback
    ):
        raise ValueError("Select an OpenCode service on a numeric loopback address.")
    return url.rstrip("/")


def _background_url() -> str:
    process = subprocess.run(["opencode", "service", "status"], capture_output=True, timeout=10)
    if process.returncode:
        raise ValueError("The local OpenCode background service is unavailable.")
    return _loopback(process.stdout.decode().strip())


def _local_cli(server: str | None) -> list[str]:
    if server is not None:
        return ["opencode", "api", "--server", _loopback(server)]
    _background_url()
    return ["opencode", "api"]


def _read(api: list[str], path: str) -> object:
    process = subprocess.run([*api, "GET", path], capture_output=True, timeout=15)
    if process.returncode:
        raise ValueError("OpenCode could not read the selected session message with the current local authorization.")
    if len(process.stdout) > MAX_TRANSCRIPT_BYTES:
        raise ValueError("The selected OpenCode response exceeds the bridge size limit.")
    value = json.loads(process.stdout)
    if not isinstance(value, dict) or "data" not in value:
        raise ValueError("The OpenCode response did not contain session message data.")
    return value["data"]


def _select(api: list[str], session: str, message: str | None, pending: bool) -> dict:
    resource = f"/api/session/{session}"
    matches: object
    if pending:
        messages = _read(api, f"{resource}/inbox")
        if not isinstance(messages, list):
            raise ValueError("OpenCode did not return the pending message list.")
        users = [row for row in messages if isinstance(row, dict) and row.get("type") == "user"]
        matches = [row for row in users if row.get("id") == message] if message else users[-1:]
    elif message:
        matches = [_read(api, f"{resource}/message/{message}")]
    else:
        matches = _read(api, f"{resource}/message?type=user&order=desc&limit=1")
    if not isinstance(matches, list) or len(matches) != 1:
        raise ValueError("No unique user message was found in the selected OpenCode session.")
    selected = matches[0]
    if (
        not isinstance(selected, dict)
        or selected.get("type") != "user"
        or selected.get("sessionID") != session
        or (message is not None and selected.get("id") != message)
    ):
        raise ValueError("The selected record was not the authorized OpenCode user message.")
    return selected


def _batch(message: dict) -> bytes:
    payload = message.get("payload")
    if not isinstance(payload, dict) or not isinstance(text := payload.get("text"), str):
        raise ValueError("OpenCode did not save that message as text.")
    if any(payload.get(name) for name in ("files", "attachments", "parts")):
        raise ValueError("Use a plain-text practice message without attachments.")
    marker = re.match(r"\A[ \t]*@blind-practice[ \t]*(?:\r?\n|[ \t]+)", text)
    if marker is None:
        raise ValueError("Select a message that begins with @blind-practice followed by the questions.")
    return _validate_batch(text[marker.end():])


def _validate_batch(text: str) -> bytes:
    text = text.strip()
    body = text.encode("utf-8")
    if not body or len(body) > MAX_BATCH_BYTES:
        raise ValueError("The practice batch is empty or exceeds 1 MB.")
    parse_items(text)
    return body


class LocalOpenCode:
    def __init__(self, server: str | None) -> None:
        self.target = urlsplit(_loopback(server) if server is not None else _background_url())
        if server is None:
            process = subprocess.run(
                ["opencode", "service", "get", "password"], capture_output=True, timeout=10,
            )
            if process.returncode or len(process.stdout.splitlines()) != 1:
                raise ValueError("The OpenCode background service did not provide local authentication.")
            password = process.stdout.strip()
        else:
            password = (os.environ.get("OPENCODE_PASSWORD") or os.environ.get("OPENCODE_SERVER_PASSWORD") or "").encode()
        if not password:
            raise ValueError("The selected OpenCode service requires supported local authentication.")
        self._authorization = "Basic " + base64.b64encode(b"opencode:" + password).decode("ascii")

    def request(self, method: str, path: str, body: dict | None = None) -> object:
        connection_type = http.client.HTTPSConnection if self.target.scheme == "https" else http.client.HTTPConnection
        hostname = self.target.hostname
        if hostname is None:
            raise ValueError("The local OpenCode service URL has no host.")
        request = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
        headers = {"Authorization": self._authorization, "Content-Type": "application/json"}
        with closing(connection_type(hostname, self.target.port, timeout=15)) as connection:
            connection.request(method, path, body=request, headers=headers)
            response = connection.getresponse()
            if response.status != 200:
                raise ValueError(f"The local OpenCode request failed with HTTP {response.status}.")
            data = response.read(MAX_TRANSCRIPT_BYTES + 1)
        if len(data) > MAX_TRANSCRIPT_BYTES:
            raise ValueError("The selected OpenCode response exceeds the bridge size limit.")
        document = json.loads(data)
        if not isinstance(document, dict) or "data" not in document:
            raise ValueError("The OpenCode response did not contain request data.")
        return document["data"]


def _execute_denied(agent: object) -> bool:
    if not isinstance(agent, dict) or agent.get("id") != CLINICAL_AGENT:
        return False
    rules = agent.get("permissions")
    if not isinstance(rules, list):
        return False
    effects = [
        rule.get("effect") for rule in rules
        if isinstance(rule, dict) and rule.get("action") in {"*", "execute"} and rule.get("resource") == "*"
    ]
    return bool(effects) and effects[-1] == "deny"


def _stage(body: bytes, server: str | None) -> tuple[str, str]:
    native = LocalOpenCode(server)
    workspace = str(Path.cwd().resolve())
    location = urlencode({"location[directory]": workspace})
    agents = native.request("GET", f"/api/agent?{location}")
    if not isinstance(agents, list) or not any(_execute_denied(agent) for agent in agents):
        raise ValueError("The current OpenCode workspace needs the clinical-skills agent with its execute denial.")
    models = native.request("GET", f"/api/model?{location}")
    port = int(os.environ.get("PRACTICE_SOLVER_PORT", "1234"))
    if not isinstance(models, list):
        raise ValueError("OpenCode did not report the current workspace's available models.")
    for model in models:
        if not isinstance(model, dict) or model.get("providerID") != LOCAL_PROVIDER or model.get("id") != MODEL:
            continue
        settings = model.get("settings")
        url = settings.get("baseURL") if isinstance(settings, dict) else None
        if not isinstance(url, str):
            continue
        base = urlsplit(url)
        if model.get("enabled") is True and base.scheme in {"http", "https"} and (
            base.hostname == "127.0.0.1" and base.port == port
        ):
            break
    else:
        raise ValueError("OpenCode does not list the configured GPT-OSS model at the local practice solver endpoint.")

    model_ref = {"providerID": LOCAL_PROVIDER, "id": MODEL}
    session = native.request("POST", "/api/session", {
        "title": "Blind practice batch",
        "location": {"directory": workspace},
        "agent": CLINICAL_AGENT,
        "model": model_ref,
    })
    if not isinstance(session, dict):
        raise ValueError("OpenCode did not confirm the separate clinical session and its local model.")
    confirmed = session.get("model")
    confirmed_location = session.get("location")
    if (
        not isinstance(confirmed, dict)
        or any(confirmed.get(key) != value for key, value in model_ref.items())
        or session.get("agent") != CLINICAL_AGENT
        or not isinstance(confirmed_location, dict)
        or confirmed_location.get("directory") != workspace
    ):
        raise ValueError("OpenCode did not confirm the separate clinical session and its local model.")
    session_id = _identifier(session.get("id", ""), "ses")
    print(f"OpenCode session {session_id}", file=sys.stderr, flush=True)
    resource = f"/api/session/{session_id}"
    text = "@blind-practice\n" + body.decode("utf-8")
    receipt = native.request("POST", f"{resource}/prompt", {"text": text, "resume": False})
    if not isinstance(receipt, dict) or receipt.get("sessionID") != session_id or receipt.get("type") != "user":
        raise ValueError("OpenCode did not confirm the selected staging session.")
    message_id = _identifier(receipt.get("id", ""), "msg")
    inbox = native.request("GET", f"{resource}/inbox")
    if not isinstance(inbox, list) or not any(
        item.get("id") == message_id
        and item.get("sessionID") == session_id
        and item.get("type") == "user"
        and item.get("payload", {}).get("text") == text
        for item in inbox if isinstance(item, dict)
    ):
        raise ValueError("OpenCode did not retain the exact unstarted batch in its inbox.")
    print(f"OpenCode message {message_id}", file=sys.stderr, flush=True)
    return session_id, message_id


def _run_ledger(body: bytes, session: str, message: str, db: Path | None, sources: Path | None) -> str:
    if db is None:
        identity = hashlib.sha256(f"{session}/{message}".encode()).hexdigest()
        db = output_root() / "blind-practice" / f"opencode-{identity[:24]}.sqlite"
    db = ledger_path(db)
    interpreter = [sys.executable, str(PRACTICE_CLI)]
    command = [*interpreter, "run", "--input", "-", "--db", str(db)]
    if sources is not None:
        command.extend(("--sources", str(sources)))
    ledger_environment = {
        key: value for key, value in os.environ.items()
        if key not in {"OPENCODE_PASSWORD", "OPENCODE_SERVER_PASSWORD"}
    }
    print(f"Practice ledger {db}", file=sys.stderr, flush=True)
    run = subprocess.run(command, input=body, stdout=subprocess.DEVNULL, stderr=None, env=ledger_environment)
    if run.returncode:
        raise ValueError("The practice batch stopped. Read or resume its saved ledger with the practice CLI.")
    saved = subprocess.run(
        [*interpreter, "report", "--db", str(db), "--format", "text"],
        capture_output=True, timeout=30, env=ledger_environment,
    )
    if saved.returncode or not saved.stdout:
        raise ValueError("The practice ledger could not be read back after execution.")
    return saved.stdout.decode("utf-8").rstrip("\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    intake = parser.add_mutually_exclusive_group(required=True)
    intake.add_argument("--session", help="exact native OpenCode session ID")
    intake.add_argument("--paste", action="store_true", help="read stdin and stage a fresh local GPT-OSS session")
    parser.add_argument("--message", help="exact user message ID. Defaults to the session's newest user message")
    parser.add_argument("--server", help="optional numeric loopback server URL")
    parser.add_argument("--pending", action="store_true", help="read a queued user message from the native inbox")
    parser.add_argument("--db", type=Path, help="optional private practice ledger path")
    parser.add_argument("--sources", type=Path, help="optional authorized local source directory")
    args = parser.parse_args(argv)
    if args.paste and (args.message or args.pending):
        parser.error("--paste opens a fresh session and cannot select an existing or pending message")
    try:
        if args.paste:
            if sys.stdin.isatty():
                print("Paste the unkeyed batch, then end input with Ctrl-D (Ctrl-Z then Enter on Windows).",
                      file=sys.stderr, flush=True)
            body = _validate_batch(sys.stdin.read(MAX_BATCH_BYTES + 1))
            session, message = _stage(body, args.server)
        else:
            session = _identifier(args.session, "ses")
            requested_message = _identifier(args.message, "msg") if args.message is not None else None
            selected = _select(_local_cli(args.server), session, requested_message, args.pending)
            message = _identifier(selected.get("id", ""), "msg")
            body = _batch(selected)
        print(_run_ledger(body, session, message, args.db, args.sources))
    except (OSError, ValueError, http.client.HTTPException, subprocess.SubprocessError) as error:
        print(f"Practice bridge stopped. {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    use_utf8()
    require_python_floor()
    raise SystemExit(main())
