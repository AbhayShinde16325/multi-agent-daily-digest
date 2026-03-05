# Multi-Agent Daily Digest

## 🎯 Project Overview

**Multi-Agent Daily Digest** is an intelligent document processing pipeline that automatically transforms multiple input documents into a structured, prioritized daily digest. It uses a modular, multi-agent architecture to ingest, summarize, prioritize, and format content into readable markdown digests.

Perfect for:
- Aggregating logs, alerts, and notifications from multiple sources
- Creating executive summaries from large volumes of information
- Prioritizing action items based on urgency and keywords
- Generating daily team briefings or incident reports
- Processing documentation and meeting notes into actionable digests

### Key Features

✅ **Multi-Source Ingestion** - Combine content from multiple `.txt`, `.md`, and `.json` files  
✅ **Smart Summarization** - AI-powered summaries (via Google Gemini API) or fallback heuristic mode  
✅ **Intelligent Prioritization** - Weighted scoring system that identifies urgent items  
✅ **Daily Scheduling** - Run once per day via cron or Windows Task Scheduler  
✅ **Containerized** - Docker Compose for reproducible, isolated execution  
✅ **Comprehensive Logging** - JSON-formatted logs and execution reports  
✅ **Fully Tested** - Unit and integration tests included  

---

## 🏗️ Architecture Overview

The pipeline consists of **4 specialized agents** that process data sequentially:

```
┌─────────────┐     ┌───────────────┐     ┌──────────────┐     ┌──────────┐
│  Ingestor   │────▶│  Summarizer   │────▶│ Prioritizer  │────▶│Formatter │
└─────────────┘     └───────────────┘     └──────────────┘     └──────────┘
      ▲                    ▲                      ▲                   ▲
      │                    │                      │                   │
   Input Files        Summary Items          Prioritized         Daily Digest
  (data/input/*)     (JSONL format)          Items (JSONL)      (Markdown)
```

### Data Pipeline

1. **Ingestor** → Reads multiple input files and normalizes them into a single merged document
2. **Summarizer** → Chunks text and generates concise summaries (with source tracking)
3. **Prioritizer** → Scores items based on urgency keywords and applies tiering (Urgent/Important/FYI)
4. **Formatter** → Renders final markdown digest with sections and metadata

### File-Based Contract

The pipeline uses **immutable file-based data passing** between agents:

| Stage | Input File | Output File | Format | Purpose |
|-------|-----------|-----------|--------|---------|
| 1 | `data/input/*` | `data/ingested.txt` | Plain text with SOURCE markers | Merged normalized content |
| 2 | `data/ingested.txt` | `data/summary.txt` | JSONL (one JSON object per line) | Summarized chunks with metadata |
| 3 | `data/summary.txt` | `data/prioritized.txt` | JSONL (JSON objects) | Scored and tiered items |
| 4 | `data/prioritized.txt` | `output/daily_digest.md` | Markdown | Human-readable daily digest |
| - | - | `output/daily_digest_YYYY-MM-DD.md` | Markdown | Dated archive copy |
| - | - | `output/run_report.json` | JSON | Execution metrics and logs |

---

## 📋 Prerequisites

### System Requirements

- **Windows 10/11**, macOS, or Linux
- **Docker Desktop** (v20.10+) or **Docker Engine** with Docker Compose
- **Python 3.9+** (for local testing without Docker)
- **Git** (for cloning the repository)

### Optional

- **Google Gemini API Key** (for LLM-powered summaries; fallback heuristic mode works without it)

---

## 🚀 Installation & Setup

### 1. Clone the Repository

```powershell
# Windows PowerShell
git clone https://github.com/yourusername/multi_agent_digest.git
cd multi_agent_digest
```

```bash
# Linux/macOS
git clone https://github.com/yourusername/multi_agent_digest.git
cd multi_agent_digest
```

### 2. Create Environment Configuration

Copy the example environment file and customize as needed:

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

**Linux/macOS:**
```bash
cp .env.example .env
```

### 3. Configure Environment Variables

Edit the `.env` file with your preferred text editor:

```dotenv
# Optional: Google Gemini API Key for AI-powered summaries
GEMINI_API_KEY=your_api_key_here

# Set to 'true' to use LLM summaries (requires GEMINI_API_KEY)
# Set to 'false' for deterministic heuristic-based summaries
USE_LLM=false
```

**Getting a Gemini API Key:**
1. Visit [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Click "Create API Key"
3. Copy the key and paste it into your `.env` file

### 4. Verify Docker Installation

```bash
docker --version
docker compose version
```

Both should return version information indicating successful installation.

---

## 🏃 Running the Pipeline

### Quick Start (One-Command Execution)

**Windows (PowerShell):**
```powershell
.\run_daily_digest.ps1
```

**Linux/macOS:**
```bash
./run_daily_digest.sh
```

**Or directly with Docker Compose:**
```bash
docker compose up --build --abort-on-container-exit --exit-code-from formatter formatter
```

### Step-by-Step Execution (Debugging)

If you need to run each agent individually (useful for debugging):

```bash
docker compose run --rm ingestor
docker compose run --rm summarizer
docker compose run --rm prioritizer
docker compose run --rm formatter
```

### Using Make Commands

If you have `make` installed:

```bash
# Build Docker images
make build

# Run the full pipeline
make pipeline

# Run all tests
make test

# Clean up generated files
make clean
```

---

## 📂 Project Structure

```
multi_agent_digest/
├── agents/                          # Multi-agent implementations
│   ├── ingestor/
│   │   ├── app.py                   # Main ingestor logic
│   │   ├── Dockerfile               # Container config
│   │   └── requirements.txt
│   ├── summarizer/
│   │   ├── app.py                   # Summarization logic
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   ├── prioritizer/
│   │   ├── app.py                   # Prioritization logic
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   └── formatter/
│       ├── app.py                   # Markdown rendering
│       ├── Dockerfile
│       └── requirements.txt
├── data/                            # Pipeline data directories
│   ├── input/                       # Place source documents here
│   ├── ingested.txt                 # (Generated) Merged input
│   ├── summary.txt                  # (Generated) Summaries
│   └── prioritized.txt              # (Generated) Prioritized items
├── output/                          # Final outputs
│   ├── daily_digest.md              # (Generated) Latest digest
│   ├── daily_digest_*.md            # Dated archive copies
│   └── run_report.json              # Execution metrics
├── tests/                           # Test suite
│   ├── conftest.py
│   ├── test_ingestor.py
│   ├── test_summarizer.py
│   ├── test_prioritizer.py
│   ├── test_formatter.py
│   └── test_integration_pipeline.py
├── docker-compose.yml               # Container orchestration
├── Makefile                         # Build automation
├── .env.example                     # Environment template
├── requirements-dev.txt             # Development dependencies
├── run_daily_digest.sh              # Linux/macOS runner script
└── run_daily_digest.ps1             # Windows runner script
```

---

## 🔧 Agent Details

### 1. **Ingestor Agent** (`agents/ingestor/`)

**Purpose:** Read and normalize input documents

**What it does:**
- Scans `data/input/` directory for supported file types
- Reads `.txt`, `.md`, and `.json` files
- Detects and skips binary files
- Merges all content with source markers (e.g., `--- SOURCE: filename.txt ---`)
- Writes normalized content to `data/ingested.txt`

**Environment Variables:**
- `INPUT_DIR` - Input directory path (default: `/data/input`)
- `INGESTED_FILE` - Output file path (default: `/data/ingested.txt`)

**Example Input:**
```
data/input/alerts.txt
data/input/incident_report.md
data/input/meeting_notes.json
```

**Example Output:**
```
--- SOURCE: alerts.txt ---
Server CPU at 95%
Memory usage critical

--- SOURCE: incident_report.md ---
# Incident Report
Response time degraded at 14:30 UTC
...
```

---

### 2. **Summarizer Agent** (`agents/summarizer/`)

**Purpose:** Generate concise summaries from chunked text

**What it does:**
- Parses source markers from ingested text
- Chunks large texts into manageable sizes
- Generates summaries using either:
  - **LLM Mode** (enabled): Google Gemini API for intelligent summaries
  - **Heuristic Mode** (fallback): Extracts key sentences from text
- Outputs JSONL format (one JSON object per line):
  ```json
  {"source": "alerts.txt", "text": "Server CPU at 95%", "chunk": 0}
  {"source": "incident_report.md", "text": "Response time degraded", "chunk": 1}
  ```

**Environment Variables:**
- `USE_LLM` - Enable/disable LLM (true/false, default: false)
- `GEMINI_MODEL` - Model version (default: gemini-2.5-flash)
- `SUMMARY_CHUNK_SIZE` - Text chunk size in characters (default: 6000)
- `MAX_RETRIES` - API retry attempts (default: 3)
- `RETRY_DELAY` - Seconds between retries (default: 4)

---

### 3. **Prioritizer Agent** (`agents/prioritizer/`)

**Purpose:** Score and tier items by urgency

**What it does:**
- Reads summary items from `data/summary.txt`
- Applies scoring based on:
  - **Urgency Keywords:** "urgent", "critical", "asap", "immediately", etc. (weights: 2-5)
  - **Action Keywords:** "fix", "deploy", "respond", "approve" (weights: 1-3)
  - **Recency:** Mentions of "today", "tomorrow", "this week"
  - **Deadlines:** Detects "deadline", "due", "by EOD", time formats
  - **Source Type:** Weights incidents/alerts higher than meetings
- Assigns tier levels:
  - `urgent` - Priority score > threshold
  - `important` - Medium priority
  - `fyi` - Low priority (informational)
- Outputs JSONL with metadata:
  ```json
  {"source": "alerts.txt", "text": "Critical", "score": 8, "tier": "urgent", "reasons": ["critical", "immediately"]}
  ```

---

### 4. **Formatter Agent** (`agents/formatter/`)

**Purpose:** Render final human-readable markdown digest

**What it does:**
- Reads prioritized items from `data/prioritized.txt`
- Groups items by tier (Top Urgent → Important → FYI)
- Generates formatted markdown with:
  - Section headers
  - Execution date
  - Priority scores and source attribution
  - Reasoning/keywords that triggered prioritization
- Writes outputs:
  - `output/daily_digest.md` - Current digest (overwritten daily)
  - `output/daily_digest_YYYY-MM-DD.md` - Dated archive
  - Updates `output/run_report.json` with execution metrics

**Example Output:**
```markdown
# Your Daily AI Digest

**Date:** 2026-03-05

## Top Urgent
- **Priority 8**: Server CPU at 95% _(source: alerts.txt; reason: critical, immediately)_
- **Priority 7**: Production incident detected _(source: incident_report.md; reason: urgent)_

## Important
- **Priority 3**: Review PR #1234 _(source: github_issues.txt; reason: action required)_

## FYI
- **Priority 1**: Team meeting at 4 PM _(source: calendar.txt; reason: none)_
```

---

## 🧪 Testing

### Run Local Tests

**Prerequisites:**
```bash
pip install -r requirements-dev.txt
```

**Run all tests:**
```powershell
# Windows
python -m pytest -q
```

```bash
# Linux/macOS
pytest -q
```

**Test Coverage:**
- ✅ **Unit Tests** - Individual agent functionality
  - Ingestor: File reading, source markers, edge cases
  - Summarizer: Chunking, LLM/heuristic modes
  - Prioritizer: Scoring algorithms, keyword matching
  - Formatter: Markdown rendering, sections
  
- ✅ **Integration Tests** - Full pipeline end-to-end
  - File flow validation
  - Data format verification
  - Error handling

- ✅ **Edge Cases**
  - Empty inputs
  - Large inputs
  - Mixed file types
  - No API key scenarios
  - Malformed JSON

**Run specific test:**
```bash
pytest tests/test_ingestor.py -v
```

**View coverage:**
```bash
pytest --cov=agents tests/
```

---

## ⏰ Scheduling Daily Execution

### Windows Task Scheduler

1. Open **Task Scheduler** (search in Start menu)
2. Click **Create Task**
3. **General:** Name it "Daily Digest Pipeline"
4. **Triggers:** Click "New..." → Set to repeat daily at your preferred time
5. **Actions:**
   - Click "New..."
   - Program: `powershell.exe`
   - Arguments: `-NoProfile -ExecutionPolicy Bypass -File "C:\path\to\run_daily_digest.ps1"`
6. **Conditions:** Uncheck "Stop if running on batteries" (optional)
7. Click OK

**Verify in PowerShell:**
```powershell
Get-ScheduledTask -TaskName "Daily Digest Pipeline"
```

### Linux/macOS (Cron)

Edit crontab:
```bash
crontab -e
```

Add entry to run daily at 5 AM:
```bash
0 5 * * * cd /path/to/multi_agent_digest && ./run_daily_digest.sh >> logs/digest.log 2>&1
```

Verify:
```bash
crontab -l
```

---

## 📊 Monitoring & Troubleshooting

### Check Execution Report

After each run, examine `output/run_report.json` for execution metrics:

```json
{
  "runs": [
    {
      "started_at": "2026-03-05T08:00:00+00:00",
      "ended_at": "2026-03-05T08:02:45+00:00",
      "stages": {
        "ingestor": {
          "duration_ms": 150,
          "files_processed": 5,
          "skipped": 0,
          "errors": 0
        },
        "summarizer": {
          "duration_ms": 1200,
          "items_processed": 45,
          "api_calls": 15
        },
        "prioritizer": {
          "duration_ms": 250,
          "items_scored": 45
        },
        "formatter": {
          "duration_ms": 100,
          "items_formatted": 45
        }
      },
      "token_usage": {
        "input_tokens": 45000,
        "output_tokens": 12000
      }
    }
  ]
}
```

### Common Issues & Solutions

| Issue | Cause | Solution |
|-------|-------|----------|
| `docker compose: command not found` | Docker Compose not installed | Install Docker Desktop |
| `Cannot connect to Docker daemon` | Docker Desktop not running | Start Docker Desktop |
| Summarizer fails with `401 Unauthorized` | Invalid/missing API key | Check GEMINI_API_KEY in .env |
| Summarizer times out | Rate limiting or API issues | Set `USE_LLM=false` for heuristic mode |
| Empty digest generated | No input files or format mismatch | Check `data/input/` directory and file formats |
| `ModuleNotFoundError: genai` | Missing Python dependencies | Run `pip install -r requirements-dev.txt` |

### View Container Logs

```bash
# Follow all container logs
docker compose logs -f

# View specific agent logs
docker compose logs summarizer
docker compose logs prioritizer
```

### Enable Debug Logging

Set environment variable in `.env`:
```dotenv
LOG_LEVEL=DEBUG
```

---

## 🚀 Advanced Usage

### Run with Custom Environment

```bash
docker compose --env-file production.env up --build
```

### Skip Summary (Use Only Prioritization)

Manually create `data/summary.txt` in JSONL format and run directly:
```bash
docker compose run --rm prioritizer
docker compose run --rm formatter
```

### Preserve Data Between Runs

By default, intermediate files are cleared. To keep them:
```bash
# Comment out the `make clean` line in Makefile or run without cleanup
docker compose run --rm formatter
# Do NOT run `make clean`
```

---

## 🔮 Future Enhancements

### Planned Features

1. **Web Dashboard**
   - Real-time digest viewing interface
   - Historical digest browsing
   - Manual trigger buttons
   - Execution timeline and logs

2. **Advanced Routing**
   - Multiple output formats (JSON, XML, RSS feed)
   - Email delivery with digest
   - Slack/Teams notifications with topN alerts
   - Custom digest templates (HTML, PDF)

3. **Enhanced Prioritization**
   - Machine learning model for dynamic scoring
   - User feedback loop (mark useful/useless)
   - Time-based decay (older items lower priority)
   - Custom weightings per team/department
   - Integration with ticket systems (Jira, GitHub Issues)

4. **Source Integrations**
   - Direct connectors (Slack, Jira, GitHub, PagerDuty)
   - Log aggregation (ELK, CloudWatch, Datadog)
   - Email ingestion
   - RSS feed parsing
   - Database queries

5. **Reliability & Scale**
   - Distributed processing (multi-machine Docker Swarm/Kubernetes)
   - Database backend (PostgreSQL) for digest history
   - Retry policies and circuit breakers
   - Multi-language support and translation
   - Performance optimization for 100MB+ inputs

6. **Customization**
   - Configuration UI (no code changes needed)
   - Custom prompt templates per summarizer
   - Organizational branding in digests
   - Configurable tiers and threshold scores
   - Field mapping for different input formats

7. **Observability**
   - Prometheus metrics export
   - Distributed tracing support
   - Alert anomaly detection
   - Cost tracking (API usage per run)
   - Performance benchmarking dashboard

8. **Developer Tools**
   - CLI tool for local testing
   - Batch mode for processing historical data
   - Dry-run mode (no side effects)
   - Debug API endpoints
   - JSON Schema validation for inputs/outputs

---

## 📝 Architecture Notes

### Design Principles

- **Immutable Data Passing** - Agents communicate via files, enabling auditability and replay
- **Container Isolation** - Each agent runs in its own container for reliability and scalability
- **Fail-Fast** - If any stage fails, the pipeline stops (no partial digests)
- **Deterministic** - Same input always produces same output
- **Stateless** - No persistent state between runs; clean slate each execution

### Why This Architecture?

| Pattern | Benefit |
|---------|---------|
| File-based pipeline | Audit trail, easy debugging, language-agnostic |
| Docker containers | Reproducibility, dependency isolation, easy deployment |
| Modular agents | Independent scaling, testability, team ownership |
| One-shot execution | Scheduling flexibility, cloud-friendly (batch jobs) |
| JSONL format | Streaming-friendly, grep-able, human-readable |

---

## 📄 License

This project is licensed under the MIT License - see LICENSE file for details.

---

## 🤝 Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 💬 Support & Questions

For issues, feature requests, or questions:
- Open a GitHub Issue
- Check existing issues for solutions
- Review the Troubleshooting section above

---

**Happy digesting! 🎉**
