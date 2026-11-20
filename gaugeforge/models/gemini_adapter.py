from pathlib import Path

from .base import Response


class GeminiAdapter:
    def __init__(self, name: str, key: str):
        from google import genai
        from google.genai import types

        self.name, self.model_id = name, f"gemini:{name}"
        self.types = types
        self.client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=60000)).aio

    async def answer(self, image_path: Path, question: str) -> Response:
        image = self.types.Part.from_bytes(data=image_path.read_bytes(), mime_type="image/png")
        result = await self.client.models.generate_content(model=self.name, contents=[question, image])
        usage = result.usage_metadata
        completion = getattr(usage, "candidates_token_count", None)
        if completion is not None:
            completion += getattr(usage, "thoughts_token_count", None) or 0
        return Response(result.text or "", getattr(usage, "prompt_token_count", None), completion)

    async def close(self) -> None:
        await self.client.aclose()
