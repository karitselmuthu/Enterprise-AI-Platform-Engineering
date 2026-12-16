.PHONY: help setup lint format test test-unit test-phase test-boundary colima-start colima-stop phase-setup phase-deploy phase-validate phase-destroy check-env security-scan container-scan clean

PHASE ?= 01-api-gateway-ingress
PYTHON ?= python3
UV ?= uv

help: ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-18s\033[0m %s\n", $$1, $$2}'

check-env: ## Verify local tooling and memory-safe defaults
	@./scripts/check-env.sh

setup: ## Create virtual environment and install project dependencies with uv
	$(UV) venv --allow-existing
	$(UV) sync --all-extras

lint: ## Run ruff linter across shared, reference-app, phases, and tests
	$(UV) run ruff check shared reference-app phases tests

format: ## Format Python code with ruff
	$(UV) run ruff format shared reference-app phases tests

test-unit: ## Run fast local unit tests (shared + reference-app + active phase)
	$(UV) run pytest shared/tests reference-app/tests phases/$(PHASE)/tests/unit -v

test: ## Run unit tests across shared, reference-app, and all phases
	$(UV) run pytest shared/tests reference-app/tests -v
	@for dir in phases/*; do $(UV) run pytest "$$dir/tests/unit" -v; done

test-phase: ## Run full local test suite for PHASE=<phase-dir>
	$(UV) run pytest phases/$(PHASE)/tests -v

test-boundary: ## Run Level 2 phase-boundary integration tests
	$(UV) run pytest tests/boundary -v

colima-start: ## Start Colima with 8GB-Mac-friendly limits (2 CPU, 3GiB RAM)
	colima start --cpu 2 --memory 3 --disk 30

colima-stop: ## Stop Colima to reclaim host memory
	colima stop

phase-setup: ## Run setup.sh for PHASE=<phase-dir>
	./phases/$(PHASE)/scripts/setup.sh

phase-deploy: ## Run deploy.sh for PHASE=<phase-dir>
	./phases/$(PHASE)/scripts/deploy.sh

phase-validate: ## Run validate.sh for PHASE=<phase-dir>
	./phases/$(PHASE)/scripts/validate.sh

phase-destroy: ## Run destroy.sh for PHASE=<phase-dir>
	./phases/$(PHASE)/scripts/destroy.sh

security-scan: ## Run SAST, SCA, Secret, and IaC/Dockerfile checks
	./scripts/devsecops-scan.sh

container-scan: ## Build and scan PHASE=<phase-dir> container image (requires Colima/Docker)
	./scripts/devsecops-scan.sh --phase $(PHASE) --with-image

clean: ## Remove local Python caches and temporary artifacts
	find . -type d \( -name "__pycache__" -o -name ".pytest_cache" -o -name ".ruff_cache" \) -prune -exec rm -rf {} +
