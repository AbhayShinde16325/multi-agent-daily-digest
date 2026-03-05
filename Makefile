SHELL := /bin/sh

.PHONY: build run pipeline test clean

build:
	docker compose build

run:
	docker compose up --build --abort-on-container-exit --exit-code-from formatter formatter

pipeline:
	docker compose run --rm ingestor
	docker compose run --rm summarizer
	docker compose run --rm prioritizer
	docker compose run --rm formatter

test:
	pytest -q

clean:
	rm -f data/ingested.txt data/summary.txt data/prioritized.txt
	rm -f output/daily_digest.md output/daily_digest_*.md output/run_report.json
