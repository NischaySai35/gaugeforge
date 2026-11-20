"""Math-only reference answers. No pixels or model responses enter this module."""

from .spec import Answer, GaugeSpec, PanelSpec, TaskType

KPA = {"bar": 100.0, "psi": 6.894757, "MPa": 1000.0, "kPa": 1.0}
EPS = 1e-9


def angle(gauge: GaugeSpec, value: float) -> float:
    """Map fraction of span to the screen angle in degrees, with +y downward."""
    direction = 1 if gauge.clockwise else -1
    return 270 + direction * gauge.sweep_deg * ((value - gauge.vmin) / gauge.span - 0.5)


def angle_distance(first: float, second: float) -> float:
    return abs((first - second + 180) % 360 - 180)


def red_distance(gauge: GaugeSpec) -> float:
    """Absolute distance to the start of the red sector as a fraction of full scale."""
    assert gauge.red_zone_from is not None
    return abs(gauge.red_zone_from - gauge.needle_value) / gauge.span


def reference(panel: PanelSpec, kind: TaskType) -> tuple[Answer, float, str | None, float | None, str]:
    gauge = panel.gauges[0]
    value, minor = gauge.needle_value, gauge.minor
    if kind == "exact_read":
        return value, minor / 2, gauge.unit, gauge.span, f"The rendered needle is at {value:g} {gauge.unit}."
    if kind == "red_zone":
        assert gauge.red_zone_from is not None
        return value >= gauge.red_zone_from, 0, None, None, (
            f"The needle is at {value:g} {gauge.unit}. Red starts at {gauge.red_zone_from:g} {gauge.unit}."
        )
    if kind == "compare_panel":
        distances = [red_distance(item) for item in panel.gauges]
        winner = min(range(len(distances)), key=distances.__getitem__)
        detail = ", ".join(f"{name} {distance:.1%}" for name, distance in zip(panel.gauge_ids, distances))
        return panel.gauge_ids[winner], 0, None, None, f"Distances to the start of red as shares of span are {detail}."
    if kind == "setpoint_delta":
        assert gauge.setpoint is not None
        return round(value - gauge.setpoint, 10), minor / 2, gauge.unit, gauge.span, (
            f"Needle {value:g} minus setpoint {gauge.setpoint:g}, in {gauge.unit}."
        )
    if kind == "unit_convert":
        factor = KPA[gauge.unit]
        return value * factor, minor * factor / 2, "kPa", gauge.span * factor, (
            f"Multiply {value:g} {gauge.unit} by {factor:g} kPa per {gauge.unit}."
        )
    assert gauge.digital_value is not None
    gap = abs(gauge.digital_value - value)
    return gap <= minor + EPS, 0, None, None, (
        f"The digital reading is {gauge.digital_value:g} and the needle is {value:g} {gauge.unit}. "
        f"The absolute difference is {gap:g} against a {minor:g} minor tick interval."
    )
