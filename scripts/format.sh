#!/bin/bash
# Code formatting script

set -e

echo "🔧 Running code quality tools..."

# Format code with black
echo "📝 Formatting code with black..."
uv run black backend/ main.py

# Sort imports and fix code issues with ruff
echo "🔍 Checking and fixing code issues with ruff..."
uv run ruff check backend/ main.py --fix

echo "✅ Code formatting complete!"