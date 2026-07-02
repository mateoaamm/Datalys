.PHONY: help install run test cov lint type fmt docker seed

help:
	@echo "install  - instala dependencias (incluye dev)"
	@echo "run      - arranca la API (http://localhost:8000)"
	@echo "test     - corre los tests"
	@echo "cov      - tests con cobertura"
	@echo "lint     - ruff"
	@echo "type     - mypy"
	@echo "fmt      - formatea con ruff"
	@echo "docker   - construye la imagen Docker"

install:
	pip install -e ".[dev]"

run:
	uvicorn app.main:app --reload

test:
	pytest

cov:
	pytest --cov=app --cov-report=term-missing

lint:
	ruff check .

type:
	mypy app

fmt:
	ruff check --fix . && ruff format .

docker:
	docker build -t datalys .
