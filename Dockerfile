# ─────────────────────────────────────────────────────────────────────────────
# Pakistan E-Commerce BI System — Dockerfile
# Single-container: generates data + serves Streamlit dashboard
# Build : docker build -t pk-ecommerce-bi .
# Run   : docker run -p 8501:8501 pk-ecommerce-bi
# ─────────────────────────────────────────────────────────────────────────────

FROM python:3.11-slim

# System deps (psycopg2-binary is self-contained, no libpq needed)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python deps first (layer-cached separately from code)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY etl_pipeline.py          .
COPY validate_pipeline.py     .
COPY streamlit_dashboard.py   .
COPY schema.sql               .
COPY analytics_queries.sql    .
COPY .env.example             .env

# Generate data at image build time (seed=42 → reproducible layer)
RUN python etl_pipeline.py && python validate_pipeline.py

# Streamlit config
ENV STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

CMD ["streamlit", "run", "streamlit_dashboard.py"]
