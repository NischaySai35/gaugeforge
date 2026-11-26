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


def test_blind_sheet_hides_key_and_replies_score(tmp_path):
    import json
    from typer.testing import CliRunner
    from gaugeforge.cli import app
    from gaugeforge.package import generate, load_dataset

    data = tmp_path / "data"
    generate(data, 12, 3, (1, 2))
    runner = CliRunner()
    blind = tmp_path / "blind"
    assert runner.invoke(app, ["blind", str(data), "--n", "6", "--out", str(blind)]).exit_code == 0
    sheet = (blind / "questions.jsonl").read_text(encoding="utf-8")
    rows = [json.loads(line) for line in sheet.splitlines()]
    assert len(rows) == 6 and not list(blind.rglob("task.json"))
    assert "answer" not in sheet and "explanation" not in sheet
    _, tasks = load_dataset(data)
    truth = {task.task_id: task for task in tasks}
    replies = tmp_path / "replies.jsonl"
    replies.write_text("\n".join(json.dumps({
        "task_id": row["task_id"],
        "reply": "ANSWER: " + (("YES" if truth[row["task_id"]].answer else "NO")
                               if isinstance(truth[row["task_id"]].answer, bool) else str(truth[row["task_id"]].answer)),
    }) for row in rows), encoding="utf-8")
    result = runner.invoke(app, ["import-replies", str(data), str(replies), "--model", "manual:oracle",
                                 "--out", str(tmp_path / "run")])
    assert result.exit_code == 0, result.output
    assert "accuracy 100.0%" in result.output
