from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class Response:
    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None


class ModelAdapter(Protocol):
    model_id: str

    async def answer(self, image_path: Path, question: str) -> Response: ...

    async def close(self) -> None: ...
