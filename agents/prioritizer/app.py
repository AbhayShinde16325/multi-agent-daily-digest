import json
import logging
import os
import re
import time
from datetime import datetime, timezone

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(level=getattr(logging, LOG_LEVEL, logging.INFO), format="%(message)s")
logger = logging.getLogger("prioritizer")

INPUT_FILE = os.getenv("SUMMARY_FILE", "/data/summary.txt")
OUTPUT_FILE = os.getenv("PRIORITIZED_FILE", "/data/prioritized.txt")
RUN_REPORT_FILE = os.getenv("RUN_REPORT_FILE", "/output/run_report.json")

URGENCY_WEIGHTS = {
    "urgent": 5,
    "asap": 4,
    "critical": 5,
    "important": 2,
    "action required": 4,
    "blocker": 5,
    "immediately": 5,
}
ACTION_WEIGHTS = {"review": 1, "fix": 2, "deploy": 3, "respond": 2, "submit": 2, "approve": 2}


def log_event(level, message, **fields):
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "level": level.upper(),
        "agent": "prioritizer",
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


def recency_score(text):
    lower = text.lower()
    score = 0
    if "today" in lower:
        score += 3
    if "tomorrow" in lower:
        score += 2
    if "this week" in lower:
        score += 1
    if re.search(r"\b\d{4}-\d{2}-\d{2}\b", lower):
        score += 2
    return score


def deadline_score(text):
    lower = text.lower()
    score = 0
    if any(token in lower for token in ["deadline", "due", "by eod", "end of day"]):
        score += 4
    if re.search(r"\bby\s+\d{1,2}(:\d{2})?\s*(am|pm)?\b", lower):
        score += 2
    return score


def source_score(source):
    lower = source.lower()
    if "incident" in lower or "alert" in lower:
        return 3
    if "meeting" in lower:
        return 1
    return 0


def weighted_score(item):
    text = item.get("text", "")
    source = item.get("source", "unknown")
    lower = text.lower()
    score = 0
    reasons = []

    for word, weight in URGENCY_WEIGHTS.items():
        if word in lower:
            score += weight
            reasons.append(f"urgency:{word}")
    for word, weight in ACTION_WEIGHTS.items():
        if word in lower:
            score += weight
            reasons.append(f"action:{word}")

    d_score = deadline_score(text)
    if d_score:
        score += d_score
        reasons.append("deadline")
    r_score = recency_score(text)
    if r_score:
        score += r_score
        reasons.append("recency")
    s_score = source_score(source)
    if s_score:
        score += s_score
        reasons.append("source")

    return score, reasons


def classify(score):
    if score >= 8:
        return "urgent"
    if score >= 4:
        return "important"
    return "fyi"


def load_summary_items(path):
    items = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                items.append(json.loads(line))
            except json.JSONDecodeError:
                items.append({"source": "unknown", "text": line, "chunk": 0})
    return items


def prioritize():
    start = time.time()
    if not os.path.exists(INPUT_FILE):
        raise FileNotFoundError(f"Input missing: {INPUT_FILE}")
    items = load_summary_items(INPUT_FILE)
    prioritized = []
    for item in items:
        score, reasons = weighted_score(item)
        enriched = dict(item)
        enriched["score"] = score
        enriched["tier"] = classify(score)
        enriched["reasons"] = reasons
        prioritized.append(enriched)
    prioritized.sort(key=lambda x: x["score"], reverse=True)

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as out:
        for item in prioritized:
            out.write(json.dumps(item, ensure_ascii=False) + "\n")

    duration_ms = int((time.time() - start) * 1000)
    payload = {
        "status": "success",
        "items": len(prioritized),
        "duration_ms": duration_ms,
        "output_file": OUTPUT_FILE,
    }
    update_run_report("prioritizer", payload)
    log_event("info", "Prioritization complete", **payload)
    return payload


if __name__ == "__main__":
    result = prioritize()
    if result["items"] == 0:
        raise SystemExit(1)
