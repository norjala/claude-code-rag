#!/bin/bash
# Full code quality pipeline

set -e

echo "🚀 Running full code quality pipeline..."

# Run formatting
echo "📝 Step 1: Code formatting..."
./scripts/format.sh

# Run linting
echo "🔍 Step 2: Code quality checks..."
./scripts/lint.sh

# Run tests
echo "🧪 Step 3: Running tests..."
./scripts/test.sh

echo "🎉 All quality checks passed! Your code is ready for commit."