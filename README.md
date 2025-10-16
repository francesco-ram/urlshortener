# URL Shortener Service

A production-ready URL shortener service with analytics, caching, and rate limiting.

## Features

- **URL Shortening**: Create short URLs with auto-generated or custom codes
- **Analytics**: Track clicks, IP addresses, and timestamps
- **Caching**: Redis caching for fast redirects
- **Rate Limiting**: Prevent abuse with IP-based rate limiting
- **Load Balancing**: Nginx reverse proxy
- **Database**: MySQL for persistent storage

## Tech Stack

- **FastAPI**: Modern Python web framework
- **MySQL**: Database for URLs and analytics
- **Redis**: Caching layer
- **Docker & Docker Compose**: Containerization
- **Nginx**: Reverse proxy and load balancer

## Quick Start

1. **Build and start services:**
   ```bash
   make up
   ```

2. **Create a shortened URL:**
   ```bash
   curl -X POST http://localhost/shorten \
     -H "Content-Type: application/json" \
     -d '{"url": "https://www.example.com"}'
   ```

3. **Access the shortened URL:**
   ```bash
   curl -L http://localhost/{short_code}
   ```

4. **View analytics:**
   ```bash
   curl http://localhost/api/stats/{short_code}
   ```

## Available Commands

- `make build` - Build Docker images
- `make up` - Start all services
- `make down` - Stop all services
- `make restart` - Restart all services
- `make logs` - View logs
- `make clean` - Remove all containers and volumes
- `make test` - Run API tests

## API Endpoints

- `POST /shorten` - Create shortened URL
- `GET /{short_code}` - Redirect to original URL
- `GET /api/stats/{short_code}` - Get analytics
- `GET /health` - Health check

## Architecture

The service uses Docker networking to connect:
- **Web**: FastAPI application (port 8000)
- **DB**: MySQL database (port 3306)
- **Redis**: Cache layer (port 6379)
- **Nginx**: Reverse proxy (port 80)

All services communicate over a dedicated Docker bridge network.
