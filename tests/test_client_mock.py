import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from jevbench.client import JevClient, build_question, build_questions, extract_noul


class MockJevHandler(BaseHTTPRequestHandler):
    def _send(self, code: int, payload: dict) -> None:
        data = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802 - stdlib naming
        self.server.last_auth = self.headers.get("Authorization")  # type: ignore[attr-defined]
        if self.path == "/health":
            self._send(200, {"status": "ready", "fingerprint": "abc"})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802 - stdlib naming
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length) or b"{}")
        self.server.last_request = body  # type: ignore[attr-defined]
        self.server.last_auth = self.headers.get("Authorization")  # type: ignore[attr-defined]
        self._send(
            200,
            {
                "model": "jevos-v5",
                "answers": {"q0": {"type": "noul", "noul": 0.9}},
                "usage": {"input_tokens": 12, "output_tokens": 0},
            },
        )

    def log_message(self, *_args: object) -> None:
        pass


@pytest.fixture
def mock_server():
    server = ThreadingHTTPServer(("127.0.0.1", 0), MockJevHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        yield url, server
    finally:
        server.shutdown()
        server.server_close()


def test_build_question_accepts_string_and_dict():
    assert build_question("Is it true?") == {"type": "noul", "instructions": "Is it true?"}
    question = {"question": "Is it true?", "type": "yesno"}
    assert build_question(question) == {"type": "noul", "instructions": "Is it true?"}
    assert build_questions([{"type": "noul", "text": "A?"}, "B?"]) == {
        "q0": {"type": "noul", "instructions": "A?"},
        "q1": {"type": "noul", "instructions": "B?"},
    }


def test_extract_noul_reads_the_wire_answer_and_legacy_shapes():
    assert extract_noul({"answers": {"q0": {"type": "noul", "noul": 0.8}}}) == 0.8
    assert extract_noul({"questions": [{"p_yes": 0.7}]}) == 0.7
    assert extract_noul({"p_yes": 0.2}) == 0.2


def test_health_and_decide(mock_server):
    url, server = mock_server
    with JevClient(base_url=url, timeout=5) as client:
        assert client.health()["status"] == "ready"
        elapsed_ms, payload = client.decide("some text", ["Is it true?"])
        assert extract_noul(payload) == 0.9
    assert elapsed_ms >= 0
    assert server.last_request["model"] == "jev-latest"
    assert server.last_request["state"] == "some text"
    assert server.last_request["questions"] == {
        "q0": {"type": "noul", "instructions": "Is it true?"}
    }


def test_api_key_is_sent(mock_server):
    url, server = mock_server
    with JevClient(base_url=url, timeout=5, api_key="secret") as client:
        client.health()
    assert server.last_auth == "Bearer secret"
