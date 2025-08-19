#!/bin/bash
# Code linting script

set -e

echo "🔍 Running code quality checks..."

# Check code formatting with black
echo "📝 Checking code formatting with black..."
uv run black --check backend/ main.py

# Lint code with ruff
echo "🔍 Linting code with ruff..."
uv run ruff check backend/ main.py

# Type checking with mypy
echo "🏷️  Type checking with mypy..."
uv run mypy backend/ main.py

echo "✅ All code quality checks passed!"