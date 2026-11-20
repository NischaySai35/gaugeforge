from .oracle import reference
from .spec import PanelSpec, TaskType


def make_question(panel: PanelSpec, kind: TaskType) -> str:
    target = " on G1" if len(panel.gauges) > 1 else ""
    gauge = panel.gauges[0]
    questions = {
        "exact_read": f"What value does the main needle{target} show in {gauge.unit}?",
        "red_zone": f"Is the main needle{target} in the red danger zone?",
        "compare_panel": (
            "Which gauge is closest to the start of its red danger zone? Compare the absolute "
            "distance from each main needle to that boundary as a fraction of its own full scale."
        ),
        "setpoint_delta": (
            f"In {gauge.unit}, what is the main reading{target} minus the orange setpoint? "
            "Use a positive value above the marker and a negative value below it."
        ),
        "unit_convert": f"Report the main needle reading{target} in kPa.",
        "display_mismatch": f"Does the digital display{target} agree with the main needle within one minor tick (inclusive)?",
    }
    answer, *_ = reference(panel, kind)
    form = "YES or NO" if isinstance(answer, bool) else "a gauge ID such as G1" if isinstance(answer, str) else "a number"
    return f"{questions[kind]} Use the thick dark needle. Reply with ANSWER: <value>, using {form}."
