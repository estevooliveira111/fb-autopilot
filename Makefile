.PHONY: install lint format test test-device check check-all

install:
	uv sync
	uv run pre-commit install

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff check --fix .
	uv run ruff format .

test:
	uv run pytest -m "not device" --cov=fb_autos --cov-report=term-missing --cov-fail-under=80

test-device:
	uv run pytest -m device -v

check: lint test

check-all: check test-device
