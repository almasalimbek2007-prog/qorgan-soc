# Single-container deployment (Render, Railway, any VPS): React build served by FastAPI.
# For local development / the lab use docker-compose.yml instead.
FROM node:22-alpine AS ui
WORKDIR /ui
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    STATIC_DIR=/app/static SAMPLE_DATA_DIR=/app/sample-data FORWARDED_ALLOW_IPS=*
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY sample-data/ /app/sample-data/
COPY --from=ui /ui/dist /app/static
RUN useradd --create-home --uid 10001 qorgan && chown -R qorgan /app
USER qorgan
EXPOSE 8000
# FORWARDED_ALLOW_IPS=* : the hosting platform's load balancer is the only way in, so trust its X-Forwarded-For.
CMD ["sh", "-c", "alembic upgrade head && python -m app.cli bootstrap && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers"]
