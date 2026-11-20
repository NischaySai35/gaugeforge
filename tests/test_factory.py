from hashlib import sha256

import numpy as np
import pytest

from gaugeforge.augment import PRESETS, augment
from gaugeforge.oracle import KPA, angle, reference
from gaugeforge.package import audit, generate, load_dataset, make_task
from gaugeforge.render2d import polar, render
from gaugeforge.sampler import sample
from gaugeforge.spec import TASK_TYPES
from gaugeforge.validator import validate_render


@pytest.mark.parametrize("kind", TASK_TYPES)
def test_seed_reproduces_package_and_png(kind):
    task, first = make_task(12, kind, 3)
    repeated, second = make_task(12, kind, 3)
    assert task == repeated
    assert sha256(first).hexdigest() == sha256(second).hexdigest() == task.image_sha256
    assert f"{task.answer}" not in task.question or isinstance(task.answer, str)


def test_oracle_handles_reverse_scale_and_conversion():
    panel = sample(7, "unit_convert", 1)
    gauge = panel.gauges[0]
    for unit, expected in (("psi", 6.894757), ("bar", 100), ("MPa", 1000)):
        updated = gauge.model_copy(update={"unit": unit, "clockwise": False, "vmin": -10.0, "vmax": 10.0,
                                           "needle_value": 4.0, "major_step": 5.0})
        converted, tolerance, _, scale, _ = reference(panel.model_copy(update={"gauges": [updated]}), "unit_convert")
        assert converted == pytest.approx(4 * expected)
        assert tolerance == pytest.approx(updated.minor / 2 * expected)
        assert scale == pytest.approx(20 * expected)
        assert angle(updated, -10) == 270 + updated.sweep_deg / 2
        assert angle(updated, 10) == 270 - updated.sweep_deg / 2
        assert KPA[unit] == expected


def test_validator_rejects_occluded_tip():
    panel = sample(45, "exact_read", 1)
    clean, geometry = render(panel)
    frame = augment(clean, 45, PRESETS[1])
    assert validate_render(clean, frame, panel, geometry, "exact_read", 1)["passed"]
    dial = geometry[0]
    x, y = np.rint(polar(dial.cx, dial.cy, dial.radius * .805, dial.needle_angle)).astype(int)
    frame.occluded[y - 4:y + 5, x - 4:x + 5] = 1
    checked = validate_render(clean, frame, panel, geometry, "exact_read", 1)
    assert checked["issues"] == ["G1: needle occluded"]
    assert not checked["gauges"][0]["needle_tip_visible"]


def test_manifest_and_task_integrity(tmp_path):
    root = tmp_path / "data"
    manifest = generate(root, 6, 45, (1,))
    assert manifest["count"] == 6
    assert audit(root) == (6, [])
    package = root / manifest["tasks"][0]["task"]
    package.write_bytes(package.read_bytes() + b" ")
    with pytest.raises(ValueError, match="package hash mismatch"):
        load_dataset(root)
