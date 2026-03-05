import os

from conftest import load_module


def test_ingestor_filters_and_writes(tmp_path, monkeypatch):
    input_dir = tmp_path / "data" / "input"
    output_file = tmp_path / "data" / "ingested.txt"
    report_file = tmp_path / "output" / "run_report.json"
    input_dir.mkdir(parents=True)
    (input_dir / "a.txt").write_text("hello world", encoding="utf-8")
    (input_dir / "b.md").write_text("# heading", encoding="utf-8")
    (input_dir / "c.json").write_text('{"k":"v"}', encoding="utf-8")
    (input_dir / "skip.bin").write_bytes(b"\x00\x01")

    monkeypatch.setenv("INPUT_DIR", str(input_dir))
    monkeypatch.setenv("INGESTED_FILE", str(output_file))
    monkeypatch.setenv("RUN_REPORT_FILE", str(report_file))

    module = load_module("ingestor_app_test", "agents/ingestor/app.py")
    result = module.ingest()

    assert result["files_processed"] == 3
    assert output_file.exists()
    body = output_file.read_text(encoding="utf-8")
    assert "--- SOURCE: a.txt ---" in body
    assert "--- SOURCE: b.md ---" in body
    assert "--- SOURCE: c.json ---" in body
    assert "skip.bin" not in body
