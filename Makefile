.DEFAULT_GOAL := help

# Запуск локально с установкой зависимостей
run:
	pip install -r requirements.txt
	python app.py

# Сборка Docker-образа
build:
	docker build -t db-miroslav .

# Запуск контейнеров в фоне
up:
	docker compose up -d

# Остановка контейнеров
down:
	docker compose down

# Запуск бэкапа БД
backup:
	bash backup.sh

# Запуск бэкапа через Docker
backup-docker:
	docker compose --profile backup run --rm backup

# Логи контейнеров
logs:
	docker compose logs -f

# Очистка кэша Python
clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true

# Список доступных команд
help:
	@echo "Доступные команды:"
	@echo "  make run           - Локальный запуск (pip install + python app.py)"
	@echo "  make build         - Сборка Docker-образа"
	@echo "  make up            - Запуск контейнеров (docker compose up -d)"
	@echo "  make down          - Остановка контейнеров"
	@echo "  make backup        - Бэкап БД (локально)"
	@echo "  make backup-docker - Бэкап БД (через Docker)"
	@echo "  make logs          - Логи контейнеров (docker compose logs -f)"
	@echo "  make clean         - Удалить __pycache__ и .pyc"
	@echo "  make help          - Эта справка"

.PHONY: run build up down backup backup-docker logs clean help
