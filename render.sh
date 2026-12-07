#!/usr/bin/env sh
set -eu

PROJECT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
SPEC=${1:-examples/ModernPINN/navier_stokes.toml}
OUTPUT=${2:-}

cd "$PROJECT_ROOT"
if [ -n "$OUTPUT" ]; then
  python3 -m plotneuralnet render "$SPEC" --output "$OUTPUT"
else
  python3 -m plotneuralnet render "$SPEC"
fi
