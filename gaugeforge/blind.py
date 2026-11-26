# REUSE-CHECKED: blind|export|replay|import -> no existing export or offline-reply path; evaluate.run() is reused for scoring.
"""Blind answer sheets for models that are run by hand, such as a chat or coding assistant.

``export_blind`` copies only images and questions into a separate folder, so whoever
answers never has the reference key on disk next to the images. ``ReplayAdapter``
feeds the recorded replies back through the normal evaluate and score path.
"""
import hashlib
import json
import shutil
from collections import defaultdict
from pathlib import Path

import numpy as np

from .models.base import Response
from .package import load_dataset, write_json


def export_blind(dataset: Path, out: Path, n: int, seed: int = 0) -> list[dict]:
    """Copy a stratified sample of n tasks (balanced over type x difficulty) without answers."""
    out = out.resolve()
    if out.exists():
        raise ValueError(f"Blind sheet already exists at {out}")
    manifest, tasks = load_dataset(dataset)
    strata = defaultdict(list)
    for task in tasks:
        strata[(task.task_type, task.difficulty)].append(task)
    rng = np.random.default_rng(seed)
    for group in strata.values():
        rng.shuffle(group)
    chosen, keys = [], sorted(strata)
    while len(chosen) < min(n, len(tasks)):
        for key in keys:
            if strata[key] and len(chosen) < n:
                chosen.append(strata[key].pop())
    chosen.sort(key=lambda task: task.task_id)
    (out / "images").mkdir(parents=True)
    rows = []
    for task in chosen:
        shutil.copyfile(dataset / task.image_path, out / "images" / f"{task.task_id}.png")
        rows.append({"task_id": task.task_id, "image": f"images/{task.task_id}.png", "question": task.question})
    with (out / "questions.jsonl").open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
    write_json(out / "sheet.json", {"dataset_id": manifest["dataset_id"], "count": len(rows), "seed": seed,
                                   "instructions": "Answer each question from its image only. Write one JSON "
                                                   "line per task to replies.jsonl: {\"task_id\": ..., \"reply\": ...}"})
    return rows


def read_replies(path: Path) -> dict[str, str]:
    replies = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row.get("task_id"), str) or not isinstance(row.get("reply"), str):
            raise ValueError(f"{path}:{number} needs string task_id and reply fields")
        if row["task_id"] in replies:
            raise ValueError(f"{path}:{number} repeats {row['task_id']}")
        replies[row["task_id"]] = row["reply"]
    if not replies:
        raise ValueError(f"No replies found in {path}")
    return replies


class ReplayAdapter:
    """Returns replies recorded offline, keyed by task ID (the image's folder name)."""

    def __init__(self, model_id: str, replies: dict[str, str]):
        self.model_id = model_id
        self.replies = replies
        # Part of the response-cache key, so edited reply files are never served stale.
        self.base_url = "replay:" + hashlib.sha256(json.dumps(replies, sort_keys=True).encode()).hexdigest()

    async def answer(self, image_path: Path, question: str) -> Response:
        return Response(self.replies[image_path.parent.name])

    async def close(self) -> None:
        return None
