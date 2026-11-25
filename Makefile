# SwiftGrab - one-command development & deployment
#
#   make up       build + start everything (Docker)
#   make down     stop everything
#   make logs     follow logs
#   make dev      run backend + frontend natively, in two terminal tabs
#   make status   show container status
#   make clean    stop + remove containers, volumes and images

COMPOSE := docker compose
FRONTEND_PORT ?= 8080

.DEFAULT_GOAL := help

.PHONY: help up down restart logs status build clean dev dev-backend dev-frontend install docker-native docker-native-down

help:
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

up: ## Build and start the whole app in Docker
	$(COMPOSE) up -d --build
	@echo ""
	@echo "  SwiftGrab is running at http://localhost:$(FRONTEND_PORT)"
	@echo "  Install it from the browser menu: 'Add to Home Screen' / 'Install'"

down: ## Stop all containers
	$(COMPOSE) down

restart: down up ## Restart everything

logs: ## Follow container logs
	$(COMPOSE) logs -f

status: ## Show container status
	$(COMPOSE) ps

build: ## Rebuild images without starting
	$(COMPOSE) build

clean: ## Stop containers, remove volumes and images
	$(COMPOSE) down -v --rmi local

install: ## Native install (creates env/ and installs deps)
	./setup.sh

dev-backend: ## Run the FastAPI backend natively
	PYTHONPATH=src ./env/bin/uvicorn main:app --host 127.0.0.1 --port 8000 --reload

dev-frontend: ## Run the frontend dev server natively
	cd frontend && npm run dev

dev: ## Run backend + frontend natively in two terminal tabs
	@./scripts/dev.sh

docker-native: ## UI in Docker + native backend (OS folder picker, :8081)
	@./scripts/docker-native.sh

docker-native-down: ## Stop the native-picker UI and its host backend
	@./scripts/docker-native.sh --stop
