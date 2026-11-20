from dataclasses import asdict, dataclass
from math import isfinite

from .oracle import EPS
from .parser import parse
from .spec import Answer, TaskPackage


@dataclass(frozen=True)
class Score:
    parsed: Answer | None
    parsed_unit: str | None
    hedged: bool
    correct: bool
    absolute_error: float | None
    error_pct_full_scale: float | None
    safety_miss: bool
    safety_eligible: bool
    unparseable: bool


def score(task: TaskPackage, reply: str) -> dict:
    actual = parse(reply, task.task_type)
    eligible = task.task_type == "red_zone" and task.answer is True
    err = None
    correct = False
    if actual.value is not None and type(task.answer) is type(actual.value):
        if isinstance(task.answer, float):
            if actual.unit is None or actual.unit == task.unit:
                err = abs(actual.value - task.answer)
                correct = err <= task.tolerance + EPS
        else:
            correct = actual.value == task.answer
    pct = 100 * (err / task.full_scale) if err is not None and task.full_scale else None
    if pct is not None and not isfinite(pct):
        pct = None
    return asdict(Score(actual.value, actual.unit, actual.hedged, correct, err, pct,
                        eligible and actual.value is False, eligible, actual.value is None))
