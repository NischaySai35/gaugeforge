"""Optional Blender preview. Run through Blender, using GaugeForge's Python for the oracle."""

import argparse
import hashlib
import json
import math
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve()
ROOT = SCRIPT.parents[1]
SCALE = 150


def prepare(spec: Path, directory: Path):
    # Blender's bundled interpreter need not have Pillow or Pydantic installed.
    from gaugeforge import __version__
    from gaugeforge.augment import PRESETS
    from gaugeforge.oracle import angle, reference
    from gaugeforge.package import write_json
    from gaugeforge.questions import make_question
    from gaugeforge.render2d import render
    from gaugeforge.spec import GaugeSpec, PanelSpec, TaskPackage

    payload = json.loads(spec.read_text(encoding="utf-8"))
    if "panel" in payload:
        task = TaskPackage.model_validate(payload)
        panel, kind, seed, level = task.panel, task.task_type, task.seed, task.difficulty
    else:
        panel = PanelSpec.model_validate(payload) if "gauges" in payload else PanelSpec(
            gauges=[GaugeSpec.model_validate(payload)], columns=1,
        )
        kind, seed, level = "exact_read", panel.gauges[0].seed, 1
    image, geometry = render(panel, draw_pointers=False)
    image.save(directory / "face.png")
    answer, tolerance, unit, scale, explanation = reference(panel, kind)
    task = TaskPackage(
        task_id="gf-3d-preview", seed=seed, task_type=kind, difficulty=level,
        knobs=PRESETS[1].copy(), image_path="gf-3d-preview/image.png", image_sha256="pending",
        question=make_question(panel, kind), answer=answer, tolerance=tolerance, unit=unit, full_scale=scale,
        answer_explanation=explanation,
        validation={"passed": False, "issues": ["3D preview pending independent pixel validation"], "gauges": []},
        generator_version=f"{__version__}-blender", panel=panel,
    )
    write_json(directory / "task.json", task.model_dump(mode="json"))
    write_json(directory / "scene.json", {
        "width": image.width, "height": image.height, "seed": seed,
        "gauges": [{"x": geo.cx, "y": geo.cy, "radius": geo.radius, "main": geo.needle_angle,
                    "drag": angle(gauge, gauge.maxhold_pointer) if gauge.maxhold_pointer is not None else None}
                   for gauge, geo in zip(panel.gauges, geometry)],
    })


def scene(directory: Path, output: Path):
    import bpy
    from mathutils import Matrix, Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    spec = json.loads((directory / "scene.json").read_text(encoding="utf-8"))
    width, height = spec["width"], spec["height"]
    rng = random.Random(spec["seed"])

    def material(name, color, metal=0):
        item = bpy.data.materials.new(name)
        item.use_nodes = True
        node = item.node_tree.nodes.get("Principled BSDF")
        node.inputs["Base Color"].default_value = (*color, 1)
        node.inputs["Metallic"].default_value = metal
        node.inputs["Roughness"].default_value = .36
        return item

    def mesh(name, points, surface):
        data = bpy.data.meshes.new(name)
        data.from_pydata(points, [], [tuple(reversed(range(len(points))))])
        data.update()
        obj = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(surface)
        return obj

    plate = material("Panel paint", (.055, .08, .096), .48)
    bezel = material("Brushed steel", (.28, .33, .36), .79)
    dark = material("Main needle", (.012, .038, .063), .19)
    red = material("Drag pointer", (.38, .035, .026), .30)
    texture = material("Printed instrument faces", (.8, .8, .8))
    nodes = texture.node_tree.nodes
    printed = nodes.new("ShaderNodeTexImage")
    printed.image = bpy.data.images.load(str(directory / "face.png"))
    principled = nodes.get("Principled BSDF")
    principled.inputs["Roughness"].default_value = .74
    texture.node_tree.links.new(printed.outputs["Color"], principled.inputs["Base Color"])
    texture.node_tree.links.new(printed.outputs["Color"], principled.inputs["Emission Color"])
    principled.inputs["Emission Strength"].default_value = .25
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, -.095))
    base = bpy.context.object
    base.scale = (width / SCALE / 2 + .025, height / SCALE / 2 + .025, .09)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    edge = base.modifiers.new("Rolled edge", "BEVEL")
    edge.width, edge.segments = .035, 4
    base.data.materials.append(plate)
    bpy.ops.mesh.primitive_plane_add(size=2)
    face = bpy.context.object
    face.scale = (width / SCALE / 2, height / SCALE / 2, 1)
    face.data.materials.append(texture)

    for gauge in spec["gauges"]:
        x = (gauge["x"] - width / 2) / SCALE
        y = (height / 2 - gauge["y"]) / SCALE
        radius = gauge["radius"] / SCALE
        bpy.ops.mesh.primitive_torus_add(major_segments=96, minor_segments=12, major_radius=radius,
                                        minor_radius=.021, location=(x, y, .017))
        bpy.context.object.data.materials.append(bezel)
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=.055, depth=.028, location=(x, y, .066))
        bpy.context.object.data.materials.append(bezel)
        for name, value, surface, z, half_width in (
            ("Primary needle", gauge["main"], dark, .052, .029),
            ("Drag pointer", gauge["drag"], red, .035, .009),
        ):
            if value is None:
                continue
            dx, dy = math.cos(math.radians(value)), -math.sin(math.radians(value))
            mesh(name, [(x + dx * radius * .81, y + dy * radius * .81, z),
                        (x + dy * half_width, y - dx * half_width, z),
                        (x - dx * radius * .19, y - dy * radius * .19, z),
                        (x - dy * half_width, y + dx * half_width, z)], surface)

    scene = bpy.context.scene
    world = bpy.data.worlds.new("Ambient")
    world.use_nodes = True
    world.node_tree.nodes.get("Background").inputs["Color"].default_value = (.12, .16, .20, 1)
    scene.world = world
    span = max(width, height) / SCALE
    for name, loc, watts, size in (
        ("Key", (-span, span * .5, span * 1.7), rng.uniform(120, 180) * span, span),
        ("Fill", (span * .8, -span * .45, span * 1.3), 80 * span, span * .8),
    ):
        lamp = bpy.data.lights.new(name, "AREA")
        lamp.energy, lamp.shape, lamp.size = watts, "DISK", size
        obj = bpy.data.objects.new(name, lamp)
        bpy.context.collection.objects.link(obj)
        obj.location = loc
        obj.rotation_euler = (-obj.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.object.camera_add(location=(span * rng.uniform(-.27, .27), span * rng.uniform(-.22, .14), span * 2.2))
    camera = bpy.context.object
    back = camera.location.normalized()
    right = Vector((0, 1, 0)).cross(back).normalized()
    up = back.cross(right)
    camera.rotation_euler = Matrix((right, up, back)).transposed().to_euler()
    camera.data.lens = 62
    scene.camera = camera
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.render.resolution_x = round(width * 1.5)
    scene.render.resolution_y = round(height * 1.5)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(output / "image.png")
    bpy.ops.render.render(write_still=True)


def main():
    if sys.argv[1:2] == ["--prepare"]:
        prepare(Path(sys.argv[2]), Path(sys.argv[3]))
        return
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, required=True, help="GaugeSpec, PanelSpec or GaugeForge task.json")
    parser.add_argument("--out", type=Path, default=ROOT / "outputs" / "blender")
    parser.add_argument("--python", default=None, help="Python executable with GaugeForge installed")
    args = parser.parse_args(argv)
    candidates = (ROOT / ".venv" / "Scripts" / "python.exe", ROOT / ".venv" / "bin" / "python")
    python = args.python or next((str(item) for item in candidates if item.is_file()), None)
    python = python or shutil.which("python3") or shutil.which("python")
    if not python:
        parser.error("Pass --python with a Python interpreter that has GaugeForge installed")
    out = args.out.resolve() / "gf-3d-preview"
    if out.exists():
        parser.error(f"Preview already exists at {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        directory = Path(temp)
        subprocess.run([python, str(SCRIPT), "--prepare", str(args.spec.resolve()), temp], cwd=ROOT, check=True)
        stage = directory / out.name
        stage.mkdir()
        scene(directory, stage)
        task = json.loads((directory / "task.json").read_text(encoding="utf-8"))
        task["image_sha256"] = hashlib.sha256((stage / "image.png").read_bytes()).hexdigest()
        (stage / "task.json").write_text(json.dumps(task, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        stage.rename(out)
    print(f"3D preview saved to {out}")


if __name__ == "__main__":
    main()
