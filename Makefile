# Makefile for Supply Chain Demand Forecasting Project

.PHONY: data train api ui test clean install help

# Default target
help:
	@echo "Supply Chain Demand Forecasting"
	@echo "================================"
	@echo "make data    - Download dataset (Phase 0)"
	@echo "make train   - Train all models"
	@echo "make api     - Start FastAPI backend"
	@echo "make ui      - Start React frontend"
	@echo "make test    - Run tests"
	@echo "make clean   - Clean artifacts"
	@echo "make install - Install dependencies"

# Install dependencies
install:
	pip install -r requirements.txt

# Download dataset
data:
	python scripts/download_data.py

# Download with force
data-force:
	python scripts/download_data.py --force

# Train models
train:
	python -m src.training.train

# Train with synthetic data
train-synthetic:
	python scripts/download_data.py --source synthetic
	python -m src.training.train

# Start backend API
api:
	uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

# Start frontend (Vite)
ui:
	cd frontend && npm install && npm run dev

# Run tests
test:
	pytest tests/ -v --cov=src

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