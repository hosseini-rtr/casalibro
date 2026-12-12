dev:
	uv run fastapi dev

docker-up:
	docker compose up -d

docker-down:
	docker compose down

docker-up-b:
	docker compose up --build -d

docker-build:
	docker compose build

docker-logs:
	docker compose logs -f db

psql:
	docker exec -it casalibro-db psql -U casalibro -d casalibro

db-reset:
	docker compose down -v
	docker compose up -d

frontend-install:
	cd frontend && npm install

frontend-dev:
	cd frontend && npm run dev

frontend-build:
	cd frontend && npm run build
