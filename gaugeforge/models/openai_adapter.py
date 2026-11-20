from base64 import b64encode
from pathlib import Path

from .base import Response


class OpenAIAdapter:
    def __init__(self, name: str, key: str, base_url: str | None = None):
        from openai import AsyncOpenAI

        self.name = name
        self.base_url = base_url
        self.model_id = f"{'open' if base_url else 'openai'}:{name}"
        self.client = AsyncOpenAI(api_key=key, base_url=base_url, max_retries=0, timeout=60)

    async def answer(self, image_path: Path, question: str) -> Response:
        image = "data:image/png;base64," + b64encode(image_path.read_bytes()).decode()
        if self.base_url:
            result = await self.client.chat.completions.create(model=self.name, messages=[{
                "role": "user", "content": [{"type": "text", "text": question},
                                           {"type": "image_url", "image_url": {"url": image}}],
            }])
            usage = result.usage
            return Response(result.choices[0].message.content or "", getattr(usage, "prompt_tokens", None),
                            getattr(usage, "completion_tokens", None))
        result = await self.client.responses.create(model=self.name, store=False, input=[{
            "role": "user", "content": [{"type": "input_text", "text": question},
                                       {"type": "input_image", "image_url": image, "detail": "high"}],
        }])
        return Response(result.output_text, getattr(result.usage, "input_tokens", None),
                        getattr(result.usage, "output_tokens", None))

    async def close(self) -> None:
        await self.client.close()
