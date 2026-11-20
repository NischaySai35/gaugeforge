import numpy as np

from .spec import GaugeSpec, PanelSpec, TaskType

# Minimum, maximum, major tick interval, unit.
PRESSURE = [(0, 1, .2, "MPa"), (0, 1.6, .4, "MPa"), (0, 4, 1, "bar"),
            (0, 6, 1, "bar"), (0, 10, 2, "bar"), (0, 16, 4, "bar"),
            (0, 25, 5, "bar"), (0, 100, 20, "psi"), (0, 160, 40, "psi"),
            (0, 250, 50, "kPa"), (20, 120, 20, "psi")]
TEMPERATURE = [(-40, 120, 40, "°C"), (0, 160, 40, "°C"), (20, 120, 20, "°C")]


def sample(seed: int, kind: TaskType, difficulty: int, count: int | None = None,
           positive: bool | None = None, distractor: float | None = None) -> PanelSpec:
    rng = np.random.default_rng(seed)
    count = count if count is not None else (int(rng.integers(2, 5)) if kind == "compare_panel" else 1)
    if not 1 <= count <= 6 or (kind == "compare_panel" and count < 2):
        raise ValueError("Panels allow 1–6 gauges and comparisons require at least two")
    gauges = []
    for index in range(count):
        scales = [item for item in PRESSURE if item[3] != "kPa"] if kind == "unit_convert" and index == 0 else PRESSURE + TEMPERATURE
        lo, hi, major, unit = scales[int(rng.integers(len(scales)))]
        divisions = 4 if major == .4 else 5
        minor = major / divisions
        ticks = round((hi - lo) / minor)
        steps = int(rng.integers(2, ticks * 2 - 1))
        red = round(hi - major * int(rng.integers(1, 3)), 8)
        if kind == "red_zone" and index == 0 and positive is not None:
            boundary = round((red - lo) / (minor / 2))
            margin = 2 if difficulty == 5 else 3
            steps = int(rng.integers(boundary + margin, ticks * 2 - 1) if positive
                        else rng.integers(2, boundary - margin + 1))
        value = round(lo + steps * minor / 2, 8)
        setpoint = round(lo + int(rng.integers(1, round((hi - lo) / major))) * major, 8)
        digital = None
        if kind == "display_mismatch" and index == 0:
            agree = bool(rng.integers(2)) if positive is None else positive
            sign = 1 if value < (lo + hi) / 2 else -1
            digital = round(value + sign * minor * (0.5 if agree else 2.5), 3)
        hold = None
        if (difficulty >= 3 if distractor is None else rng.random() < distractor):
            offset = max(2 * minor, (hi - lo) * .18)
            hold = round(value + (offset if value < (hi + lo) / 2 else -offset), 8)
        gauges.append(GaugeSpec(
            seed=int(rng.integers(2**32)), vmin=lo, vmax=hi, major_step=major,
            minor_divisions=divisions, unit=unit, label="TEMPERATURE" if unit == "°C" else "PRESSURE",
            sweep_deg=int(rng.choice([180, 240, 270])), clockwise=bool(rng.random() > .20),
            red_zone_from=red, setpoint=setpoint if kind == "setpoint_delta" and index == 0 else None,
            maxhold_pointer=hold, needle_value=value, face_style=str(rng.choice(["ivory", "white", "silver"])),
            has_digital_display=digital is not None, digital_value=digital,
        ))
    return PanelSpec(gauges=gauges, columns=count if count <= 3 else (2 if count == 4 else 3))
