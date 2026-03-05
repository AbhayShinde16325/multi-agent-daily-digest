import json
import logging
import os
import time
from datetime import datetime, timezone

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(level=getattr(logging, LOG_LEVEL, logging.INFO), format="%(message)s")
logger = logging.getLogger("formatter")

INPUT_FILE = os.getenv("PRIORITIZED_FILE", "/data/prioritized.txt")
OUTPUT_DIR = os.getenv("OUTPUT_DIR", "/output")
RUN_REPORT_FILE = os.getenv("RUN_REPORT_FILE", "/output/run_report.json")


def log_event(level, message, **fields):
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "level": level.upper(),
        "agent": "formatter",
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
    report["runs"][-1]["ended_at"] = datetime.now(timezone.utc).isoformat()
    with open(RUN_REPORT_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)


def load_items(path):
    items = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            items.append(json.loads(line))
    return items


def sectioned(items):
    return {
        "Top Urgent": [x for x in items if x.get("tier") == "urgent"],
        "Important": [x for x in items if x.get("tier") == "important"],
        "FYI": [x for x in items if x.get("tier") == "fyi"],
    }


def render_markdown(items, date_str):
    sections = sectioned(items)
    lines = [
        "# Your Daily AI Digest",
        "",
        f"**Date:** {date_str}",
        "",
        "Pipeline contract: `/data/input -> /data/ingested.txt -> /data/summary.txt -> /data/prioritized.txt -> /output/daily_digest.md`",
        "",
    ]

    for section_name, records in sections.items():
        lines.append(f"## {section_name}")
        lines.append("")
        if not records:
            lines.append("- None")
            lines.append("")
            continue
        for item in records:
            score = item.get("score", 0)
            source = item.get("source", "unknown")
            reason = ", ".join(item.get("reasons", [])) if item.get("reasons") else "none"
            text = item.get("text", "").strip()
            lines.append(f"- **Priority {score}**: {text} _(source: {source}; reason: {reason})_")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def format_to_markdown():
    start = time.time()
    if not os.path.exists(INPUT_FILE):
        raise FileNotFoundError(f"Input missing: {INPUT_FILE}")
    items = load_items(INPUT_FILE)
    date_str = datetime.now().strftime("%Y-%m-%d")
    digest = render_markdown(items, date_str)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    dated_output = os.path.join(OUTPUT_DIR, f"daily_digest_{date_str}.md")
    latest_output = os.path.join(OUTPUT_DIR, "daily_digest.md")
    with open(dated_output, "w", encoding="utf-8") as out:
        out.write(digest)
    with open(latest_output, "w", encoding="utf-8") as out:
        out.write(digest)

    duration_ms = int((time.time() - start) * 1000)
    payload = {
        "status": "success",
        "items": len(items),
        "duration_ms": duration_ms,
        "output_file": latest_output,
        "dated_output_file": dated_output,
    }
    update_run_report("formatter", payload)
    log_event("info", "Digest formatting complete", **payload)
    return payload


if __name__ == "__main__":
    result = format_to_markdown()
    if result["items"] == 0:
        raise SystemExit(1)
