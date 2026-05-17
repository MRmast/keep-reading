.PHONY: dev build stop clean install lint format

# Development
dev:
	@echo "Installing dependencies..."
	cd apps/agent && pip install -r requirements.txt
	cd apps/web && pnpm install
	@echo "Starting services..."
	cd apps/agent && python main.py &
	cd apps/web && pnpm dev &
	@echo "API: http://localhost:8000, Web: http://localhost:5173"

dev-docker:
	docker-compose up -d

stop:
	docker-compose down
	pkill -f "python main.py" || true
	pkill -f "vite" || true

# Build
build:
	cd apps/web && pnpm build

# Install dependencies
install:
	cd apps/agent && pip install -r requirements.txt
	cd apps/web && pnpm install

# Lint
lint:
	cd apps/web && pnpm lint || true

test:
	cd apps/agent && pytest -v

# Clean
clean:
	rm -rf apps/web/node_modules
	rm -rf apps/web/dist
	rm -rf apps/agent/data/*.db
	docker-compose down -v
