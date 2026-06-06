FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# ── System dependencies ──────────────────────────────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ gfortran \
    libpq-dev libgomp1 \
    libffi-dev libssl-dev \
    curl git \
    && rm -rf /var/lib/apt/lists/*

# ── Python dependencies (core — excludes TF/PyTorch for fast build) ──────────
COPY requirements-docker.txt .
RUN pip install --upgrade pip setuptools wheel && \
    pip install -r requirements-docker.txt

# ── Application code ─────────────────────────────────────────────────────────
COPY . .

# ── Artifact directories ─────────────────────────────────────────────────────
RUN mkdir -p uploads artifacts/models artifacts/charts artifacts/reports

# ── Non-root user ─────────────────────────────────────────────────────────────
RUN addgroup --system --gid 1001 appgroup && \
    adduser --system --uid 1001 --gid 1001 appuser && \
    chown -R appuser:appgroup /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=90s --retries=5 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2", "--loop", "uvloop"]
