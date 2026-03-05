#!/usr/bin/env sh
set -eu
docker compose up --build --abort-on-container-exit --exit-code-from formatter formatter
