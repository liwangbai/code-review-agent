.PHONY: install test lint format clean run-api run-mcp

# Install dependencies
install:
	uv sync

# Install with dev dependencies
install-dev:
	uv sync --dev

# Run all tests
test:
	uv run pytest -v

# Run tests with coverage
test-cov:
	uv run pytest -v --cov=code_review_agent --cov-report=term-missing

# Run a single test file
test-%:
	uv run pytest -v tests/$*

# Lint with ruff
lint:
	uv run ruff check src/ tests/

# Format with ruff
format:
	uv run ruff format src/ tests/

# Type check with mypy
typecheck:
	uv run mypy src/

# Clean build artifacts
clean:
	rm -rf dist/ build/ *.egg-info/ .pytest_cache/ .mypy_cache/ .ruff_cache/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

# Run API server
run-api:
	uv run code-review-agent --mode api

# Run MCP server (placeholder)
run-mcp:
	uv run code-review-agent --mode mcp
