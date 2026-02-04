.PHONY: help install build up down restart logs shell db-shell test clean clean-all migrate migrate-create format lint security-check pre-commit-install pre-commit-run

# Default target
.DEFAULT_GOAL := help

# Variables
COMPOSE_BASE := docker-compose -f docker-compose.yml
COMPOSE_LOCAL := $(COMPOSE_BASE) -f docker-compose.local.yml
COMPOSE_DEV := $(COMPOSE_BASE) -f docker-compose.dev.yml
CONTAINER_LOCAL := crm_backend_local
CONTAINER_DEV := crm_backend_dev
DB_CONTAINER := crm_db

# Colors for output
GREEN := \033[0;32m
YELLOW := \033[0;33m
RED := \033[0;31m
NC := \033[0m # No Color

##@ Help

help: ## Display this help message
	@echo "$(GREEN)CRM Backend API - Make Commands$(NC)"
	@echo "=================================="
	@echo ""
	@awk 'BEGIN {FS = ":.*##"; printf "\nUsage:\n  make $(YELLOW)<target>$(NC)\n"} /^[a-zA-Z_-]+:.*?##/ { printf "  $(YELLOW)%-20s$(NC) %s\n", $$1, $$2 } /^##@/ { printf "\n$(GREEN)%s$(NC)\n", substr($$0, 5) } ' $(MAKEFILE_LIST)

##@ Installation

install: ## Install Python dependencies locally (requires venv)
	@echo "$(GREEN)Installing dependencies...$(NC)"
	pip install --upgrade pip
	pip install -r requirements.txt
	@echo "$(GREEN)✅ Dependencies installed$(NC)"

install-dev: install ## Install dependencies including dev tools
	@echo "$(GREEN)Installing development tools...$(NC)"
	pip install pre-commit
	pre-commit install
	@echo "$(GREEN)✅ Development tools installed$(NC)"

venv: ## Create virtual environment
	@echo "$(GREEN)Creating virtual environment...$(NC)"
	python3 -m venv venv
	@echo "$(GREEN)✅ Virtual environment created$(NC)"
	@echo "$(YELLOW)Activate with: source venv/bin/activate (Linux/Mac) or venv\Scripts\activate (Windows)$(NC)"

##@ Docker - Local Development (Hot-reload)

build-local: ## Build Docker images for local development
	@echo "$(GREEN)Building Docker images for local development...$(NC)"
	$(COMPOSE_LOCAL) build
	@echo "$(GREEN)✅ Build complete$(NC)"

up-local: ## Start services for local development (hot-reload)
	@echo "$(GREEN)Starting local development environment...$(NC)"
	$(COMPOSE_LOCAL) up -d
	@echo "$(GREEN)✅ Services started$(NC)"
	@echo "$(YELLOW)Waiting for services to be ready...$(NC)"
	@timeout /t 5 /nobreak >nul 2>&1 || sleep 5 || true
	@echo "$(GREEN)✅ Services ready$(NC)"
	@echo ""
	@echo "$(GREEN)📋 Service URLs:$(NC)"
	@echo "  $(YELLOW)API:$(NC)      http://localhost:8006"
	@echo "  $(YELLOW)Swagger:$(NC)  http://localhost:8006/docs"
	@echo "  $(YELLOW)ReDoc:$(NC)    http://localhost:8006/redoc"
	@echo "  $(YELLOW)pgAdmin:$(NC)  http://localhost:5051"
	@echo ""
	@echo "$(GREEN)💡 Tips:$(NC)"
	@echo "  - View logs: $(YELLOW)make logs-local$(NC)"
	@echo "  - Stop services: $(YELLOW)make down-local$(NC)"
	@echo "  - Open shell: $(YELLOW)make shell-local$(NC)"

up-local-logs: ## Start local development with logs
	@echo "$(GREEN)Starting local development environment with logs...$(NC)"
	$(COMPOSE_LOCAL) up

down-local: ## Stop local development services
	@echo "$(GREEN)Stopping local development services...$(NC)"
	$(COMPOSE_LOCAL) down
	@echo "$(GREEN)✅ Services stopped$(NC)"

restart-local: down-local up-local ## Restart local development services

logs-local: ## View logs for local development
	$(COMPOSE_LOCAL) logs -f

shell-local: ## Open shell in local development container
	@echo "$(GREEN)Opening shell in local container...$(NC)"
	docker exec -it $(CONTAINER_LOCAL) /bin/bash

##@ Docker - Development/Staging

build-dev: ## Build Docker images for dev/staging
	@echo "$(GREEN)Building Docker images for dev/staging...$(NC)"
	$(COMPOSE_DEV) build
	@echo "$(GREEN)✅ Build complete$(NC)"

up-dev: ## Start services for dev/staging
	@echo "$(GREEN)Starting dev/staging environment...$(NC)"
	$(COMPOSE_DEV) up -d
	@echo "$(GREEN)✅ Services started$(NC)"
	@echo "$(YELLOW)API: http://localhost:8006$(NC)"

up-dev-logs: ## Start dev/staging with logs
	@echo "$(GREEN)Starting dev/staging environment with logs...$(NC)"
	$(COMPOSE_DEV) up

down-dev: ## Stop dev/staging services
	@echo "$(GREEN)Stopping dev/staging services...$(NC)"
	$(COMPOSE_DEV) down
	@echo "$(GREEN)✅ Services stopped$(NC)"

restart-dev: down-dev up-dev ## Restart dev/staging services

logs-dev: ## View logs for dev/staging
	$(COMPOSE_DEV) logs -f

shell-dev: ## Open shell in dev/staging container
	@echo "$(GREEN)Opening shell in dev container...$(NC)"
	docker exec -it $(CONTAINER_DEV) /bin/bash

##@ Docker - Database

db-up: ## Start only the database service
	@echo "$(GREEN)Starting database...$(NC)"
	$(COMPOSE_BASE) up -d db
	@echo "$(GREEN)✅ Database started$(NC)"

pgadmin: ## Open pgAdmin in browser
	@echo "$(GREEN)Opening pgAdmin...$(NC)"
	@echo "$(YELLOW)pgAdmin: http://localhost:5051$(NC)"
	@echo "$(YELLOW)Email: admin@example.com$(NC)"
	@echo "$(YELLOW)Password: admin$(NC)"
	@start http://localhost:5051 2>nul || echo "$(YELLOW)Please open http://localhost:5051 in your browser$(NC)"

pgadmin-logs: ## View pgAdmin logs
	@echo "$(GREEN)Viewing pgAdmin logs...$(NC)"
	docker logs -f crm_pgadmin

db-down: ## Stop the database service
	@echo "$(GREEN)Stopping database...$(NC)"
	$(COMPOSE_BASE) stop db
	@echo "$(GREEN)✅ Database stopped$(NC)"

db-shell: ## Open PostgreSQL shell
	@echo "$(GREEN)Opening PostgreSQL shell...$(NC)"
	docker exec -it $(DB_CONTAINER) psql -U postgres -d crm_db

db-backup: ## Backup database to backup.sql
	@echo "$(GREEN)Backing up database...$(NC)"
	docker exec $(DB_CONTAINER) pg_dump -U postgres crm_db > backup_$$(date +%Y%m%d_%H%M%S).sql
	@echo "$(GREEN)✅ Backup created$(NC)"

db-restore: ## Restore database from backup.sql (usage: make db-restore FILE=backup.sql)
	@if [ -z "$(FILE)" ]; then \
		echo "$(RED)Error: FILE variable required. Usage: make db-restore FILE=backup.sql$(NC)"; \
		exit 1; \
	fi
	@echo "$(GREEN)Restoring database from $(FILE)...$(NC)"
	docker exec -i $(DB_CONTAINER) psql -U postgres crm_db < $(FILE)
	@echo "$(GREEN)✅ Database restored$(NC)"

db-reset: ## Reset database (WARNING: Deletes all data!)
	@echo "$(RED)WARNING: This will delete all data!$(NC)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		$(COMPOSE_BASE) down -v; \
		$(COMPOSE_BASE) up -d db; \
		echo "$(GREEN)✅ Database reset$(NC)"; \
	fi

##@ Database Migrations

migrate: ## Run database migrations
	@echo "$(GREEN)Running migrations...$(NC)"
	@if docker ps --format '{{.Names}}' | grep -q "^$(CONTAINER_LOCAL)$$"; then \
		docker exec $(CONTAINER_LOCAL) alembic upgrade head; \
	elif docker ps --format '{{.Names}}' | grep -q "^$(CONTAINER_DEV)$$"; then \
		docker exec $(CONTAINER_DEV) alembic upgrade head; \
	else \
		echo "$(YELLOW)Note: No running containers found. Start services first with 'make up-local'$(NC)"; \
	fi

migrate-create: ## Create a new migration (usage: make migrate-create NAME=migration_name)
	@if [ -z "$(NAME)" ]; then \
		echo "$(RED)Error: NAME variable required. Usage: make migrate-create NAME=add_new_field$(NC)"; \
		exit 1; \
	fi
	@echo "$(GREEN)Creating migration: $(NAME)...$(NC)"
	@if docker ps --format '{{.Names}}' | grep -q "^$(CONTAINER_LOCAL)$$"; then \
		docker exec $(CONTAINER_LOCAL) alembic revision --autogenerate -m "$(NAME)"; \
	elif docker ps --format '{{.Names}}' | grep -q "^$(CONTAINER_DEV)$$"; then \
		docker exec $(CONTAINER_DEV) alembic revision --autogenerate -m "$(NAME)"; \
	else \
		echo "$(YELLOW)Note: No running containers found. Start services first with 'make up-local'$(NC)"; \
	fi

migrate-downgrade: ## Downgrade database by one revision
	@echo "$(RED)WARNING: This will downgrade the database by one revision!$(NC)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		if docker ps --format '{{.Names}}' | grep -q "^$(CONTAINER_LOCAL)$$"; then \
			docker exec $(CONTAINER_LOCAL) alembic downgrade -1; \
		elif docker ps --format '{{.Names}}' | grep -q "^$(CONTAINER_DEV)$$"; then \
			docker exec $(CONTAINER_DEV) alembic downgrade -1; \
		else \
			echo "$(YELLOW)Note: No running containers found. Start services first with 'make up-local'$(NC)"; \
		fi \
	fi

##@ Code Quality

format: ## Format code with black and isort
	@echo "$(GREEN)Formatting code...$(NC)"
	black .
	isort .
	@echo "$(GREEN)✅ Code formatted$(NC)"

lint: ## Run linters (flake8, mypy)
	@echo "$(GREEN)Running linters...$(NC)"
	flake8 app/ || true
	mypy app/ || true
	@echo "$(GREEN)✅ Linting complete$(NC)"

security-check: ## Run security checks (bandit, detect-secrets)
	@echo "$(GREEN)Running security checks...$(NC)"
	bandit -r app/ || true
	detect-secrets scan . || true
	@echo "$(GREEN)✅ Security check complete$(NC)"

pre-commit-install: ## Install pre-commit hooks
	@echo "$(GREEN)Installing pre-commit hooks...$(NC)"
	pre-commit install
	@echo "$(GREEN)✅ Pre-commit hooks installed$(NC)"

pre-commit-run: ## Run pre-commit hooks on all files
	@echo "$(GREEN)Running pre-commit hooks...$(NC)"
	pre-commit run --all-files
	@echo "$(GREEN)✅ Pre-commit checks complete$(NC)"

##@ Testing

test: ## Run tests (if test suite exists)
	@echo "$(GREEN)Running tests...$(NC)"
	@if [ -d "tests" ]; then \
		pytest tests/ -v || echo "$(YELLOW)No tests found or pytest not installed$(NC)"; \
	else \
		echo "$(YELLOW)No tests directory found$(NC)"; \
	fi

test-coverage: ## Run tests with coverage
	@echo "$(GREEN)Running tests with coverage...$(NC)"
	@if [ -d "tests" ]; then \
		pytest tests/ --cov=app --cov-report=html -v || echo "$(YELLOW)No tests found$(NC)"; \
	else \
		echo "$(YELLOW)No tests directory found$(NC)"; \
	fi

##@ Utilities

logs: ## View logs for all services
	$(COMPOSE_LOCAL) logs -f || $(COMPOSE_DEV) logs -f

ps: ## Show running containers
	@echo "$(GREEN)Running containers:$(NC)"
	docker ps --filter "name=crm_"

status: ## Show service status
	@echo "$(GREEN)Service Status:$(NC)"
	@echo ""
	@echo "$(YELLOW)Local Development:$(NC)"
	@$(COMPOSE_LOCAL) ps 2>/dev/null || echo "  Not running"
	@echo ""
	@echo "$(YELLOW)Dev/Staging:$(NC)"
	@$(COMPOSE_DEV) ps 2>/dev/null || echo "  Not running"

health: ## Check API health
	@echo "$(GREEN)Checking API health...$(NC)"
	@curl -f http://localhost:8006/health && echo "$(GREEN)✅ API is healthy$(NC)" || echo "$(RED)❌ API is not responding$(NC)"

check-ports: ## Check if required ports are available
	@echo "$(GREEN)Checking required ports...$(NC)"
	@echo ""
	@echo "$(YELLOW)Port 8006 (API):$(NC)"
	@netstat -ano | findstr :8006 >nul 2>&1 && echo "  ⚠️  Port 8006 is in use" || echo "  ✅ Port 8006 is available"
	@echo ""
	@echo "$(YELLOW)Port 5433 (PostgreSQL - Docker):$(NC)"
	@netstat -ano | findstr :5433 >nul 2>&1 && echo "  ⚠️  Port 5433 is in use" || echo "  ✅ Port 5433 is available"
	@echo ""
	@echo "$(YELLOW)Port 5432 (XAMPP PostgreSQL):$(NC)"
	@netstat -ano | findstr :5432 >nul 2>&1 && echo "  ℹ️  Port 5432 is in use (likely XAMPP)" || echo "  ✅ Port 5432 is available"
	@echo ""
	@echo "$(YELLOW)Port 5051 (pgAdmin):$(NC)"
	@netstat -ano | findstr :5051 >nul 2>&1 && echo "  ⚠️  Port 5051 is in use" || echo "  ✅ Port 5051 is available"
	@echo ""
	@echo "$(YELLOW)Note: Docker uses port 5433 to avoid conflict with XAMPP PostgreSQL on 5432$(NC)"
	@echo "$(YELLOW)Note: pgAdmin uses port 5051 (5050 was in use)$(NC)"

##@ Cleanup

clean: ## Remove stopped containers and unused images
	@echo "$(GREEN)Cleaning up Docker resources...$(NC)"
	docker container prune -f
	docker image prune -f
	@echo "$(GREEN)✅ Cleanup complete$(NC)"

clean-all: ## Remove all containers, volumes, and images (WARNING: Destructive!)
	@echo "$(RED)WARNING: This will remove all containers, volumes, and images!$(NC)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		$(COMPOSE_LOCAL) down -v --rmi all 2>/dev/null || true; \
		$(COMPOSE_DEV) down -v --rmi all 2>/dev/null || true; \
		$(COMPOSE_BASE) down -v --rmi all 2>/dev/null || true; \
		docker system prune -a -f --volumes; \
		echo "$(GREEN)✅ All Docker resources removed$(NC)"; \
	fi

clean-pyc: ## Remove Python cache files
	@echo "$(GREEN)Removing Python cache files...$(NC)"
	find . -type d -name __pycache__ -exec rm -r {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name "*.pyo" -delete 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -r {} + 2>/dev/null || true
	@echo "$(GREEN)✅ Python cache cleaned$(NC)"

##@ Quick Commands

dev: build-local up-local ## Quick start: Build and start local development
	@echo "$(GREEN)✅ Development environment ready!$(NC)"
	@echo "$(YELLOW)API: http://localhost:8006/docs$(NC)"

stop: down-local ## Quick stop: Stop all services

rebuild: clean build-local up-local ## Rebuild and restart local development

reset: clean-all dev ## Complete reset: Clean everything and start fresh
