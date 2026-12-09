.PHONY: setup dev-api dev-ui check build serve

GRAVEYARD_PUBLIC_SCAN ?= 1

setup:
	uv sync --locked
	npm --prefix frontend ci

dev-api:
	GRAVEYARD_PUBLIC_SCAN="$(GRAVEYARD_PUBLIC_SCAN)" uv run --locked uvicorn graveyard.app:app --host 127.0.0.1 --port 8000 --reload --reload-dir backend/src

dev-ui:
	npm --prefix frontend run dev

check:
	uv run --locked ruff check .
	uv run --locked ruff format --check .
	uv run --locked pytest
	npm --prefix frontend test
	npm --prefix frontend run typecheck

build:
	npm --prefix frontend run build

serve:
	GRAVEYARD_PUBLIC_SCAN="$(GRAVEYARD_PUBLIC_SCAN)" uv run --locked uvicorn graveyard.app:app --host 127.0.0.1 --port 8000
