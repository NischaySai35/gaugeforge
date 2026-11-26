import asyncio
import base64
import json

import httpx

from gaugeforge.models.ollama_adapter import OllamaAdapter


def test_ollama_adapter_sends_only_image_and_question(tmp_path):
    png = tmp_path / "image.png"
    png.write_bytes(b"\x89PNG fake")
    seen = {}

    def handler(request):
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"message": {"content": "ANSWER: 6.2"},
                                         "prompt_eval_count": 11, "eval_count": 3})

    async def run():
        adapter = OllamaAdapter("qwen3.5:9b", host="localhost:11434")
        adapter.client = httpx.AsyncClient(base_url=adapter.base_url, transport=httpx.MockTransport(handler))
        try:
            return adapter.model_id, await adapter.answer(png, "What value?")
        finally:
            await adapter.close()

    model_id, response = asyncio.run(run())
    assert model_id == "ollama:qwen3.5:9b"
    assert (response.text, response.input_tokens, response.output_tokens) == ("ANSWER: 6.2", 11, 3)
    assert seen["model"] == "qwen3.5:9b" and seen["think"] is False and seen["options"]["temperature"] == 0
    assert seen["messages"] == [{"role": "user", "content": "What value?",
                                 "images": [base64.b64encode(b"\x89PNG fake").decode()]}]
