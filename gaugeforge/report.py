import json
import shutil
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from .package import write_json

PALETTE = ["#5cd8bc", "#ffb86e", "#a9abfa", "#ed828d", "#62bff2", "#d9db88"]


def load_run(path: Path) -> tuple[dict, list[dict]]:
    meta = json.loads((path / "run.json").read_text(encoding="utf-8"))
    with (path / "responses.jsonl").open(encoding="utf-8") as file:
        rows = [json.loads(line) for line in file if line.strip()]
    return meta, rows


def metrics(rows: list[dict]) -> dict:
    count = len(rows)
    red = sum(row["safety_eligible"] for row in rows)
    misses = sum(row["safety_miss"] for row in rows)
    red_accuracy = sum(row["safety_eligible"] and row["correct"] for row in rows)
    errors = [row["error_pct_full_scale"] for row in rows if row["error_pct_full_scale"] is not None]
    cost = [row["estimated_new_cost_usd"] for row in rows if row["estimated_new_cost_usd"] is not None]
    return {
        "tasks": count, "accuracy": sum(row["correct"] for row in rows) / count if count else None,
        "mae_pct_full_scale": sum(errors) / len(errors) if errors else None,
        "numeric_scored": len(errors), "safety_misses": misses, "red_tasks": red,
        "safety_miss_rate": misses / red if red else None, "red_detection_rate": red_accuracy / red if red else None,
        "unparseable": sum(row["unparseable"] and not row["provider_error"] for row in rows),
        "provider_errors": sum(bool(row["provider_error"]) for row in rows),
        "hedged": sum(row["hedged"] for row in rows), "cached": sum(row["cached"] for row in rows),
        "input_tokens": sum(row["input_tokens"] or 0 for row in rows),
        "output_tokens": sum(row["output_tokens"] or 0 for row in rows),
        "estimated_new_cost_usd": sum(cost) if cost else None,
    }


def group(rows, field):
    return {key: metrics([row for row in rows if row[field] == key])
            for key in sorted({row[field] for row in rows})}


def breakdown(rows):
    result = {}
    for model, model_metrics in group(rows, "model").items():
        subset = [row for row in rows if row["model"] == model]
        knob_stats = {}
        for knob in sorted({key for row in subset for key in row["knobs"]}):
            buckets = {"off": [], "low": [], "medium": [], "high": []}
            for row in subset:
                value = row["knobs"].get(knob, 0)
                bucket = "off" if value == 0 else "low" if value < .34 else "medium" if value < .67 else "high"
                buckets[bucket].append(row)
            knob_stats[knob] = {key: metrics(items) for key, items in buckets.items() if items}
        result[model] = {"overall": model_metrics, "difficulty": group(subset, "difficulty"),
                         "type": group(subset, "task_type"), "knobs": knob_stats}
    return result


def failures(rows, n=12):
    incorrect = [row for row in rows if not row["correct"]]
    return sorted(incorrect, key=lambda row: (
        not row["safety_miss"], -(row["error_pct_full_scale"] or 0), bool(row["provider_error"]),
        -row["difficulty"], row["model"], row["task_id"],
    ))[:n]


def figures(rows):
    summaries = breakdown(rows)
    trends = [{"Model": model, "Difficulty": level, "Accuracy": result["accuracy"], "Tasks": result["tasks"]}
              for model, details in summaries.items() for level, result in details["difficulty"].items()]
    safety = [{"Model": model, "Safety miss rate": result["overall"]["safety_miss_rate"],
               "Red cases": result["overall"]["red_tasks"], "Misses": result["overall"]["safety_misses"]}
              for model, result in summaries.items() if result["overall"]["red_tasks"]]
    errors = [{"Model": row["model"], "Error (% full scale)": row["error_pct_full_scale"]}
              for row in rows if row["error_pct_full_scale"] is not None]
    trend = px.line(trends, x="Difficulty", y="Accuracy", color="Model", markers=True, hover_data=["Tasks"],
                    color_discrete_sequence=PALETTE) if trends else go.Figure()
    trend.update_xaxes(tickmode="linear", tick0=1, dtick=1)
    trend.update_yaxes(range=[0, 1.05], tickformat=".0%")
    bar = px.bar(safety, x="Model", y="Safety miss rate", color="Model", hover_data=["Red cases", "Misses"],
                 color_discrete_sequence=PALETTE) if safety else go.Figure()
    bar.update_yaxes(range=[0, 1.05], tickformat=".0%")
    bar.update_layout(showlegend=False)
    histogram = px.histogram(errors, x="Error (% full scale)", color="Model", barmode="overlay", opacity=.65,
                             color_discrete_sequence=PALETTE) if errors else go.Figure()
    return {"accuracy-vs-difficulty": trend, "safety-miss": bar, "numeric-error": histogram}


def fmt_truth(row):
    truth = row["truth"]
    formatted = ("YES" if truth else "NO") if isinstance(truth, bool) else (
        f"{truth:.8g}" if isinstance(truth, (float, int)) else str(truth)
    )
    return f"{formatted} {row['unit']}" if row["unit"] else formatted


def percent(value):
    return f"{value:.1%}" if value is not None else "—"


def write_report(path: Path):
    meta, rows = load_run(path)
    summary = breakdown(rows)
    dataset = (path / meta["dataset"]).resolve()
    write_json(path / "summary.json", {"dataset_id": meta["dataset_id"], "skipped": meta["skipped"],
                                     "rejection": meta["rejection"], "models": summary})
    pd.DataFrame(rows).to_csv(path / "results.csv", index=False, encoding="utf-8")
    for name, chart in figures(rows).items():
        chart.update_layout(template="plotly_dark", paper_bgcolor="#131e27", plot_bgcolor="#131e27")
        chart.write_html(path / f"{name}.html", include_plotlyjs=True)
    lines = ["# GaugeForge evaluation", "", "Mock profiles are deterministic heuristics. Their scores are a workflow demonstration.",
             "", "| Model | Tasks | Accuracy | Safety misses / red tasks | Unparseable | Provider errors |",
             "|---|---:|---:|---:|---:|---:|"]
    for model, details in summary.items():
        overall = details["overall"]
        lines.append(f"| {model} | {overall['tasks']} | {percent(overall['accuracy'])} | "
                     f"{overall['safety_misses']}/{overall['red_tasks']} ({percent(overall['safety_miss_rate'])}) | "
                     f"{overall['unparseable']} | {overall['provider_errors']} |")
    lines += ["", "## Findings", ""]
    for model, details in summary.items():
        best = max(details["type"], key=lambda key: details["type"][key]["accuracy"])
        worst = min(details["type"], key=lambda key: details["type"][key]["accuracy"])
        breaking = next((level for level, item in details["difficulty"].items() if item["accuracy"] < .5), None)
        knob_candidates = [(item["accuracy"], name, bucket, item["tasks"])
                           for name, buckets in details["knobs"].items() for bucket, item in buckets.items()
                           if bucket != "off"]
        knob = min(knob_candidates) if knob_candidates else None
        finding = f"- **{model}**. Best type {best} ({percent(details['type'][best]['accuracy'])}). "
        finding += f"Worst type {worst} ({percent(details['type'][worst]['accuracy'])}). "
        finding += f"First difficulty below 50% was {breaking}. " if breaking else "No observed difficulty fell below 50%. "
        if knob:
            finding += f"Lowest observed knob bucket was {knob[1]} at {knob[2]} ({percent(knob[0])}, n={knob[3]})."
        lines.append(finding.strip())
    lines += ["", "Knobs co-vary in the default presets. Bucket accuracy describes the sampled cases.", "",
              "## Charts", "", "[Accuracy vs difficulty](accuracy-vs-difficulty.html) · "
              "[Safety misses](safety-miss.html) · [Numeric error](numeric-error.html)", "",
              "## Failure gallery", ""]
    gallery = path / "gallery"
    gallery.mkdir(exist_ok=True)
    for index, row in enumerate(failures(rows), 1):
        image = gallery / f"{index:02d}-{row['task_id']}.png"
        shutil.copyfile(dataset / row["image"], image)
        lines += [f"### {row['task_id']} · {row['model']}", "", f"![Gauge task](gallery/{image.name})", "",
                  row["question"], "", f"**Reference** {fmt_truth(row)}", "",
                  "**Reply**", "", *(f"> {line}" for line in (row["reply"] or row["provider_error"] or "Empty reply").splitlines()), ""]
    if meta["skipped"]:
        lines += ["## Skipped models", "", *(f"- {item}" for item in meta["skipped"])]
    (path / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary
