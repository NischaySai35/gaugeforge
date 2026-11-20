import json

from typer.testing import CliRunner

from gaugeforge.cli import app
from gaugeforge.report import load_run


def test_demo_runs_end_to_end(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli = CliRunner()
    result = cli.invoke(app, ["demo", "--n", "12", "--out", "benchmark"])
    assert result.exit_code == 0, (result.output, result.exception)
    output = tmp_path / "benchmark" / "run"
    meta, rows = load_run(output)
    assert meta["count"] == 12
    assert len(rows) == 36 and not any(row["provider_error"] for row in rows)
    summary = json.loads((output / "summary.json").read_text(encoding="utf-8"))
    assert set(summary["models"]) == {"mock:rounder", "mock:tilt-sensitive", "mock:ignores-red"}
    assert len(list((output / "gallery").glob("*.png"))) == 12
    for name in ("results.csv", "report.md", "accuracy-vs-difficulty.html", "numeric-error.html", "safety-miss.html"):
        assert (output / name).stat().st_size
    result = cli.invoke(app, ["evaluate", str(tmp_path / "benchmark" / "data"), "--out", "second"])
    assert result.exit_code == 0, (result.output, result.exception)
    assert all(row["cached"] for row in load_run(tmp_path / "second")[1])


def test_missing_credentials_skip_without_network(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for key in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    cli = CliRunner()
    assert cli.invoke(app, ["generate", "--n", "3", "--difficulty", "1", "--out", "tasks"]).exit_code == 0
    result = cli.invoke(app, ["evaluate", "tasks", "--models", "mock:rounder,openai,gemini,anthropic", "--out", "run"])
    assert result.exit_code == 0, (result.output, result.exception)
    assert len(load_run(tmp_path / "run")[0]["skipped"]) == 3
