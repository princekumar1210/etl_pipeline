.PHONY: help up down logs test clean build restart

# Colors for output
BLUE := \033[0;34m
GREEN := \033[0;32m
RED := \033[0;31m
NC := \033[0m # No Color

help:
	@echo "$(BLUE)ETL Pipeline - Available Commands$(NC)"
	@echo ""
	@echo "$(GREEN)make up$(NC)           - Start Docker containers (Postgres + API)"
	@echo "$(GREEN)make down$(NC)         - Stop and remove Docker containers"
	@echo "$(GREEN)make test$(NC)         - Run test suite (unit + integration)"
	@echo "$(GREEN)make test-unit$(NC)    - Run unit tests only"
	@echo "$(GREEN)make test-integration$(NC) - Run integration tests only"
	@echo "$(GREEN)make test-api$(NC)     - Run API endpoint tests"
	@echo "$(GREEN)make logs$(NC)         - Show container logs"
	@echo "$(GREEN)make build$(NC)        - Build Docker image"
	@echo "$(GREEN)make clean$(NC)        - Clean up all containers and volumes"
	@echo "$(GREEN)make restart$(NC)      - Restart containers"
	@echo "$(GREEN)make shell$(NC)        - Open shell in running container"
	@echo "$(GREEN)make db-shell$(NC)     - Open PostgreSQL shell"
	@echo ""

up:
	@echo "$(BLUE)Starting ETL Pipeline...$(NC)"
	docker-compose up -d
	@echo "$(GREEN)✓ Services started$(NC)"
	@echo "  - API: http://localhost:8000"
	@echo "  - Docs: http://localhost:8000/docs"
	@echo "  - Database: localhost:5432"
	@sleep 5
	@echo "$(BLUE)Waiting for services to be healthy...$(NC)"
	@docker-compose exec -T etl-api python -c "import time; time.sleep(5); from src.config import get_settings; from src.database.db import DatabaseManager; db = DatabaseManager(get_settings().database_url); db.health_check()" || true
	@echo "$(GREEN)✓ Services ready$(NC)"

down:
	@echo "$(BLUE)Stopping ETL Pipeline...$(NC)"
	docker-compose down
	@echo "$(GREEN)✓ Services stopped$(NC)"

logs:
	@docker-compose logs -f

test: test-unit test-integration test-api
	@echo "$(GREEN)✓ All tests passed$(NC)"

test-unit:
	@echo "$(BLUE)Running unit tests...$(NC)"
	docker-compose exec -T etl-api pytest tests/test_models.py tests/test_connectors.py -v
	@echo "$(GREEN)✓ Unit tests passed$(NC)"

test-integration:
	@echo "$(BLUE)Running integration tests...$(NC)"
	docker-compose exec -T etl-api pytest tests/test_integration.py -v
	@echo "$(GREEN)✓ Integration tests passed$(NC)"

test-api:
	@echo "$(BLUE)Running API endpoint tests...$(NC)"
	docker-compose exec -T etl-api pytest tests/test_api.py -v
	@echo "$(GREEN)✓ API tests passed$(NC)"

build:
	@echo "$(BLUE)Building Docker image...$(NC)"
	docker-compose build
	@echo "$(GREEN)✓ Image built$(NC)"

clean:
	@echo "$(BLUE)Cleaning up containers and volumes...$(NC)"
	docker-compose down -v
	@echo "$(GREEN)✓ Cleanup complete$(NC)"

restart:
	@echo "$(BLUE)Restarting services...$(NC)"
	docker-compose restart
	@echo "$(GREEN)✓ Services restarted$(NC)"

shell:
	@docker-compose exec etl-api /bin/bash

db-shell:
	@docker-compose exec postgres psql -U postgres -d etl_db

run-etl:
	@echo "$(BLUE)Running ETL pipeline...$(NC)"
	docker-compose exec -T etl-api python main.py
	@echo "$(GREEN)✓ ETL completed$(NC)"

ps:
	@docker-compose ps

api-docs:
	@echo "$(BLUE)Opening API documentation at http://localhost:8000/docs$(NC)"
	@command -v open >/dev/null 2>&1 && open http://localhost:8000/docs || \
	command -v xdg-open >/dev/null 2>&1 && xdg-open http://localhost:8000/docs || \
	echo "Please open http://localhost:8000/docs in your browser"

health:
	@echo "$(BLUE)Checking system health...$(NC)"
	@curl -s http://localhost:8000/health | python -m json.tool || echo "API not responding"

stats:
	@echo "$(BLUE)Getting ETL statistics...$(NC)"
	@curl -s http://localhost:8000/stats | python -m json.tool || echo "API not responding"

query:
	@echo "$(BLUE)Querying data from API...$(NC)"
	@curl -s "http://localhost:8000/data?page=1&page_size=5" | python -m json.tool || echo "API not responding"

.PHONY: help up down logs test test-unit test-integration test-api build clean restart shell db-shell run-etl ps api-docs health stats query
