import asyncio
from datetime import datetime
from pathlib import Path

import typer

from . import __version__
from .blind import ReplayAdapter, export_blind, read_replies
from .evaluate import run, settings
from .package import audit, generate
from .report import write_report
from .spec import TASK_TYPES

app = typer.Typer(no_args_is_help=True, help="Generate, verify and evaluate analog-gauge vision tasks.")


def _levels(value: str) -> tuple[int, ...]:
    levels = set()
    for part in value.split(","):
        first, dash, last = part.strip().partition("-")
        try:
            lower, upper = int(first), int(last if dash else first)
        except ValueError:
            raise typer.BadParameter("Use a level, list, or range such as 1-5") from None
        if not 1 <= lower <= upper <= 5:
            raise typer.BadParameter("Difficulty must be between 1 and 5")
        levels.update(range(lower, upper + 1))
    return tuple(sorted(levels))


def _kinds(value: str) -> tuple:
    kinds = TASK_TYPES if value == "all" else tuple(dict.fromkeys(item.strip() for item in value.split(",")))
    if not all(kind in TASK_TYPES for kind in kinds):
        raise typer.BadParameter("Choose all or: " + ", ".join(TASK_TYPES))
    return kinds


def _timestamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S-%f")


def _reject_stats(manifest):
    for level, stats in manifest["rejection"].items():
        if stats["attempted"]:
            typer.echo(f"  Level {level} · {stats['rejected']}/{stats['attempted']} rejected ({stats['rate']:.0%})")


def _fail(exc):
    typer.echo(str(exc), err=True)
    raise typer.Exit(1)


@app.callback()
def root(version: bool = typer.Option(False, "--version", is_eager=True)):
    if version:
        typer.echo(__version__)
        raise typer.Exit()


@app.command("generate")
def generate_command(n: int = typer.Option(60, min=1), seed: int = typer.Option(42, min=0),
                     difficulty: str = "1-5", types: str = "all", out: Path = Path("data/run1")):
    """Generate and package validated tasks."""
    try:
        manifest = generate(out, n, seed, _levels(difficulty), _kinds(types))
    except (OSError, ValueError, RuntimeError) as exc:
        _fail(exc)
    typer.echo(f"Generated {manifest['count']} verified tasks at {out.resolve()}")
    _reject_stats(manifest)


@app.command("validate")
def validate_command(dataset: Path):
    """Replay the renderer, recompute the answers, and recheck saved pixels."""
    try:
        count, issues = audit(dataset)
    except (OSError, ValueError, KeyError) as exc:
        _fail(exc)
    if issues:
        _fail("\n".join(issues))
    typer.echo(f"Verified {count} tasks in {dataset.resolve()}")


@app.command("evaluate")
def evaluate_command(dataset: Path, models: str = "mock:all", limit: int | None = typer.Option(None, min=1),
                     concurrency: int = typer.Option(4, min=1), out: Path | None = None,
                     config: Path = Path("config.yaml"), cache: Path = Path("outputs/cache")):
    """Send only each image and question to requested model adapters."""
    out = out or Path("outputs") / f"{dataset.name}-{_timestamp()}"
    try:
        model_list = [item.strip() for item in models.split(",") if item.strip()]
        if not model_list:
            raise ValueError("Provide at least one model ID")
        result = asyncio.run(run(dataset, out, model_list, settings(config), concurrency, limit, cache))
        for skip in result["skipped"]:
            typer.echo(skip, err=True)
        if result["output"] is None:
            raise ValueError("No model adapters were available for this run")
        summary = write_report(out)
    except (OSError, ValueError, KeyError) as exc:
        _fail(exc)
    typer.echo(f"Scored {len(result['rows'])} replies. Report saved to {out.resolve() / 'report.md'}")
    for identifier, details in summary.items():
        metrics = details["overall"]
        typer.echo(f"  {identifier} · accuracy {metrics['accuracy']:.1%} · "
                   f"safety misses {metrics['safety_misses']}/{metrics['red_tasks']} · "
                   f"tokens {metrics['input_tokens']}/{metrics['output_tokens']}")
        if metrics["estimated_new_cost_usd"] is not None:
            typer.echo(f"    Estimated new cost ${metrics['estimated_new_cost_usd']:.6f}")
        if metrics["provider_errors"]:
            typer.echo(f"    Provider errors {metrics['provider_errors']}/{metrics['tasks']}", err=True)
    if all(row["provider_error"] for row in result["rows"]):
        raise typer.Exit(1)


@app.command("blind")
def blind_command(dataset: Path, n: int = typer.Option(120, min=1), seed: int = typer.Option(0, min=0),
                  out: Path = Path("outputs/blind")):
    """Export a stratified answer sheet with images and questions only, no reference key."""
    try:
        rows = export_blind(dataset, out, n, seed)
    except (OSError, ValueError) as exc:
        _fail(exc)
    typer.echo(f"Wrote {len(rows)} blind questions to {out.resolve() / 'questions.jsonl'}")


@app.command("import-replies")
def import_replies_command(dataset: Path, replies: Path, model: str = typer.Option(..., help="e.g. claude-code:claude-opus-5-5"),
                           out: Path | None = None):
    """Score replies recorded outside the CLI (for example by a chat assistant) like any other model."""
    out = out or Path("outputs") / f"{dataset.name}-{model.replace(':', '_')}"
    try:
        recorded = read_replies(replies)
        result = asyncio.run(run(dataset, out, [], {}, extra=[ReplayAdapter(model, recorded)],
                                 task_ids=set(recorded), cache=out.parent / ".replay-cache"))
        if len(result["rows"]) != len(recorded):
            raise ValueError("Some reply task IDs are not in the dataset")
        summary = write_report(out)
    except (OSError, ValueError, KeyError) as exc:
        _fail(exc)
    metrics = summary[model]["overall"]
    typer.echo(f"Scored {len(result['rows'])} replies from {model} · accuracy {metrics['accuracy']:.1%} · "
               f"safety misses {metrics['safety_misses']}/{metrics['red_tasks']}")
    typer.echo(f"Report saved to {out.resolve() / 'report.md'}")


@app.command("report")
def report_command(run_path: Path):
    """Rebuild CSV, JSON, Markdown, Plotly charts, and the failure gallery."""
    try:
        write_report(run_path)
    except (OSError, ValueError, KeyError) as exc:
        _fail(exc)
    typer.echo(f"Report saved to {run_path.resolve() / 'report.md'}")


@app.command()
def demo(out: Path | None = None, n: int = typer.Option(60, min=1), seed: int = typer.Option(42, min=0)):
    """Run the complete benchmark using three key-free mock models."""
    out = out or Path("outputs") / f"demo-{_timestamp()}"
    try:
        if out.exists():
            raise ValueError(f"Demo directory already exists at {out.resolve()}")
        typer.echo(f"Generating {n} verified gauge tasks…")
        manifest = generate(out / "data", n, seed)
        _reject_stats(manifest)
        typer.echo("Running three mock profiles…")
        result = asyncio.run(run(out / "data", out / "run", ["mock:all"], {}))
        write_report(out / "run")
    except (OSError, ValueError, RuntimeError) as exc:
        _fail(exc)
    typer.echo(f"Demo complete · {len(result['rows'])} mock replies")
    typer.echo(f"Report saved to {out.resolve() / 'run' / 'report.md'}")
    typer.echo("Open the dashboard with streamlit run app/dashboard.py")


if __name__ == "__main__":
    app()
