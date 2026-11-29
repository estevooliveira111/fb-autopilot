.PHONY: install lint format test test-device check check-all start service-install service-status service-uninstall

install:
	./scripts/setup.sh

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

start:
	uv run python -m fb_autos

service-install:
	./scripts/install_service.sh

service-status:
	./scripts/install_service.sh --status

service-uninstall:
	./scripts/install_service.sh --uninstall
