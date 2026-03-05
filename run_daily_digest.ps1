$ErrorActionPreference = "Stop"
docker compose up --build --abort-on-container-exit --exit-code-from formatter formatter
