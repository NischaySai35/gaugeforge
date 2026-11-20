import math
import re
from dataclasses import dataclass

from .spec import Answer, TaskType

NUMBER = r"[+\-]?(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)(?:e[+\-]?\d+)?"
NUMBER_RE = re.compile(rf"(?<![\w.,])({NUMBER})(?!\d|[.,]\d)", re.I)
RANGE_RE = re.compile(rf"\bbetween\s+({NUMBER})\s*(?:[a-z°]+\s+)?and\s+({NUMBER})", re.I)
UNITS = {"bar": "bar", "psi": "psi", "kpa": "kPa", "mpa": "MPa", "°c": "°C", "celsius": "°C"}
UNIT_RE = re.compile(r"\s*(°\s*c|celsius|bar|psi|kpa|mpa)\b", re.I)


@dataclass(frozen=True)
class Parsed:
    value: Answer | None = None
    unit: str | None = None
    hedged: bool = False


def _boolean(text: str, kind: TaskType) -> Parsed:
    leading = re.match(r"^\s*(yes|no|true|false)\b", text)
    if leading:
        return Parsed(leading[1] in ("yes", "true"))
    if kind == "red_zone":
        negative = r"\b(?:not\s+(?:in\s+)?(?:the\s+)?red(?:\s+danger)?|outside\s+(?:the\s+)?red|safe|below\s+(?:the\s+)?(?:red|danger))\b"
        positive = r"\b(?:in\s+(?:the\s+)?red|red(?:\s+(?:danger\s+)?zone)?|unsafe|danger(?:ous)?)\b"
    else:
        negative = r"\b(?:does\s+not\s+(?:match|agree)|doesn't\s+(?:match|agree)|mismatch(?:es|ed)?|disagree(?:s|d)?|different|outside\s+(?:the\s+)?tolerance)\b"
        positive = r"\b(?:match(?:es|ing)?|agree(?:s|ment)?|within\s+(?:one|a|the)\b)\b"
    stripped, count = re.subn(negative, "", text)
    affirmed = bool(re.search(positive, stripped))
    return Parsed(None if (bool(count) == affirmed) else affirmed)


def _unit_after(text: str) -> str | None:
    match = UNIT_RE.match(text)
    return UNITS[match[1].replace(" ", "").lower()] if match else None


def parse(reply: str, kind: TaskType) -> Parsed:
    text = reply.lower().replace("−", "-").replace("*", "").replace("`", "").strip()
    explicit = re.findall(r"\b(?:final\s+)?answer\s*:\s*([^\n]+)", text)
    if explicit:
        text = explicit[-1].strip()
    if kind in ("red_zone", "display_mismatch"):
        return _boolean(text, kind)
    if kind == "compare_panel":
        gauges = set(re.findall(r"\bg\s*-?\s*(\d+)\b", text))
        return Parsed(f"G{gauges.pop()}") if len(gauges) == 1 else Parsed()
    ranged = RANGE_RE.search(text)
    if ranged:
        first, last = (float(value.replace(",", "")) for value in ranged.groups())
        value = first / 2 + last / 2
        unit = _unit_after(text[ranged.end():]) or _unit_after(text[ranged.end(1):])
        if not math.isfinite(value):
            return Parsed()
        return Parsed(value, unit, True)
    numbers = list(NUMBER_RE.finditer(text))
    if not numbers or (len(numbers) > 1 and not explicit):
        return Parsed()
    match = numbers[0]
    value = float(match[1].replace(",", ""))
    if not math.isfinite(value):
        return Parsed()
    if kind == "setpoint_delta" and value > 0 and not match[1].startswith("+"):
        if re.search(r"\b(below|under|lower)\b", text):
            value = -value
    return Parsed(value, _unit_after(text[match.end():]),
                  bool(re.search(r"\b(?:about|approx(?:imately)?|roughly|around|estimate)\b", text)))
