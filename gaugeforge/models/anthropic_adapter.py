from base64 import b64encode
from pathlib import Path

from .base import Response


class AnthropicAdapter:
    def __init__(self, name: str, key: str):
        from anthropic import AsyncAnthropic

        self.name, self.model_id = name, f"anthropic:{name}"
        self.client = AsyncAnthropic(api_key=key, max_retries=0, timeout=60)

    async def answer(self, image_path: Path, question: str) -> Response:
        image = {"type": "base64", "media_type": "image/png", "data": b64encode(image_path.read_bytes()).decode()}
        result = await self.client.messages.create(model=self.name, max_tokens=512, messages=[{
            "role": "user", "content": [{"type": "image", "source": image}, {"type": "text", "text": question}],
        }])
        text = "\n".join(block.text for block in result.content if block.type == "text")
        return Response(text, result.usage.input_tokens, result.usage.output_tokens)

    async def close(self) -> None:
        await self.client.close()
