.PHONY: help install setup run serve test lint format type-check clean docker-build docker-up docker-down

PYTHON ?= python
PROJECT := hexstrike-ai

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

install:  ## Install package in editable mode
	$(PYTHON) -m pip install -e ".[dev]"

setup:  ## Create venv and install
	$(PYTHON) -m venv .venv
	. .venv/bin/activate && pip install -U pip && pip install -e ".[dev]"
	cp -n .env.example .env || true

run: serve  ## Alias for serve

serve:  ## Run the API server
	hexstrike serve --reload

test:  ## Run the test suite
	pytest -v

lint:  ## Run ruff
	ruff check .

format:  ## Auto-format with black + ruff
	black .
	ruff check --fix .

type-check:  ## Run mypy
	mypy hexstrike

clean:  ## Remove build artifacts
	rm -rf .pytest_cache .mypy_cache .ruff_cache .coverage build dist *.egg-info

docker-build:  ## Build Docker image
	docker build -f docker/Dockerfile -t $(PROJECT):latest .

docker-up:  ## Start docker compose stack
	docker compose -f docker/docker-compose.yml up -d

docker-down:  ## Stop docker compose stack
	docker compose -f docker/docker-compose.yml down
