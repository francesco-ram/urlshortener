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
		-d '{"url": "https://www.example.com"}' | jq .
	@echo "\n\n2. Testing custom short code..."
	@curl -X POST http://localhost/shorten \
		-H "Content-Type: application/json" \
		-d '{"url": "https://www.google.com", "custom_code": "google"}' | jq .
	@echo "\n\n3. Getting stats (use one of the short codes above)..."
	@echo "Run: curl http://localhost/api/stats/{short_code} | jq ."
	@echo "\n\n4. Testing redirect (use one of the short codes above)..."
	@echo "Run: curl -L http://localhost/{short_code}"
