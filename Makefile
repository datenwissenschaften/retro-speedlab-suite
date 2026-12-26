# The AGENTS.md checks and the dev servers; run it in WSL or Linux.
UV := uv run --locked --all-extras
WEB := npm --prefix web
GITLEAKS_VERSION := 8.30.1

.PHONY: check lint test docs scan-secrets run-backend run-site run-stream

check:
	$(WEB) ci
	$(MAKE) lint test docs
	$(WEB) run build
	gitleaks dir . --redact

lint:
	$(UV) ruff check
	$(UV) ruff format --check
	$(UV) pyright
	$(UV) vulture
	$(WEB) run lint
	$(WEB) run format:check
	$(WEB) run knip

test:
	$(UV) pytest -q --ignore=tests/games --ignore=tests/lake
	$(UV) pytest -q tests/games
	$(UV) pytest -q tests/lake
	$(WEB) test

docs:
	$(UV) zensical build --config-file docs-site/mkdocs.yml --clean --strict

# the commits this checkout would push: on HEAD, not yet on any remote branch
scan-secrets:
	@test "$$(gitleaks version)" = "$(GITLEAKS_VERSION)" || { echo "scan-secrets needs gitleaks $(GITLEAKS_VERSION)"; exit 1; }
	@git rev-parse --verify --quiet HEAD >/dev/null || { echo "scan-secrets cannot read this git checkout"; exit 1; }
	gitleaks git . --redact --log-opts="HEAD --not --remotes"

run-backend:
	$(UV) uvicorn retrospeedlab.backend.main:app

run-site:
	$(WEB) run dev:site

run-stream:
	$(WEB) run dev:stream
