.PHONY: build up down restart logs clean test help

help:
	@echo "URL Shortener Service - Available Commands:"
	@echo "  make build    - Build Docker images"
	@echo "  make up       - Start all services"
	@echo "  make down     - Stop all services"
	@echo "  make restart  - Restart all services"
	@echo "  make logs     - View logs from all services"
	@echo "  make clean    - Remove all containers, volumes, and images"
	@echo "  make test     - Run test requests"

build:
	@echo "Building Docker images..."
	docker-compose build

up:
	@echo "Starting services..."
	docker-compose up -d
	@echo "Waiting for services to be healthy..."
	@sleep 5
	@echo "Services started! Access the API at http://localhost"

down:
	@echo "Stopping services..."
	docker-compose down

restart: down up

logs:
	docker-compose logs -f

clean:
	@echo "Cleaning up..."
	docker-compose down -v
	docker system prune -f
	@echo "Cleanup complete!"

test:
	@echo "Testing URL Shortener API..."
	@echo "\n1. Creating shortened URL..."
	@curl -X POST http://localhost/shorten \
		-H "Content-Type: application/json" \
		-d '{"url": "https://www.google.com", "custom_code": "google"}' | jq .
	@echo "Run: curl http://localhost/api/stats/google | jq ."
	@echo "Run: curl -L http://localhost/google"
