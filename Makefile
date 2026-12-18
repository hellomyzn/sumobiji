include .env
export $(shell sed 's/=.*//' .env)

up:
	docker compose up -d --build
down:
	docker compose down
build:
	docker compose build --no-cache --force-rm
exec:
	docker compose exec workspace bash
logs:
	docker compose logs -f
run:
	@make up
	@echo "Waiting for container to be ready..."
	@sleep 2
	docker compose exec workspace bash -c "python main.py"
	@make down
test:
	@make up
	@echo "Waiting for container to be ready..."
	@sleep 2
	docker compose exec workspace bash -c "pytest"
	@make down
lint:
	@make up
	@echo "Waiting for container to be ready..."
	@sleep 2
	docker compose exec workspace bash -c "ruff check . && mypy ."
	@make down
check:
	@make up
	@echo "Waiting for container to be ready..."
	@sleep 2
	docker compose exec workspace bash -c "python tools/check_settings.py"
	@make down
