# ==============================================================================
# VocalSense AI Backend - Production Multi-Stage Dockerfile
# ==============================================================================

# Stage 1: Build Dependencies
FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Stage 2: Final Production Runtime
FROM python:3.11-slim AS runner

LABEL maintainer="VocalSense AI Engineering Team"
LABEL version="2.0.0"
LABEL description="Production-grade FastAPI audio analysis & AI vocal coach service"

WORKDIR /app

# Install runtime libraries
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Create dedicated non-root user
RUN groupadd -g 10001 vocalsense && \
    useradd -u 10001 -g vocalsense -s /bin/bash -m vocalsense

# Copy installed Python packages from builder
COPY --from=builder /root/.local /home/vocalsense/.local

# Ensure path includes user-installed packages
ENV PATH=/home/vocalsense/.local/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000

# Copy application source code & ensure uploads directory is writable by non-root user
COPY --chown=vocalsense:vocalsense . /app
RUN mkdir -p /app/uploads/takes /app/uploads/avatars && \
    chown -R vocalsense:vocalsense /app

# Switch to non-root user
USER vocalsense

EXPOSE 8000

# Container healthcheck
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health', timeout=4)" || exit 1

# Production Entrypoint with Uvicorn Worker (single worker avoids startup DDL race & fits 512MB tier)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--proxy-headers", "--forwarded-allow-ips", "*"]
