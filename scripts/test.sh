#!/bin/bash
# Test runner script

set -e

echo "🧪 Running tests..."

# Run tests with pytest
echo "🔬 Running pytest..."
cd backend && uv run pytest tests/ -v

echo "✅ All tests passed!"