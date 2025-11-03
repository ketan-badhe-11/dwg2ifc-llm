# Makefile for dwg2ifc-llm project

# Variables
PYTHON = python
CONDA = conda
DOCKER_COMPOSE = docker-compose

# Default target
.PHONY: help
help:
	@echo "Available commands:"
	@echo "  make env        - Create the conda environment from environment.yml"
	@echo "  make up         - Start services (Postgres, Qdrant) with Docker Compose"
	@echo "  make down       - Stop services"
	@echo "  make index      - Index documents for RAG"
	@echo "  make demo       - Run the full demo pipeline"
	@echo "  make clean      - Clean up generated files"
	@echo "  make all        - Run 'up' and 'demo'"

# Environment setup
.PHONY: env
env:
	@echo "Creating conda environment..."
	$(CONDA) env create -f environment.yml
	@echo "To activate the environment, run: conda activate dwg2ifc-llm"

# Docker services
.PHONY: up
up:
	@echo "Starting Docker services (Postgres, Qdrant)..."
	$(DOCKER_COMPOSE) up -d

.PHONY: down
down:
	@echo "Stopping Docker services..."
	$(DOCKER_COMPOSE) down

# Pipeline execution
.PHONY: index
index:
	@echo "Indexing documents for RAG..."
	$(PYTHON) -m src.main index --path ./data/docs

.PHONY: demo
demo:
	@echo "Running the full demo pipeline..."
	$(PYTHON) -m src.main fullrun --in ./data/sample/plan.dxf --out ./data/out/

# Full run
.PHONY: all
all: up demo

# Cleanup
.PHONY: clean
clean:
	@echo "Cleaning up generated files..."
	-rm -rf ./data/out/*
	-rm -rf ./data/stage/*
	-rm -f training_corpus.jsonl
	@echo "Done."

