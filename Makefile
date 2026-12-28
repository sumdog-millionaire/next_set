.PHONY: help setup dev backend frontend format lint test

help: ## Show this help
	@grep -E '^[a-z]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "%-10s %s\n", $$1, $$2}'

setup: ## Install everything and create both env files (run once after cloning)
	uv sync
	cd frontend && npm install
	@[ -f .env ] || cp .env.example .env
	@[ -f frontend/.env.local ] || cp frontend/.env.example frontend/.env.local
	@echo "Now fill in .env and frontend/.env.local"

dev: ## Run the backend and the frontend together
	@trap 'kill 0' INT; $(MAKE) backend & $(MAKE) frontend & wait

backend: ## Run the backend on http://localhost:8020 (docs at /docs)
	uv run uvicorn backend.main:app --port 8020 --reload

frontend: ## Run the frontend on http://localhost:5173
	cd frontend && npm run dev

format: ## Format and tidy the Python code
	uv run ruff format .
	uv run ruff check --fix .

lint: ## Find mistakes in the Python and TypeScript code, without changing it
	uv run ruff check .
	uv run ruff format --check .
	cd frontend && npm run lint && npx tsc -b

test: ## Run the offline backend tests
	uv run pytest
