import json
import os
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from cerasai_quickstart import CerasAIClient, CerasAIError

REPO_ROOT = Path(__file__).resolve().parent.parent


class MockGatewayState:
    def __init__(self) -> None:
        self.retry_attempts = 0
        self.user_agents: list[str] = []


def make_handler(state: MockGatewayState):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:  # noqa: A002
            return

        def do_GET(self) -> None:
            state.user_agents.append(self.headers.get("User-Agent", ""))
            if self.path == "/v1/models":
                body = json.dumps({
                    "object": "list",
                    "data": [
                        {"id": "zai-org/GLM-5.3-Flash", "object": "model"},
                        {"id": "moonshotai/Kimi-K3.1-Pro", "object": "model"},
                    ],
                }).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("x-request-id", "py-models-1")
                self.end_headers()
                self.wfile.write(body)
                return
            self.send_response(404)
            self.end_headers()

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length else "{}"
            payload = json.loads(raw)

            if self.path == "/v1/chat/completions":
                if self.headers.get("Authorization") != "Bearer sk-ceras-py-test":
                    self.send_response(401)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("x-request-id", "py-401")
                    self.end_headers()
                    self.wfile.write(json.dumps({
                        "error": {"message": "Invalid key", "type": "authentication_error", "code": "invalid_api_key"}
                    }).encode("utf-8"))
                    return

                if payload.get("model") == "retry-once" and state.retry_attempts == 0:
                    state.retry_attempts += 1
                    self.send_response(429)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Retry-After", "0")
                    self.send_header("x-request-id", "py-429")
                    self.end_headers()
                    self.wfile.write(json.dumps({
                        "error": {"message": "Rate limited", "type": "rate_limit_error", "code": "rate_limit_exceeded"}
                    }).encode("utf-8"))
                    return

                if payload.get("stream"):
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("x-request-id", "py-stream-1")
                    self.end_headers()
                    lines = [
                        'data: {"choices":[{"delta":{"content":"Halo "}}]}\n\n',
                        'data: {"choices":[{"delta":{"content":"CerasAI"}}],"usage":{"prompt_tokens":8,"completion_tokens":3}}\n\n',
                        "data: [DONE]\n\n",
                    ]
                    for line in lines:
                        self.wfile.write(line.encode("utf-8"))
                    return

                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("x-request-id", "py-chat-1")
                self.end_headers()
                self.wfile.write(json.dumps({
                    "id": "cmpl-py",
                    "choices": [{"index": 0, "message": {"role": "assistant", "content": "OK from Python mock"}}],
                    "usage": {"prompt_tokens": 5, "completion_tokens": 4, "total_tokens": 9},
                }).encode("utf-8"))
                return

            if self.path == "/v1/messages":
                if self.headers.get("x-api-key") != "sk-ceras-py-test":
                    self.send_response(401)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("x-request-id", "py-msg-401")
                    self.end_headers()
                    self.wfile.write(json.dumps({
                        "type": "error",
                        "error": {"type": "authentication_error", "message": "Invalid key"},
                    }).encode("utf-8"))
                    return
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("x-request-id", "py-msg-1")
                self.end_headers()
                self.wfile.write(json.dumps({
                    "id": "msg-py",
                    "type": "message",
                    "role": "assistant",
                    "content": [{"type": "text", "text": "Anthropic OK"}],
                }).encode("utf-8"))
                return

            self.send_response(404)
            self.end_headers()

    return Handler


class CerasAIClientTests(unittest.TestCase):
    def setUp(self) -> None:
        self.state = MockGatewayState()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.state))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}/v1"

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    def test_list_models_public(self) -> None:
        client = CerasAIClient(api_key="", base_url=self.base_url)
        data = client.list_models()
        self.assertEqual(data["object"], "list")
        self.assertEqual(len(data["data"]), 2)
        self.assertEqual(data["request_id"], "py-models-1")

    def test_chat_completion_and_retry(self) -> None:
        client = CerasAIClient(api_key="sk-ceras-py-test", base_url=self.base_url, base_delay_sec=0.01)
        res = client.create_chat_completion(
            model="retry-once",
            messages=[{"role": "user", "content": "Hello"}],
        )
        self.assertEqual(res["choices"][0]["message"]["content"], "OK from Python mock")
        self.assertEqual(res["request_id"], "py-chat-1")

    def test_streaming_sse(self) -> None:
        client = CerasAIClient(api_key="sk-ceras-py-test", base_url=self.base_url)
        chunks = list(client.stream_chat_completion(
            model="zai-org/GLM-5.3-Flash",
            messages=[{"role": "user", "content": "Stream"}],
        ))
        text = "".join(c["choices"][0]["delta"].get("content", "") for c in chunks)
        self.assertEqual(text, "Halo CerasAI")
        self.assertEqual(chunks[-1]["usage"]["completion_tokens"], 3)

    def test_anthropic_messages(self) -> None:
        client = CerasAIClient(api_key="sk-ceras-py-test", base_url=self.base_url)
        res = client.create_message(
            model="moonshotai/Kimi-K3.1-Pro",
            max_tokens=128,
            messages=[{"role": "user", "content": "Hi"}],
        )
        self.assertEqual(res["content"][0]["text"], "Anthropic OK")
        self.assertEqual(res["request_id"], "py-msg-1")

    def test_errors_and_validation(self) -> None:
        no_key = CerasAIClient(api_key="", base_url=self.base_url)
        with self.assertRaises(CerasAIError) as ctx:
            no_key.create_chat_completion(model="zai-org/GLM-5.3-Flash", messages=[{"role": "user", "content": "Hi"}])
        self.assertEqual(ctx.exception.status, 401)

        bad_key = CerasAIClient(api_key="sk-ceras-bad", base_url=self.base_url)
        with self.assertRaises(CerasAIError) as ctx2:
            bad_key.create_chat_completion(model="zai-org/GLM-5.3-Flash", messages=[{"role": "user", "content": "Hi"}])
        self.assertEqual(ctx2.exception.status, 401)
        self.assertEqual(ctx2.exception.request_id, "py-401")

        with self.assertRaises(CerasAIError) as ctx3:
            bad_key.create_message(model="", max_tokens=0, messages=[])
        self.assertEqual(ctx3.exception.status, 400)

    def test_custom_user_agent_header_sent(self) -> None:
        client = CerasAIClient(api_key="", base_url=self.base_url)
        client.list_models()
        self.assertTrue(self.state.user_agents)
        self.assertTrue(self.state.user_agents[-1].startswith("cerasai-quickstart-python/"))
        self.assertNotIn("Python-urllib", self.state.user_agents[-1])

    def test_stdlib_examples_run_directly_from_repo_root(self) -> None:
        env = {
            **os.environ,
            "CERASAI_API_KEY": "sk-ceras-py-test",
            "CERASAI_BASE_URL": self.base_url,
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        for script in ("examples/chat_stdlib.py", "examples/messages_stdlib.py"):
            proc = subprocess.run(
                [sys.executable, script],
                cwd=REPO_ROOT,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"{script} failed: {proc.stderr}")
            self.assertIn("x-request-id:", proc.stdout)


if __name__ == "__main__":
    unittest.main()
