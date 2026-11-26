# REUSE-CHECKED: mutation|mutant -> no existing mutation tooling in the repo; reuses pytest and `gaugeforge validate`.
"""Mutation testing for GaugeForge's answer key, scorer, parser, renderer and validator.

Each mutant deliberately breaks one rule in a temporary copy of the package. A mutant is
KILLED when the unit tests fail or `gaugeforge validate` rejects the committed examples.
A SURVIVED mutant means the checks could not tell the broken implementation apart.

    python scripts/mutation_test.py            # writes docs/validation/mutation_report.{md,json}
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

MUTANTS = [
    ("oracle", "psi conversion factor off by 0.1%", "gaugeforge/oracle.py", '"psi": 6.894757', '"psi": 6.9'),
    ("oracle", "red-zone comparison inverted", "gaugeforge/oracle.py",
     "return value >= gauge.red_zone_from, 0", "return value <= gauge.red_zone_from, 0"),
    ("oracle", "exact-read tolerance doubled", "gaugeforge/oracle.py",
     'return value, minor / 2, gauge.unit', 'return value, minor, gauge.unit'),
    ("oracle", "panel winner picks farthest gauge", "gaugeforge/oracle.py",
     "winner = min(range(len(distances))", "winner = max(range(len(distances))"),
    ("oracle", "setpoint delta sign flipped", "gaugeforge/oracle.py",
     "round(value - gauge.setpoint, 10)", "round(gauge.setpoint - value, 10)"),
    ("oracle", "display agreement allows two ticks", "gaugeforge/oracle.py",
     "gap <= minor + EPS", "gap <= 2 * minor + EPS"),
    ("oracle", "value-to-angle direction reversed", "gaugeforge/oracle.py",
     "direction = 1 if gauge.clockwise else -1", "direction = -1 if gauge.clockwise else 1"),
    ("scorer", "numeric tolerance doubled", "gaugeforge/scorer.py",
     "correct = err <= task.tolerance + EPS", "correct = err <= 2 * task.tolerance + EPS"),
    ("scorer", "unit mismatch ignored", "gaugeforge/scorer.py",
     "if actual.unit is None or actual.unit == task.unit:", "if True:"),
    ("scorer", "safety miss counts YES instead of NO", "gaugeforge/scorer.py",
     "eligible and actual.value is False", "eligible and actual.value is True"),
    ("parser", "'below' no longer negates setpoint delta", "gaugeforge/parser.py",
     r're.search(r"\b(below|under|lower)\b", text)', "False"),
    ("parser", "last explicit ANSWER line ignored", "gaugeforge/parser.py",
     "text = explicit[-1].strip()", "text = explicit[0].strip()"),
    ("renderer", "needle drawn 4 degrees off", "gaugeforge/render2d.py",
     "theta = angle(gauge, gauge.needle_value)\n", "theta = angle(gauge, gauge.needle_value) + 4\n"),
    ("validator", "OpenCV clean cross-check disabled", "gaugeforge/validator.py",
     "if before_error > 2.0 or before.contrast < 30:", "if before.contrast < 0:"),
    ("validator", "needle occlusion check disabled", "gaugeforge/validator.py",
     "if covered(tip) or occluded_shaft > 5:", "if False:"),
    ("validator", "red-boundary ambiguity filter disabled", "gaugeforge/validator.py",
     "if ambiguous:", "if False:"),
]


def run(cmd, cwd, env):
    start = time.time()
    result = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=900)
    return result.returncode, (result.stdout + result.stderr).strip().splitlines()[-3:], time.time() - start


def main():
    results = []
    for area, name, rel, old, new in MUTANTS:
        with tempfile.TemporaryDirectory(prefix="gf-mutant-") as tmp:
            tmp = Path(tmp)
            for item in ("gaugeforge", "tests", "examples", "pyproject.toml", "config.yaml"):
                source = ROOT / item
                (shutil.copytree if source.is_dir() else shutil.copy)(source, tmp / item)
            target = tmp / rel
            text = target.read_text(encoding="utf-8")
            if text.count(old) != 1:
                raise SystemExit(f"Mutation anchor for '{name}' matched {text.count(old)} times")
            target.write_text(text.replace(old, new), encoding="utf-8")
            env = os.environ | {"PYTHONPATH": str(tmp), "PYTHONDONTWRITEBYTECODE": "1"}
            where = subprocess.run([sys.executable, "-c", "import gaugeforge;print(gaugeforge.__file__)"],
                                   cwd=tmp, env=env, capture_output=True, text=True).stdout
            assert str(tmp) in where, f"mutant copy not imported: {where}"
            tests_rc, tests_tail, tests_s = run([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider"], tmp, env)
            val_rc, val_tail, val_s = run([sys.executable, "-m", "gaugeforge.cli", "validate", "examples/tasks"], tmp, env)
        killers = [label for label, rc in (("unit tests", tests_rc), ("validate", val_rc)) if rc != 0]
        row = {"area": area, "mutant": name, "file": rel, "killed": bool(killers), "killed_by": killers,
               "tests_tail": tests_tail, "validate_tail": val_tail, "seconds": round(tests_s + val_s, 1)}
        results.append(row)
        print(f"{'KILLED  ' if killers else 'SURVIVED'} {area:9} {name} {killers}", flush=True)
    killed = sum(row["killed"] for row in results)
    out = ROOT / "docs" / "validation"
    out.mkdir(parents=True, exist_ok=True)
    (out / "mutation_report.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    lines = ["# Mutation testing", "",
             f"**{killed}/{len(results)} mutants killed.** Each mutant breaks one rule in a temporary copy of the "
             "package. It counts as killed when `pytest` fails or `gaugeforge validate examples/tasks` rejects the "
             "committed task packages. Reproduce with `python scripts/mutation_test.py`.", "",
             "| Area | Deliberate bug | Killed | Caught by |", "|---|---|:---:|---|"]
    lines += [f"| {row['area']} | {row['mutant']} | {'yes' if row['killed'] else '**no**'} | "
              f"{', '.join(row['killed_by']) or '—'} |" for row in results]
    (out / "mutation_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{killed}/{len(results)} killed")
    return 0 if killed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
