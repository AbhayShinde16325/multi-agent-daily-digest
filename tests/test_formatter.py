import json

from conftest import load_module


def test_formatter_sections_and_outputs(tmp_path, monkeypatch):
    prioritized = tmp_path / "data" / "prioritized.txt"
    output_dir = tmp_path / "output"
    report = output_dir / "run_report.json"
    prioritized.parent.mkdir(parents=True)
    output_dir.mkdir(parents=True)

    rows = [
        {"text": "Urgent item", "source": "a.txt", "score": 10, "tier": "urgent", "reasons": ["urgency:critical"]},
        {"text": "Important item", "source": "b.txt", "score": 5, "tier": "important", "reasons": ["deadline"]},
        {"text": "FYI item", "source": "c.txt", "score": 1, "tier": "fyi", "reasons": []},
    ]
    with open(prioritized, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")

    monkeypatch.setenv("PRIORITIZED_FILE", str(prioritized))
    monkeypatch.setenv("OUTPUT_DIR", str(output_dir))
    monkeypatch.setenv("RUN_REPORT_FILE", str(report))

    module = load_module("formatter_app_test", "agents/formatter/app.py")
    result = module.format_to_markdown()

    assert result["items"] == 3
    latest = output_dir / "daily_digest.md"
    assert latest.exists()
    content = latest.read_text(encoding="utf-8")
    assert "## Top Urgent" in content
    assert "## Important" in content
    assert "## FYI" in content
