IMAGE := life-expectancy-api:1.0.0
CONTAINER := life-expectancy-api
NETWORK := lifeexp-net
COMPOSE := docker compose -f monitoring/docker-compose.yml

.PHONY: help install run test smoke docker-build docker-run docker-stop docker-logs monitoring-up monitoring-down up down

help:
	@grep -E '^[a-z-]+:' Makefile | cut -d: -f1 | sort

install:
	pip install -r requirements-dev.txt

run:
	uvicorn app.main:app --reload

test:
	python -m pytest -q

smoke:
	curl -s localhost:8000/health
	curl -s -X POST localhost:8000/predict -H "Content-Type: application/json" -d @tests/sample_payload.json

docker-build:
	docker build -f docker/api/Dockerfile -t $(IMAGE) .

docker-run:
	docker network inspect $(NETWORK) >/dev/null 2>&1 || docker network create $(NETWORK)
	-docker rm -f $(CONTAINER)
	docker run -d --name $(CONTAINER) --network $(NETWORK) -p 8000:8000 \
		-v "$(CURDIR)/logs:/app/logs" $(IMAGE)

docker-stop:
	docker rm -f $(CONTAINER)

docker-logs:
	docker logs -f $(CONTAINER)

monitoring-up:
	$(COMPOSE) up -d

monitoring-down:
	$(COMPOSE) down

up: docker-build docker-run monitoring-up

down: monitoring-down docker-stop