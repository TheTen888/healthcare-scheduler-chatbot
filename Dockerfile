# =============================================================================
# MULTI-STAGE DOCKERFILE FOR HEALTHCARE SCHEDULING APPLICATION
# Optimized for Google Cloud Run deployment
# =============================================================================

# -----------------------------------------------------------------------------
# STAGE 1: Build Frontend (Node.js)
# -----------------------------------------------------------------------------
FROM node:20-alpine AS frontend-builder

WORKDIR /app/frontend

# Copy package files first for better caching
COPY frontend/package*.json ./

# Install dependencies
RUN npm ci --silent

# Copy frontend source code
COPY frontend/ ./

# Build production bundle
RUN npm run build

# -----------------------------------------------------------------------------
# STAGE 2: Production (Python)
# -----------------------------------------------------------------------------
FROM python:3.11-slim AS production

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_ENV=production \
    PORT=8080

WORKDIR /app

# Install system dependencies required for some Python packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# =============================================================================
# COPY APPLICATION CODE - FROM backend/ DIRECTORY
# =============================================================================

# Copy main application files
COPY backend/app.py ./
COPY backend/config.py ./

# Copy models directory
COPY backend/models/ ./models/

# Copy routes directory
COPY backend/routes/ ./routes/

# Copy utils directory
COPY backend/utils/ ./utils/

# Copy data directory
COPY backend/data/ ./data/

# =============================================================================
# VERIFICATION - Prove directories exist in build logs
# =============================================================================
RUN echo "========================================" && \
    echo "VERIFICATION: Listing /app contents" && \
    echo "========================================" && \
    ls -la /app/ && \
    echo "========================================" && \
    echo "VERIFICATION: Listing /app/routes/" && \
    echo "========================================" && \
    ls -la /app/routes/ && \
    echo "========================================" && \
    echo "VERIFICATION: Testing Python imports" && \
    echo "========================================" && \
    python -c "import routes; print('SUCCESS: routes module imported')" && \
    python -c "from routes.auth import auth_bp; print('SUCCESS: auth_bp imported')" && \
    python -c "from routes.chat import chat_bp; print('SUCCESS: chat_bp imported')" && \
    echo "========================================"

# Copy built frontend from Stage 1
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

# Verify frontend was copied
RUN echo "VERIFICATION: Frontend dist" && ls -la /app/frontend/dist/

# Create non-root user for security
RUN useradd --create-home --shell /bin/bash appuser && \
    chown -R appuser:appuser /app
USER appuser

# Expose port (Cloud Run uses PORT env var)
EXPOSE 8080

# Health check endpoint
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/api/health')" || exit 1

# Run with gunicorn (production WSGI server)
CMD exec gunicorn \
    --bind :$PORT \
    --workers 1 \
    --threads 8 \
    --timeout 0 \
    --access-logfile - \
    --error-logfile - \
    "app:app"
