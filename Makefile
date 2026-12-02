# Makefile for India Supply Chain Demand Forecasting Project

.PHONY: data data-india train train-india api ui test test-india clean install help

# Default target
help:
	@echo "India Supply Chain Demand Forecasting"
	@echo "========================================"
	@echo "make data         - Download/generate dataset"
	@echo "make data-india   - Generate India-specific graph data"
	@echo "make train        - Train all models"
	@echo "make train-india  - Train with India data"
	@echo "make api          - Start FastAPI backend"
	@echo "make ui           - Start React frontend"
	@echo "make test         - Run all tests"
	@echo "make test-india   - Run India-specific tests"
	@echo "make clean        - Clean artifacts"
	@echo "make install      - Install dependencies"

# Install dependencies
install:
	pip install -r requirements.txt

# Download/generate dataset (default: India-specific)
data: data-india

# Generate India-specific graph data
data-india:
	python scripts/download_data.py --source india

# Download with force regeneration
data-force:
	python scripts/download_data.py --source india --force

# Generate generic synthetic data
data-synthetic:
	python scripts/download_data.py --source synthetic

# Train models
train:
	python -m src.training.train

# Train with India data
train-india: data-india
	python -m src.training.train

# Start backend API
api:
	uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

# Start frontend (Vite)
ui:
	cd frontend && npm install && npm run dev

# Run all tests
test:
	pytest tests/ -v --cov=src

# Run India-specific tests
test-india:
	pytest tests/test_india_graph.py -v

# Run tests with coverage
test-cov:
	pytest tests/ -v --cov=src --cov-report=html

# Clean artifacts
clean:
	rm -rf artifacts/*
	rm -rf __pycache__/*
	rm -rf src/**/__pycache__

# Docker commands
docker-build:
	docker compose build

docker-up:
	docker compose up -d

docker-down:
	docker compose down

# Create symlinks for development
dev:
	./scripts/setup_dev.sh