import json
import logging
import os
import time
from datetime import datetime, timezone

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(level=getattr(logging, LOG_LEVEL, logging.INFO), format="%(message)s")
logger = logging.getLogger("ingestor")

INPUT_DIR = os.getenv("INPUT_DIR", "/data/input")
OUTPUT_FILE = os.getenv("INGESTED_FILE", "/data/ingested.txt")
RUN_REPORT_FILE = os.getenv("RUN_REPORT_FILE", "/output/run_report.json")
ALLOWED_EXTENSIONS = {".txt", ".md", ".json"}


def log_event(level, message, **fields):
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "level": level.upper(),
        "agent": "ingestor",
        "message": message,
    }
    record.update(fields)
    getattr(logger, level.lower(), logger.info)(json.dumps(record, ensure_ascii=True))


def update_run_report(stage, payload):
    os.makedirs(os.path.dirname(RUN_REPORT_FILE), exist_ok=True)
    report = {}
    if os.path.exists(RUN_REPORT_FILE):
        try:
            with open(RUN_REPORT_FILE, "r", encoding="utf-8") as f:
                report = json.load(f)
        except Exception:
            report = {}
    report.setdefault("runs", [])
    if not report["runs"] or "ended_at" in report["runs"][-1]:
        report["runs"].append(
            {"started_at": datetime.now(timezone.utc).isoformat(), "stages": {}, "token_usage": {}}
        )
    report["runs"][-1]["stages"][stage] = payload
    with open(RUN_REPORT_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)


def _is_binary(filepath):
    with open(filepath, "rb") as f:
        chunk = f.read(2048)
    return b"\x00" in chunk


def _load_text(filepath, ext):
    if ext == ".json":
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        return json.dumps(data, indent=2, ensure_ascii=False)
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()


def ingest():
    start = time.time()
    files_processed = 0
    skipped = 0
    errors = 0
    content_parts = []

    os.makedirs(INPUT_DIR, exist_ok=True)
    for filename in sorted(os.listdir(INPUT_DIR)):
        filepath = os.path.join(INPUT_DIR, filename)
        if not os.path.isfile(filepath):
            continue
        _, ext = os.path.splitext(filename.lower())
        if ext not in ALLOWED_EXTENSIONS:
            skipped += 1
            log_event("info", "Skipping unsupported extension", filename=filename, extension=ext)
            continue
        try:
            if _is_binary(filepath):
                skipped += 1
                log_event("warning", "Skipping binary-like file", filename=filename)
                continue
            text = _load_text(filepath, ext).strip()
            if not text:
                skipped += 1
                log_event("warning", "Skipping empty file", filename=filename)
                continue
            content_parts.append(f"\n--- SOURCE: {filename} ---\n{text}\n")
            files_processed += 1
        except Exception as exc:
            errors += 1
            log_event("error", "Failed to read file", filename=filename, error=str(exc))

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as out:
        out.write("".join(content_parts))

    duration_ms = int((time.time() - start) * 1000)
    payload = {
        "status": "success" if errors == 0 else "partial",
        "files_processed": files_processed,
        "files_skipped": skipped,
        "errors": errors,
        "duration_ms": duration_ms,
        "output_file": OUTPUT_FILE,
    }
    update_run_report("ingestor", payload)
    log_event("info", "Ingestion complete", **payload)
    return payload


if __name__ == "__main__":
    result = ingest()
    if result["errors"] > 0 and result["files_processed"] == 0:
        raise SystemExit(1)
