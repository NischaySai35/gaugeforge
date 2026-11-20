"""Image-based checks. The detector gets the scale geometry but no reference needle angle."""

from dataclasses import dataclass
import cv2
import numpy as np
from PIL import Image

from .augment import CameraFrame
from .oracle import angle, angle_distance, red_distance
from .render2d import Geometry, polar
from .spec import PanelSpec, TaskType

ANGLES = np.arange(0, 360, .5)
RADII = np.linspace(.27, .71, 30)
RAY_X = np.cos(np.deg2rad(ANGLES))[:, None] * RADII
RAY_Y = np.sin(np.deg2rad(ANGLES))[:, None] * RADII


@dataclass(frozen=True)
class Detection:
    angle: float
    contrast: float


def detect_needle(rgb: np.ndarray, cx: float, cy: float, radius: float) -> Detection:
    def rays(offset: int):
        x = (cx + radius * np.roll(RAY_X, offset, axis=0)).astype(np.float32)
        y = (cy + radius * np.roll(RAY_Y, offset, axis=0)).astype(np.float32)
        return cv2.remap(rgb, x, y, cv2.INTER_LINEAR).astype(np.float32)

    pixels = rays(0)
    surrounding = (rays(16) + rays(-16)) / 2
    # Tick numbers and highlights are intermittent. A needle is dark blue
    # against both sides over most of a ray and has sustained radial support.
    contrast = (surrounding - pixels).mean(axis=2)
    blue = pixels[:, :, 2] - pixels[:, :, 0]
    scores = np.percentile(np.minimum(contrast, blue * 5), 40, axis=1)
    index = int(np.argmax(scores))
    return Detection(float(ANGLES[index]), float(scores[index]))


def validate_render(clean: Image.Image, frame: CameraFrame, panel: PanelSpec,
                    geometries: list[Geometry], kind: TaskType, difficulty: int) -> dict:
    original = np.asarray(clean)
    photographed = np.asarray(frame.image)
    unwarped = cv2.warpPerspective(photographed, np.linalg.inv(frame.transform), clean.size)
    errors: list[str] = []
    readings = []

    def project(coords):
        return cv2.perspectiveTransform(np.array([coords], dtype=np.float32), frame.transform)[0]

    relevant = len(panel.gauges) if kind == "compare_panel" else 1
    for index, (gauge, geo) in enumerate(zip(panel.gauges, geometries)):
        name = panel.gauge_ids[index]
        before = detect_needle(original, geo.cx, geo.cy, geo.radius)
        before_error = angle_distance(before.angle, geo.needle_angle)
        if before_error > 2.0 or before.contrast < 30:
            errors.append(f"{name}: clean needle cross-check")
        after = detect_needle(unwarped, geo.cx, geo.cy, geo.radius)
        after_error = angle_distance(after.angle, geo.needle_angle)
        interval = gauge.sweep_deg * gauge.minor / gauge.span
        theta = geo.needle_angle
        tick_gaps = []
        for tick in range(round(gauge.span / gauge.minor)):
            tick_theta = angle(gauge, gauge.vmin + tick * gauge.minor)
            first, second = project([
                polar(geo.cx, geo.cy, geo.radius * .91, tick_theta),
                polar(geo.cx, geo.cy, geo.radius * .91, tick_theta + (interval if gauge.clockwise else -interval)),
            ])
            tick_gaps.append(float(np.linalg.norm(second - first)))
        gap = min(tick_gaps)
        tip, root = project([polar(geo.cx, geo.cy, geo.radius * .805, theta), (geo.cx, geo.cy)])
        height, width = frame.occluded.shape

        def covered(point):
            x, y = np.rint(point).astype(int)
            return not (0 <= x < width and 0 <= y < height) or bool(frame.occluded[y, x])

        occluded_shaft = sum(covered(root + fraction * (tip - root)) for fraction in np.linspace(.25, .95, 15))
        if index < relevant:
            if covered(tip) or occluded_shaft > 5:
                errors.append(f"{name}: needle occluded")
            if gap < 4:
                errors.append(f"{name}: final tick spacing below 4 px")
            if after.contrast < 20 or after_error > min(3.5, interval * .48):
                errors.append(f"{name}: final needle is difficult to recover")
            for left, top, right, bottom in (*geo.labels, *((geo.display,) if geo.display else ())):
                interior = [(x, y) for x in np.linspace(left, right, 5) for y in np.linspace(top, bottom, 3)]
                if sum(covered(point) for point in project(interior)) >= 6:
                    errors.append(f"{name}: scale or display text occluded")
                    break
            marker = gauge.setpoint if kind == "setpoint_delta" else (
                gauge.red_zone_from if kind in ("red_zone", "compare_panel") else None
            )
            if marker is not None:
                marker_theta = angle(gauge, marker)
                toward_max = 1 if gauge.clockwise else -1
                offsets = (-1, 0, 1) if kind == "setpoint_delta" else (1, 2, 3)
                marker_points = project([polar(geo.cx, geo.cy, geo.radius * .89, marker_theta + offset * toward_max)
                                         for offset in offsets])
                if any(covered(point) for point in marker_points):
                    errors.append(f"{name}: relevant threshold marker occluded")
            if geo.display:
                l, t, r, b = geo.display
                crop = unwarped[max(t - 2, 0):b + 3, max(l - 2, 0):r + 3].mean(axis=2)
                if float(np.percentile(crop, 90) - np.percentile(crop, 10)) < 34:
                    errors.append(f"{name}: LCD contrast below threshold")
        readings.append({
            "gauge": name, "opencv_angle": before.angle, "angle_error_deg": round(before_error, 3),
            "final_angle_error_deg": round(after_error, 3), "final_contrast": round(after.contrast, 2),
            "min_tick_spacing_px": round(gap, 2), "needle_tip_visible": not covered(tip),
        })
    gauge = panel.gauges[0]
    if kind == "red_zone":
        assert gauge.red_zone_from is not None
        gap = abs(gauge.needle_value - gauge.red_zone_from)
        ambiguous = gap < gauge.minor * .99 if difficulty == 5 else gap <= gauge.minor * 1.01
        if ambiguous:
            errors.append("G1: red boundary ambiguity")
    if kind == "compare_panel":
        ranked = sorted(panel.gauges, key=red_distance)
        winner = ranked[0]
        if any(red_distance(item) - red_distance(winner) <= (
            item.minor / (2 * item.span) + winner.minor / (2 * winner.span) + 1e-9
        ) for item in ranked[1:]):
            errors.append("Panel: closest-gauge result is ambiguous at half-tick precision")
    return {"passed": not errors, "issues": errors, "gauges": readings}
