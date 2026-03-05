from conftest import load_module


def test_full_pipeline_without_llm(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    input_dir = data_dir / "input"
    output_dir = tmp_path / "output"
    input_dir.mkdir(parents=True)
    output_dir.mkdir(parents=True)

    (input_dir / "inbox.txt").write_text(
        "Critical production issue. Action required today by 6pm. Deploy fix ASAP.",
        encoding="utf-8",
    )
    (input_dir / "notes.md").write_text("Weekly planning notes and non-urgent updates.", encoding="utf-8")

    monkeypatch.setenv("INPUT_DIR", str(input_dir))
    monkeypatch.setenv("INGESTED_FILE", str(data_dir / "ingested.txt"))
    monkeypatch.setenv("SUMMARY_FILE", str(data_dir / "summary.txt"))
    monkeypatch.setenv("PRIORITIZED_FILE", str(data_dir / "prioritized.txt"))
    monkeypatch.setenv("OUTPUT_DIR", str(output_dir))
    monkeypatch.setenv("RUN_REPORT_FILE", str(output_dir / "run_report.json"))
    monkeypatch.setenv("USE_LLM", "false")

    ingestor = load_module("ingestor_app_integration", "agents/ingestor/app.py")
    summarizer = load_module("summarizer_app_integration", "agents/summarizer/app.py")
    prioritizer = load_module("prioritizer_app_integration", "agents/prioritizer/app.py")
    formatter = load_module("formatter_app_integration", "agents/formatter/app.py")

    ingestor.ingest()
    summarizer.summarize()
    prioritizer.prioritize()
    formatter.format_to_markdown()

    digest = output_dir / "daily_digest.md"
    assert digest.exists()
    body = digest.read_text(encoding="utf-8")
    assert "Your Daily AI Digest" in body
    assert "source:" in body
