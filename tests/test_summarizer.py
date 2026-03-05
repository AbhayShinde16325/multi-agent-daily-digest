import json

from conftest import load_module


def test_summarizer_fallback_and_chunking(tmp_path, monkeypatch):
    ingested = tmp_path / "data" / "ingested.txt"
    summary = tmp_path / "data" / "summary.txt"
    report_file = tmp_path / "output" / "run_report.json"
    ingested.parent.mkdir(parents=True)
    long_text = ("This is a long note that should be summarized. " * 200).strip()
    ingested.write_text(f"--- SOURCE: notes.txt ---\n{long_text}\n", encoding="utf-8")

    monkeypatch.setenv("INGESTED_FILE", str(ingested))
    monkeypatch.setenv("SUMMARY_FILE", str(summary))
    monkeypatch.setenv("RUN_REPORT_FILE", str(report_file))
    monkeypatch.setenv("USE_LLM", "false")
    monkeypatch.setenv("SUMMARY_CHUNK_SIZE", "500")

    module = load_module("summarizer_app_test", "agents/summarizer/app.py")
    result = module.summarize()

    assert result["items"] > 1
    lines = [line.strip() for line in summary.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert lines
    record = json.loads(lines[0])
    assert record["source"] == "notes.txt"
    assert "text" in record
