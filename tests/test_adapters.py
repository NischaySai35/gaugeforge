import asyncio
import base64
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest

from gaugeforge.models.anthropic_adapter import AnthropicAdapter
from gaugeforge.models.gemini_adapter import GeminiAdapter
from gaugeforge.models.openai_adapter import OpenAIAdapter


def test_image_only_provider_requests(tmp_path, monkeypatch):
    openai = pytest.importorskip("openai")
    anthropic = pytest.importorskip("anthropic")
    genai = pytest.importorskip("google.genai")
    posted = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            posted[self.path] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            text = "ANSWER: 6"
            if self.path.endswith("/responses"):
                response = {"id": "resp_demo", "object": "response", "output": [{
                    "type": "message", "role": "assistant", "status": "completed", "id": "msg_demo",
                    "content": [{"type": "output_text", "text": text, "annotations": []}],
                }], "usage": {"input_tokens": 10, "output_tokens": 2, "total_tokens": 12}}
            elif self.path.endswith("/chat/completions"):
                response = {"id": "chat_demo", "object": "chat.completion", "created": 1, "model": "demo",
                            "choices": [{"index": 0, "finish_reason": "stop",
                                         "message": {"role": "assistant", "content": text}}],
                            "usage": {"prompt_tokens": 10, "completion_tokens": 2, "total_tokens": 12}}
            elif self.path.endswith("/messages"):
                response = {"id": "msg_demo", "type": "message", "role": "assistant", "model": "demo",
                            "content": [{"type": "text", "text": text}], "stop_reason": "end_turn",
                            "usage": {"input_tokens": 10, "output_tokens": 2}}
            else:
                response = {"candidates": [{"content": {"role": "model", "parts": [{"text": text}]},
                                            "finishReason": "STOP"}],
                            "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 2}}
            body = json.dumps(response).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        endpoint = f"http://127.0.0.1:{server.server_port}"
        openai_client, anthropic_client, gemini_client = openai.AsyncOpenAI, anthropic.AsyncAnthropic, genai.Client
        monkeypatch.setattr(openai, "AsyncOpenAI", lambda **kw: openai_client(
            **(kw | {"base_url": kw.get("base_url") or endpoint + "/v1"})
        ))
        monkeypatch.setattr(anthropic, "AsyncAnthropic", lambda **kw: anthropic_client(**kw, base_url=endpoint))
        monkeypatch.setattr(genai, "Client", lambda **kw: gemini_client(
            **(kw | {"http_options": kw["http_options"].model_copy(update={"base_url": endpoint})})
        ))
        from gaugeforge.package import make_task

        _, png = make_task(42, "exact_read", 1)
        image = tmp_path / "image.png"
        image.write_bytes(png)
        question = "Read this dial. Reply with ANSWER: <number>."

        async def requests():
            adapters = [OpenAIAdapter("demo", "local"), OpenAIAdapter("demo", "local", endpoint + "/v1"),
                        AnthropicAdapter("demo", "local"), GeminiAdapter("demo", "local")]
            try:
                answers = await asyncio.gather(*(adapter.answer(image, question) for adapter in adapters))
                assert [(item.text, item.input_tokens, item.output_tokens) for item in answers] == [
                    ("ANSWER: 6", 10, 2)
                ] * 4
            finally:
                await asyncio.gather(*(adapter.close() for adapter in adapters))

        try:
            asyncio.run(requests())
        finally:
            server.shutdown()
            thread.join()
    assert len(posted) == 4
    encoded = base64.b64encode(png).decode()
    url_safe = base64.urlsafe_b64encode(png).decode()
    for body in posted.values():
        serialized = json.dumps(body)
        assert serialized.count(encoded) == 1 or serialized.count(url_safe) == 1
        assert serialized.count(question) == 1
        assert "needle_value" not in serialized and "answer_explanation" not in serialized
