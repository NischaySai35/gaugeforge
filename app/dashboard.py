import asyncio
from datetime import datetime
from io import BytesIO
from pathlib import Path

import streamlit as st
from PIL import Image

from gaugeforge.augment import PRESETS
from gaugeforge.evaluate import run
from gaugeforge.package import generate, load_dataset, make_task
from gaugeforge.report import breakdown, failures, figures, fmt_truth, load_run, percent, write_report
from gaugeforge.spec import TASK_TYPES

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "mock-run"
OUTPUT = ROOT / "outputs"
LABELS = dict(zip(TASK_TYPES, ["Exact reading", "Red-zone check", "Panel comparison",
                              "Setpoint delta", "Unit conversion", "Display agreement"]))

st.set_page_config(page_title="GaugeForge Studio", page_icon="◎", layout="wide")
st.html(
    """<style>
    .block-container {padding-top: 2.6rem; max-width: 1440px;}
    .studio-hero {background: radial-gradient(ellipse at top right, #244c4a, transparent 58%), #1a2732;
        border: 1px solid #394e59; border-radius: 16px; padding: 25px 30px; margin: 0 0 17px;}
    .studio-hero h1 {font-size: clamp(2.25rem, 4vw, 3.35rem); line-height: 1.03;
        letter-spacing: -.06em; padding: 0; margin: 0 0 .5rem;}
    .studio-hero p {color: #c1cfd4; margin: 0; font-size: 1.02rem;}
    div[data-testid="stMetric"] {background: #1a2631; padding: 12px 16px;
        border: 1px solid #354650; border-radius: 10px;}
    [data-testid="stSidebar"] [data-testid="stHeading"] {margin-bottom: .25rem;}
    </style>
    <div class="studio-hero"><h1>GaugeForge Studio</h1>
    <p>Generate industrial gauge tasks and measure how vision models read them.</p></div>""",
)


@st.cache_data(show_spinner=False)
def preview(seed, kind, level, knobs, gauges):
    return make_task(seed, kind, level, knobs=knobs, gauges=gauges)


def timestamp():
    return datetime.now().strftime("%Y%m%d-%H%M%S-%f")


def title(kind):
    return LABELS.get(kind, kind)


def reply_label(row):
    if row["provider_error"]:
        return "Provider error"
    if row["safety_miss"]:
        return "Safety miss"
    return "✓ Correct" if row["correct"] else "✗ Incorrect"


def show_chart(chart, key):
    chart.update_layout(template="plotly_dark", paper_bgcolor="#101820", plot_bgcolor="#101820",
                        font_color="#dce8eb", height=345, margin=dict(l=10, r=10, t=12, b=30),
                        legend=dict(orientation="h", y=1.11, title=None))
    st.plotly_chart(chart, width="stretch", key=key, config={"displayModeBar": False})


with st.sidebar:
    st.header("Factory controls")
    kind = st.selectbox("Task type", TASK_TYPES, format_func=title)
    level = st.select_slider("Difficulty", options=list(PRESETS), value=2)
    gauge_minimum = 2 if kind == "compare_panel" else 1
    gauge_count = st.slider("Gauges per image", gauge_minimum, 6, gauge_minimum, key=f"count-{gauge_minimum}")
    seed = int(st.number_input("Seed", min_value=0, max_value=2**53 - 1, value=42, step=1))
    count = int(st.number_input("Tasks per batch", min_value=1, max_value=100, value=12, step=1))
    with st.expander("Camera effects"):
        knobs = {name: st.slider(label, 0.0, 1.0, value=float(PRESETS[level][name]), step=.01, key=f"{name}-{level}")
                 for name, label in (("tilt", "Perspective tilt"), ("glare", "Glare"), ("blur", "Blur"),
                                     ("low_light", "Low light"), ("occlusion", "Occlusion"),
                                     ("distractor", "Drag pointer"))}

generate_tab, arena_tab, results_tab = st.tabs(["Generate", "Model Arena", "Results"])

with generate_tab:
    task, image = preview(seed, kind, level, knobs, gauge_count)
    left, right = st.columns([1.35, 1], gap="large")
    with left:
        st.subheader("Camera preview")
        with Image.open(BytesIO(image)) as view:
            st.image(image, width=min(800, max(320, int(view.width * 1.25))),
                     caption=f"{title(kind)} · Level {level} · Seed {seed}")
    with right:
        st.subheader("Task preview")
        st.write(task.question)
        st.metric("Reference answer", fmt_truth({"truth": task.answer, "unit": task.unit}))
        st.write(task.answer_explanation)
        if task.tolerance:
            st.caption(f"Scoring tolerance ±{task.tolerance:.5g} {task.unit}")
        if task.validation["passed"]:
            st.success("Passed OpenCV cross-check and solvability filters")
        else:
            st.warning("Preview rejected · " + " · ".join(task.validation["issues"]))
        with st.expander("Validation details"):
            st.dataframe(task.validation["gauges"], hide_index=True, width="stretch")
        if st.button("Generate verified batch", type="primary"):
            destination = OUTPUT / f"studio-{timestamp()}" / "data"
            try:
                with st.spinner("Generating images and verifying each task…"):
                    manifest = generate(destination, count, seed, (level,), (kind,), gauges=gauge_count, knobs=knobs)
                st.session_state["batch"] = str(destination)
                st.session_state["batch_manifest"] = manifest
            except (OSError, ValueError, RuntimeError) as exc:
                st.error(str(exc))
        if "batch" in st.session_state:
            output = Path(st.session_state["batch"])
            batch = st.session_state["batch_manifest"]
            rejected = sum(item["rejected"] for item in batch["rejection"].values())
            st.caption(f"Saved {batch['count']} verified tasks · {rejected} candidates rejected · {output.relative_to(ROOT)}")

with arena_tab:
    if "batch" in st.session_state and st.button("Evaluate the generated batch with mock models"):
        dataset = Path(st.session_state["batch"])
        run_path = dataset.parent / f"run-{timestamp()}"
        try:
            with st.spinner("Running the three mock profiles…"):
                asyncio.run(run(dataset, run_path, ["mock:all"], {}, cache=OUTPUT / "cache"))
                write_report(run_path)
            st.session_state["run_selector"] = str(run_path)
        except (OSError, ValueError, RuntimeError) as exc:
            st.error(str(exc))

runs = [EXAMPLE] if (EXAMPLE / "run.json").is_file() else []
if OUTPUT.is_dir():
    runs += sorted({path.parent for pattern in ("*/run.json", "*/*/run.json")
                    for path in OUTPUT.glob(pattern)}, reverse=True)

with st.sidebar:
    st.header("Model evaluation")
    if runs:
        options = [str(path) for path in runs]
        index = next((i for i, path in enumerate(runs) if path.parent.name.startswith(("demo-", "first-demo"))), 0)
        run_name = st.selectbox("Evaluation run", options, index=index, key="run_selector",
                                format_func=lambda name: "Bundled mock run" if Path(name) == EXAMPLE
                                else Path(name).relative_to(OUTPUT).as_posix())
    else:
        run_name = None
    with st.expander("Open another run"):
        custom = st.text_input("Run folder", placeholder="outputs/my-run").strip()
        if custom:
            run_name = str((ROOT / custom).resolve())

run_data = None
if run_name:
    selected = Path(run_name)
    try:
        meta, rows = load_run(selected)
        dataset = (selected / meta["dataset"]).resolve()
        dataset_meta, all_tasks = load_dataset(dataset)
        if dataset_meta["dataset_id"] != meta["dataset_id"]:
            raise ValueError("The run and dataset fingerprints differ")
        run_data = meta, rows, dataset, {task.task_id: task for task in all_tasks}
    except (OSError, ValueError, KeyError) as exc:
        with arena_tab:
            st.error(f"Unable to open this run. {exc}")

with arena_tab:
    if not run_data:
        st.info("Run `gaugeforge demo` to generate a run for the arena.")
    else:
        meta, rows, dataset, tasks = run_data
        st.subheader("Inspect model replies")
        choices = sorted({row["task_id"] for row in rows})
        selected_id = st.selectbox("Task", choices, key=f"arena-task-{run_name}", format_func=lambda task_id: (
            f"{task_id} · {title(tasks[task_id].task_type)} · Level {tasks[task_id].difficulty}"
        ))
        case = tasks[selected_id]
        picture, answers = st.columns([1.15, 1], gap="large")
        with picture:
            st.image(str(dataset / case.image_path), width="stretch")
        with answers:
            st.write(case.question)
            st.markdown(f"**Verified answer** · {fmt_truth({'truth': case.answer, 'unit': case.unit})}")
            for row in (item for item in rows if item["task_id"] == selected_id):
                with st.container(border=True):
                    st.markdown(f"**{row['model']}** · {reply_label(row)}")
                    st.text(row["reply"] or row["provider_error"] or "Empty reply")
                    displayed = fmt_truth({"truth": row["parsed"], "unit": row["parsed_unit"]})
                    st.caption(f"Parsed value · {displayed}")

with results_tab:
    if not run_data:
        st.info("Run `gaugeforge demo` to populate the dashboard.")
    else:
        meta, rows, dataset, tasks = run_data
        summaries = breakdown(rows)
        if any(name.startswith("mock:") for name in summaries):
            st.info("Mock profiles are simulated benchmark participants. Published model performance requires a real API run.")
        st.subheader("Evaluation scorecard")
        overview = []
        for model, details in summaries.items():
            result = details["overall"]
            overview.append({
                "Model": model, "Tasks": result["tasks"], "Accuracy": percent(result["accuracy"]),
                "Safety misses / red": f"{result['safety_misses']}/{result['red_tasks']}",
                "Red detection": percent(result["red_detection_rate"]),
                "MAE (% full scale)": f"{result['mae_pct_full_scale']:.2f}" if result["mae_pct_full_scale"] is not None else "—",
                "Unparseable": result["unparseable"], "Provider errors": result["provider_errors"],
            })
        st.dataframe(overview, hide_index=True, width="stretch")
        if meta["skipped"]:
            with st.expander("Skipped models"):
                for message in meta["skipped"]:
                    st.write(message)
        charts = figures(rows)
        first, second = st.columns([1.2, 1], gap="large")
        with first:
            st.subheader("Accuracy by difficulty")
            show_chart(charts["accuracy-vs-difficulty"], "trend")
        with second:
            st.subheader("Safety-miss rate")
            show_chart(charts["safety-miss"], "safety")
        with st.expander("Task types, camera effects and rejection rates"):
            model = st.selectbox("Model breakdown", list(summaries))
            details = summaries[model]
            st.dataframe([{"Task type": title(name), "Accuracy": percent(record["accuracy"]), "Tasks": record["tasks"]}
                          for name, record in details["type"].items()], hide_index=True, width="stretch")
            st.dataframe([{"Effect": name, "Intensity": band, "Accuracy": percent(record["accuracy"]), "Tasks": record["tasks"]}
                          for name, bands in details["knobs"].items() for band, record in bands.items()],
                         hide_index=True, width="stretch")
            st.dataframe([{"Level": level, "Attempts": item["attempted"], "Rejected": item["rejected"],
                           "Rejection rate": percent(item["rate"])} for level, item in meta["rejection"].items()],
                         hide_index=True, width="stretch")
            show_chart(charts["numeric-error"], "numeric-error")
        st.subheader("Failure gallery")
        mode = st.radio("Show", ["All failures", "Safety misses"], horizontal=True)
        selected_failures = failures([row for row in rows if mode == "All failures" or row["safety_miss"]])
        if not selected_failures:
            st.caption("No cases matched this filter.")
        columns = st.columns(3)
        for i, row in enumerate(selected_failures):
            with columns[i % 3]:
                with st.container(border=True):
                    st.image(str(dataset / row["image"]), width="stretch")
                    st.caption(f"{row['task_id']} · {row['model']} · {reply_label(row)}")
                    st.write(row["question"])
                    st.markdown(f"**Reference** · {fmt_truth(row)}")
                    st.text(row["reply"] or row["provider_error"] or "Empty reply")
