set shell := ["bash", "-cu"]

# API on :8090 and the Vite preview on :8080
dev:
    sh scripts/dev.sh

# Sanic only
api:
    uv run liz-x

# Create tables and the opening floor
seed:
    uv run python -m liz_x.seed

# Frontend typecheck
fe-check:
    cd fe && npm run typecheck
