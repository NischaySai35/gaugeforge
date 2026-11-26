import asyncio
import hashlib
import json
import os
import tempfile
from dataclasses import asdict
from pathlib import Path

import yaml
from dotenv import load_dotenv

from .models.anthropic_adapter import AnthropicAdapter
from .models.base import ModelAdapter, Response
from .models.gemini_adapter import GeminiAdapter
from .models.mock import MOCKS, MockAdapter
from .models.ollama_adapter import OllamaAdapter
from .models.openai_adapter import OpenAIAdapter
from .package import load_dataset, write_json
from .scorer import score

KEYS = {"openai": "OPENAI_API_KEY", "gemini": "GEMINI_API_KEY", "anthropic": "ANTHROPIC_API_KEY"}
ADAPTERS = {"openai": OpenAIAdapter, "gemini": GeminiAdapter, "anthropic": AnthropicAdapter}


def settings(config: Path) -> dict:
    load_dotenv()
    if not config.exists() and config == Path("config.yaml"):
        return {}
    with config.open(encoding="utf-8") as file:
        return yaml.safe_load(file) or {}


def adapter_for(identifier: str, config: dict) -> ModelAdapter | str:
    provider, _, model = identifier.partition(":")
    model = model or config.get("models", {}).get(provider)
    if provider == "mock":
        return MockAdapter(model or MOCKS[0])
    if provider == "ollama":
        if not model:
            raise ValueError("Specify a local model as ollama:<model>, for example ollama:qwen3.5:9b")
        return OllamaAdapter(model)
    if provider == "open":
        endpoint = os.getenv("OPEN_VLM_BASE_URL")
        if not endpoint:
            return f"{identifier} skipped. OPEN_VLM_BASE_URL is missing."
        if not model:
            raise ValueError("Specify an open model name as open:<model>")
        return OpenAIAdapter(model, os.getenv("OPEN_VLM_API_KEY") or "local", endpoint)
    if provider not in ADAPTERS:
        raise ValueError(f"Unknown model provider {provider}")
    key = os.getenv(KEYS[provider])
    if not key:
        return f"{identifier} skipped. {KEYS[provider]} is missing."
    if not model:
        raise ValueError(f"Specify a model name for {provider}")
    return ADAPTERS[provider](model, key)


def _error_code(exc: Exception) -> int | None:
    code = getattr(exc, "status_code", getattr(exc, "code", None))
    return code if isinstance(code, int) else None


async def _respond(adapter: ModelAdapter, image: Path, question: str) -> tuple[Response, str | None]:
    for attempt in range(3):
        try:
            return await adapter.answer(image, question), None
        except Exception as exc:
            code = _error_code(exc)
            name = type(exc).__name__
            transient = (code in (408, 409, 429) or (code is not None and code >= 500)
                         or "timeout" in name.lower() or "connection" in name.lower())
            if not transient or attempt == 2:
                return Response(""), f"{name}{f' (HTTP {code})' if code else ''}"
            await asyncio.sleep(2 ** attempt)
    raise RuntimeError("Retry loop did not return")


def _cached_path(cache: Path, adapter: ModelAdapter, image_sha: str, question: str) -> Path:
    identity = ["gaugeforge-adapter-v1", adapter.model_id, getattr(adapter, "base_url", None),
                image_sha, question]
    return cache / (hashlib.sha256(json.dumps(identity).encode()).hexdigest() + ".json")


def _save_response(path: Path, response: Response):
    with tempfile.TemporaryDirectory(dir=path.parent) as temporary:
        staged = Path(temporary) / "response.json"
        write_json(staged, asdict(response))
        staged.replace(path)


async def run(dataset: Path, output: Path, identifiers: list[str], config: dict,
              concurrency: int = 4, limit: int | None = None, cache: Path = Path("outputs/cache"),
              extra: list[ModelAdapter] | None = None, task_ids: set[str] | None = None) -> dict:
    if concurrency < 1 or (limit is not None and limit < 1):
        raise ValueError("Concurrency and limit must be positive")
    dataset, output, cache = dataset.resolve(), output.resolve(), cache.resolve()
    if output.exists():
        raise ValueError(f"Run already exists at {output}")
    manifest, tasks = load_dataset(dataset, limit)
    if task_ids is not None:
        tasks = [task for task in tasks if task.task_id in task_ids]
        if not tasks:
            raise ValueError("None of the requested task IDs are in this dataset")
    for task in tasks:
        png = (dataset / task.image_path).read_bytes()
        if hashlib.sha256(png).hexdigest() != task.image_sha256:
            raise ValueError(f"Image hash mismatch for {task.task_id}")
    cache.mkdir(parents=True, exist_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    selected = []
    for identifier in identifiers:
        if identifier == "mock:all":
            selected.extend(f"mock:{name}" for name in MOCKS)
        else:
            selected.append(identifier)
    adapters = {}
    skipped = []
    semaphore = asyncio.Semaphore(concurrency)
    cache_locks: dict[Path, asyncio.Lock] = {}

    async def one(adapter, task):
        image = dataset / task.image_path
        path = _cached_path(cache, adapter, task.image_sha256, task.question)
        async with cache_locks.setdefault(path, asyncio.Lock()):
            response = None
            if path.exists():
                try:
                    response = Response(**json.loads(path.read_text(encoding="utf-8")))
                except (OSError, TypeError, ValueError):
                    pass
            hit = response is not None
            error = None
            if response is None:
                async with semaphore:
                    response, error = await _respond(adapter, image, task.question)
                if error is None:
                    _save_response(path, response)
        rates = config.get("rates", {}).get(adapter.model_id, {})
        estimated = None
        if not error and {"input", "output"} <= rates.keys() and None not in (response.input_tokens, response.output_tokens):
            estimated = (response.input_tokens * rates["input"] + response.output_tokens * rates["output"]) / 1e6
        return {
            "task_id": task.task_id, "model": adapter.model_id, "difficulty": task.difficulty,
            "task_type": task.task_type, "knobs": task.knobs, "image": task.image_path,
            "question": task.question, "truth": task.answer, "unit": task.unit, "tolerance": task.tolerance,
            "reply": response.text, "provider_error": error, "cached": hit, "estimated_cost_usd": estimated,
            "estimated_new_cost_usd": 0 if hit else estimated, "input_tokens": response.input_tokens,
            "output_tokens": response.output_tokens, **score(task, response.text),
        }

    try:
        for identifier in dict.fromkeys(selected):
            try:
                adapter = adapter_for(identifier, config)
            except ImportError:
                skipped.append(f"{identifier} skipped. Install API dependencies with pip install -e .[api].")
                continue
            if isinstance(adapter, str):
                skipped.append(adapter)
            elif adapter.model_id not in adapters:
                adapters[adapter.model_id] = adapter
            else:
                await adapter.close()
        for adapter in extra or []:
            adapters[adapter.model_id] = adapter
        if not adapters:
            return {"rows": [], "skipped": skipped, "output": None}
        rows = await asyncio.gather(*(one(adapter, task) for adapter in adapters.values() for task in tasks))
    finally:
        await asyncio.gather(*(adapter.close() for adapter in adapters.values()), return_exceptions=True)
    with tempfile.TemporaryDirectory(prefix=".gf-", dir=output.parent) as temporary:
        stage = Path(temporary) / "run"
        stage.mkdir()
        try:
            location = os.path.relpath(dataset, start=output)
        except ValueError:  # Windows paths on different volumes
            location = str(dataset)
        write_json(stage / "run.json", {
            "dataset": location, "dataset_id": manifest["dataset_id"],
            "count": len(tasks), "models": list(adapters), "skipped": skipped, "rejection": manifest["rejection"],
        })
        with (stage / "responses.jsonl").open("w", encoding="utf-8") as file:
            for row in rows:
                file.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
        stage.rename(output)
    return {"rows": rows, "skipped": skipped, "output": output}
