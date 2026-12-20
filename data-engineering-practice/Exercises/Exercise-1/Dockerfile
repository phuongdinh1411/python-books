# syntax=docker/dockerfile:1

# Pinned minor + distro; bump deliberately.
# requirements*.txt are generated from ../../pyproject.toml (uv export, see there).
FROM python:3.15-slim-bookworm AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Dependencies first so code changes don't invalidate this layer.
COPY requirements.txt .
RUN python -m pip install --require-hashes -r requirements.txt

# Unprivileged user; files it writes to a bind-mounted ./downloads are uid 1000.
# /app must be writable too (downloads/, .pytest_cache) - WORKDIR creates it as root.
RUN useradd --create-home --uid 1000 app && chown app:app /app

# ---- dev/test image: runtime deps + pytest ------------------------------------
FROM base AS dev
COPY requirements-dev.txt .
RUN python -m pip install --require-hashes -r requirements.txt -r requirements-dev.txt
COPY --chown=app:app . .
USER app
CMD ["python", "-m", "pytest"]

# ---- runtime image (default target) -------------------------------------------
FROM base AS runtime
COPY --chown=app:app . .
USER app
CMD ["python", "main.py"]
