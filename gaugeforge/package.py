import hashlib
import io
import json
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

from . import __version__
from .augment import PRESETS, augment
from .oracle import reference
from .questions import make_question
from .render2d import render
from .sampler import sample
from .spec import PanelSpec, TASK_TYPES, TaskPackage, TaskType
from .validator import validate_render


def png_bytes(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", compress_level=6)
    return buffer.getvalue()


def capture(panel: PanelSpec, seed: int, kind: TaskType, difficulty: int, knobs: dict):
    clean, geometry = render(panel)
    frame = augment(clean, seed, knobs)
    validation = validate_render(clean, frame, panel, geometry, kind, difficulty)
    return frame.image, validation


def make_task(seed: int, kind: TaskType, difficulty: int, task_id: str = "preview",
              knobs: dict[str, float] | None = None, gauges: int | None = None,
              positive: bool | None = None) -> tuple[TaskPackage, bytes]:
    controls = PRESETS[difficulty] | (knobs or {})
    if controls.keys() != PRESETS[difficulty].keys() or any(not 0 <= value <= 1 for value in controls.values()):
        raise ValueError("Camera controls must use known knobs with intensity in [0, 1]")
    panel = sample(seed, kind, difficulty, gauges, positive, controls["distractor"])
    image, validation = capture(panel, seed, kind, difficulty, controls)
    png = png_bytes(image)
    answer, tolerance, unit, full_scale, explanation = reference(panel, kind)
    return TaskPackage(
        task_id=task_id, seed=seed, task_type=kind, difficulty=difficulty, knobs=controls,
        image_path=f"{task_id}/image.png", image_sha256=hashlib.sha256(png).hexdigest(),
        question=make_question(panel, kind), answer=answer, tolerance=tolerance,
        unit=unit, full_scale=full_scale, answer_explanation=explanation,
        validation=validation, generator_version=__version__, panel=panel,
    ), png


def write_json(path: Path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def generate(destination: Path, n: int, seed: int, levels: tuple[int, ...] = (1, 2, 3, 4, 5),
             kinds: tuple[TaskType, ...] = TASK_TYPES, *, gauges: int | None = None,
             knobs: dict[str, float] | None = None) -> dict:
    if n < 1 or seed < 0 or not levels or not kinds:
        raise ValueError("Provide a positive task count, nonnegative seed, and at least one level and type")
    destination = destination.resolve()
    if destination.exists():
        raise ValueError(f"Dataset already exists at {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    # Rotate types across levels so partial cycles still cover multiple strata.
    cells = [(kinds[index], levels[(row + index) % len(levels)])
             for row in range(len(levels)) for index in range(len(kinds))]
    attempts = Counter()
    rejected = Counter()
    reasons: Counter = Counter()
    with tempfile.TemporaryDirectory(prefix=".gf-", dir=destination.parent) as temporary:
        stage = Path(temporary) / "dataset"
        stage.mkdir()
        entries = []
        for index in range(n):
            kind, level = cells[index % len(cells)]
            positive = (index // len(cells) + level) % 2 == 0
            task_id = f"gf-{index + 1:05d}"
            for _ in range(80):
                attempts[level] += 1
                candidate = int(rng.integers(2**63))
                task, png = make_task(candidate, kind, level, task_id, knobs, gauges, positive)
                if task.validation["passed"]:
                    break
                rejected[level] += 1
                reasons.update(task.validation["issues"])
            else:
                raise RuntimeError(f"Could not produce a solvable {kind} at level {level}: {task.validation['issues']}")
            (stage / task_id).mkdir()
            (stage / task.image_path).write_bytes(png)
            task_payload = (task.model_dump_json(indent=2) + "\n").encode("utf-8")
            (stage / task_id / "task.json").write_bytes(task_payload)
            entries.append({"task_id": task_id, "task": f"{task_id}/task.json", "image": task.image_path,
                            "sha256": task.image_sha256, "task_sha256": hashlib.sha256(task_payload).hexdigest(),
                            "task_type": kind, "difficulty": level})
        dataset_id = hashlib.sha256(json.dumps(entries, sort_keys=True).encode()).hexdigest()
        manifest = {"dataset_id": dataset_id, "generator_version": __version__, "seed": seed, "count": n,
                    "rejection": {level: {"attempted": attempts[level], "rejected": rejected[level],
                                          "rate": rejected[level] / attempts[level] if attempts[level] else None}
                                  for level in levels},
                    "rejection_reasons": dict(reasons), "tasks": entries}
        write_json(stage / "manifest.json", manifest)
        stage.rename(destination)
    return manifest


def load_dataset(root: Path, limit: int | None = None) -> tuple[dict, list[TaskPackage]]:
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    entries = manifest["tasks"]
    fingerprint = hashlib.sha256(json.dumps(entries, sort_keys=True).encode()).hexdigest()
    if fingerprint != manifest["dataset_id"] or len(entries) != manifest["count"]:
        raise ValueError("Dataset manifest fingerprint or count is inconsistent")
    seen = set()
    tasks = []
    for entry in entries[:limit]:
        task_id = entry["task_id"]
        if task_id in seen or not task_id.startswith("gf-") or not task_id[3:].isascii() or not task_id[3:].isdigit():
            raise ValueError(f"Invalid or duplicate task ID: {task_id}")
        seen.add(task_id)
        payload = (root / task_id / "task.json").read_bytes()
        if hashlib.sha256(payload).hexdigest() != entry["task_sha256"]:
            raise ValueError(f"Task package hash mismatch: {task_id}")
        task = TaskPackage.model_validate_json(payload)
        if (task.task_id, task.image_path, task.image_sha256, task.task_type, task.difficulty) != (
            task_id, f"{task_id}/image.png", entry["sha256"], entry["task_type"], entry["difficulty"],
        ):
            raise ValueError(f"Task disagrees with manifest: {task_id}")
        tasks.append(task)
    return manifest, tasks


def audit(root: Path) -> tuple[int, list[str]]:
    manifest, tasks = load_dataset(root)
    issues = []
    for task in tasks:
        payload = (root / task.image_path).read_bytes()
        clean, geometry = render(task.panel)
        frame = augment(clean, task.seed, task.knobs)
        replayed = np.asarray(frame.image.convert("RGB"))
        with Image.open(io.BytesIO(payload)) as candidate:
            frame.image = candidate.convert("RGB")
        saved = np.asarray(frame.image)
        checks = validate_render(clean, frame, task.panel, geometry, task.task_type, task.difficulty)
        expected = reference(task.panel, task.task_type)
        observed = (task.answer, task.tolerance, task.unit, task.full_scale, task.answer_explanation)
        if hashlib.sha256(payload).hexdigest() != task.image_sha256:
            issues.append(f"{task.task_id}: saved PNG does not match its recorded hash")
        # Compare decoded pixels: zlib builds differ across platforms, so PNG bytes may not.
        if replayed.shape != saved.shape or not np.array_equal(replayed, saved):
            issues.append(f"{task.task_id}: deterministic pixel replay differs")
        if type(expected[0]) is not type(task.answer) or expected != observed:
            issues.append(f"{task.task_id}: reference differs")
        if task.question != make_question(task.panel, task.task_type):
            issues.append(f"{task.task_id}: question differs")
        if not checks["passed"] or not task.validation["passed"]:
            issues.append(f"{task.task_id}: validation failed {checks['issues']}")
    return manifest["count"], issues
