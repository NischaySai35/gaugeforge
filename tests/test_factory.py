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


def test_audit_accepts_recompressed_png_but_catches_pixel_edits(tmp_path):
    import json
    from PIL import Image

    root = tmp_path / "data"
    manifest = generate(root, 2, 45, (1,))

    def rewrite(task_id, mutate=None, level=6):
        image_path = root / task_id / "image.png"
        with Image.open(image_path) as image:
            image = image.convert("RGB")
        if mutate:
            mutate(image)
        image.save(image_path, format="PNG", compress_level=level)
        digest = sha256(image_path.read_bytes()).hexdigest()
        task_file = root / task_id / "task.json"
        task = json.loads(task_file.read_text(encoding="utf-8"))
        task["image_sha256"] = digest
        payload = (json.dumps(task, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        task_file.write_bytes(payload)
        data = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
        for entry in data["tasks"]:
            if entry["task_id"] == task_id:
                entry["sha256"], entry["task_sha256"] = digest, sha256(payload).hexdigest()
        data["dataset_id"] = sha256(json.dumps(data["tasks"], sort_keys=True).encode()).hexdigest()
        (root / "manifest.json").write_text(json.dumps(data, indent=2), encoding="utf-8")

    first, second = (entry["task_id"] for entry in manifest["tasks"])
    rewrite(first, level=1)  # different zlib bytes, identical pixels
    assert audit(root) == (2, [])
    rewrite(second, lambda image: image.putpixel((5, 5), (255, 0, 255)))
    assert audit(root)[1] == [f"{second}: deterministic pixel replay differs"]


def test_opencv_cross_check_rejects_misdrawn_needle():
    panel = sample(45, "exact_read", 1)
    gauge = panel.gauges[0]
    moved = gauge.needle_value + gauge.minor * 3 if gauge.needle_value + gauge.minor * 3 <= gauge.vmax \
        else gauge.needle_value - gauge.minor * 3
    misdrawn = panel.model_copy(update={"gauges": [gauge.model_copy(update={"needle_value": moved})]})
    _, geometry = render(panel)
    clean, _ = render(misdrawn)
    frame = augment(clean, 45, PRESETS[1])
    checked = validate_render(clean, frame, panel, geometry, "exact_read", 1)
    assert "G1: clean needle cross-check" in checked["issues"]


def test_display_agreement_boundary_is_one_minor_tick():
    panel = sample(9, "display_mismatch", 1)
    gauge = panel.gauges[0]

    def verdict(ticks):
        shifted = gauge.model_copy(update={"digital_value": gauge.needle_value + ticks * gauge.minor})
        return reference(panel.model_copy(update={"gauges": [shifted]}), "display_mismatch")[0]

    assert verdict(1.0) is True and verdict(-1.0) is True
    assert verdict(1.5) is False and verdict(-1.5) is False


def test_validator_rejects_needle_near_red_boundary():
    panel = sample(21, "red_zone", 2, positive=True)
    gauge = panel.gauges[0]
    edge = gauge.model_copy(update={"needle_value": gauge.red_zone_from + gauge.minor / 2})
    panel = panel.model_copy(update={"gauges": [edge]})
    clean, geometry = render(panel)
    frame = augment(clean, 21, PRESETS[1])
    assert "G1: red boundary ambiguity" in validate_render(clean, frame, panel, geometry, "red_zone", 2)["issues"]
