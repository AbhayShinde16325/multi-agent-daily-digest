import json

from conftest import load_module


def test_prioritizer_weighted_rules(tmp_path, monkeypatch):
    summary = tmp_path / "data" / "summary.txt"
    prioritized = tmp_path / "data" / "prioritized.txt"
    report = tmp_path / "output" / "run_report.json"
    summary.parent.mkdir(parents=True)
    records = [
        {"source": "incident_alert.txt", "text": "Critical: action required today by 5pm"},
        {"source": "notes.txt", "text": "FYI team sync updates for this week"},
    ]
    with open(summary, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")

    monkeypatch.setenv("SUMMARY_FILE", str(summary))
    monkeypatch.setenv("PRIORITIZED_FILE", str(prioritized))
    monkeypatch.setenv("RUN_REPORT_FILE", str(report))

    module = load_module("prioritizer_app_test", "agents/prioritizer/app.py")
    result = module.prioritize()

    assert result["items"] == 2
    items = [json.loads(x) for x in prioritized.read_text(encoding="utf-8").splitlines() if x.strip()]
    assert items[0]["score"] >= items[1]["score"]
    assert items[0]["tier"] in {"urgent", "important"}
