import json
import logging
import os
import re
import time
from datetime import datetime, timezone

import google.generativeai as genai

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(level=getattr(logging, LOG_LEVEL, logging.INFO), format="%(message)s")
logger = logging.getLogger("summarizer")

INPUT_FILE = os.getenv("INGESTED_FILE", "/data/ingested.txt")
OUTPUT_FILE = os.getenv("SUMMARY_FILE", "/data/summary.txt")
RUN_REPORT_FILE = os.getenv("RUN_REPORT_FILE", "/output/run_report.json")
USE_LLM = os.getenv("USE_LLM", "false").lower() == "true"
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
CHUNK_SIZE = int(os.getenv("SUMMARY_CHUNK_SIZE", "6000"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
RETRY_DELAY = int(os.getenv("RETRY_DELAY", "4"))


def log_event(level, message, **fields):
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "level": level.upper(),
        "agent": "summarizer",
        "message": message,
    }
    record.update(fields)
    getattr(logger, level.lower(), logger.info)(json.dumps(record, ensure_ascii=True))


def update_run_report(stage, payload, token_usage=None):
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
    if token_usage:
        current = report["runs"][-1].setdefault("token_usage", {})
        for key, value in token_usage.items():
            current[key] = current.get(key, 0) + value
    with open(RUN_REPORT_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)


def parse_sources(raw_text):
    pieces = re.split(r"\n--- SOURCE: (.+?) ---\n", raw_text)
    records = []
    for idx in range(1, len(pieces), 2):
        source = pieces[idx].strip()
        text = pieces[idx + 1].strip()
        if text:
            records.append({"source": source, "text": text})
    return records


def chunk_text(text, size):
    for i in range(0, len(text), size):
        yield text[i : i + size]


def heuristic_summary(text):
    candidates = []
    for part in re.split(r"[\n\.]", text):
        sentence = part.strip()
        if len(sentence) > 30:
            candidates.append(sentence)
    if not candidates and text.strip():
        candidates = [text.strip()[:200]]
    return [c[:240].rstrip() for c in candidates[:3]]


def build_model():
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not USE_LLM or not api_key:
        return None
    genai.configure(api_key=api_key)
    return genai.GenerativeModel(GEMINI_MODEL)


def llm_summarize(model, source, chunk):
    prompt = (
        "Summarize the text into up to 3 concise action-oriented bullets.\n"
        "Return plain lines only, no numbering, no markdown.\n"
        f"Source: {source}\n\nText:\n{chunk}"
    )
    last_error = None
    for attempt in range(MAX_RETRIES):
        try:
            response = model.generate_content(
                prompt,
                generation_config={"temperature": 0.2, "max_output_tokens": 350},
            )
            text = (response.text or "").strip()
            lines = [line.strip("- ").strip() for line in text.splitlines() if line.strip()]
            usage = getattr(response, "usage_metadata", None)
            token_usage = {}
            if usage:
                token_usage = {
                    "prompt_tokens": int(getattr(usage, "prompt_token_count", 0) or 0),
                    "output_tokens": int(getattr(usage, "candidates_token_count", 0) or 0),
                }
            return lines[:3], token_usage
        except Exception as exc:
            last_error = exc
            wait_s = RETRY_DELAY * (attempt + 1)
            log_event("warning", "LLM request failed, retrying", wait_seconds=wait_s, error=str(exc))
            time.sleep(wait_s)
    raise RuntimeError(f"LLM summarize failed: {last_error}")


def summarize():
    start = time.time()
    if not os.path.exists(INPUT_FILE):
        raise FileNotFoundError(f"Input missing: {INPUT_FILE}")
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        raw_text = f.read()
    sources = parse_sources(raw_text)
    model = build_model()
    using_llm = model is not None
    token_usage = {"prompt_tokens": 0, "output_tokens": 0}
    records = []
    errors = 0

    for source_record in sources:
        source = source_record["source"]
        for chunk_index, chunk in enumerate(chunk_text(source_record["text"], CHUNK_SIZE), start=1):
            try:
                if using_llm:
                    bullets, usage = llm_summarize(model, source, chunk)
                    token_usage["prompt_tokens"] += usage.get("prompt_tokens", 0)
                    token_usage["output_tokens"] += usage.get("output_tokens", 0)
                else:
                    bullets = heuristic_summary(chunk)
                for bullet in bullets:
                    records.append(
                        {
                            "source": source,
                            "chunk": chunk_index,
                            "text": bullet,
                            "created_at": datetime.now(timezone.utc).isoformat(),
                            "llm": using_llm,
                        }
                    )
            except Exception as exc:
                errors += 1
                log_event("error", "Chunk summarization failed", source=source, error=str(exc))

    if not records:
        records.append(
            {
                "source": "system",
                "chunk": 0,
                "text": "No content to summarize.",
                "created_at": datetime.now(timezone.utc).isoformat(),
                "llm": using_llm,
            }
        )

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    duration_ms = int((time.time() - start) * 1000)
    payload = {
        "status": "success" if errors == 0 else "partial",
        "items": len(records),
        "sources": len(sources),
        "errors": errors,
        "duration_ms": duration_ms,
        "used_llm": using_llm,
        "output_file": OUTPUT_FILE,
    }
    update_run_report("summarizer", payload, token_usage=token_usage)
    log_event("info", "Summarization complete", **payload, token_usage=token_usage)
    return payload


if __name__ == "__main__":
    result = summarize()
    if result["errors"] > 0 and result["items"] == 0:
        raise SystemExit(1)
