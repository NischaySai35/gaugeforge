import pytest

from gaugeforge.package import make_task
from gaugeforge.parser import Parsed, parse
from gaugeforge.scorer import score


@pytest.mark.parametrize(("reply", "kind", "expected"), [
    ("\n**ANSWER: −12.5 °C**", "exact_read", Parsed(-12.5, "°C")),
    ("I see about 1,275.5 kPa.", "unit_convert", Parsed(1275.5, "kPa", True)),
    ("between 6 and 7 bar", "exact_read", Parsed(6.5, "bar", True)),
    ("ANSWER: 6.", "exact_read", Parsed(6.0)),
    ("About 4 psi below the marker.", "setpoint_delta", Parsed(-4.0, "psi", True)),
    ("The closest gauge is G-2.", "compare_panel", Parsed("G2")),
    ("I considered G1.\nFinal answer: G2", "compare_panel", Parsed("G2")),
    ("The needle is not in the red zone.", "red_zone", Parsed(False)),
    ("Looks SAFE.", "red_zone", Parsed(False)),
    ("The needle is unsafe.", "red_zone", Parsed(True)),
    ("The display does not agree with the dial.", "display_mismatch", Parsed(False)),
    ("I'm unsure whether G1 or G2 is closer.", "compare_panel", Parsed()),
    ("1e999 bar", "exact_read", Parsed()),
    ("It might be 8, or 9.", "exact_read", Parsed()),
])
def test_free_text(reply, kind, expected):
    assert parse(reply, kind) == expected


def test_tolerance_is_inclusive_and_wrong_unit_fails():
    task, _ = make_task(12, "exact_read", 1)
    answer = task.answer + task.tolerance
    assert score(task, f"ANSWER: {answer:.10g} {task.unit}")["correct"]
    far = score(task, f"ANSWER: {answer + task.tolerance / 4:.10g}")
    assert not far["correct"]
    assert far["error_pct_full_scale"] > 0
    other_unit = "bar" if task.unit != "bar" else "psi"
    assert not score(task, f"ANSWER: {task.answer} {other_unit}")["correct"]


def test_explicit_safe_is_a_miss_and_empty_reply_is_unparseable():
    task, _ = make_task(12, "red_zone", 1, positive=True)
    assert score(task, "SAFE")["safety_miss"]
    assert not score(task, "")["safety_miss"]
    assert score(task, "")["unparseable"]


def test_parser_uses_the_last_explicit_answer():
    from gaugeforge.parser import parse

    reply = "First guess ANSWER: 5\nLooking again at the minor ticks...\nANSWER: 7.5"
    assert parse(reply, "exact_read").value == 7.5
