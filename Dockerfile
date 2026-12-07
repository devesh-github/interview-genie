FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 IG_PRODUCTION=1 IG_SERVE_FRONTEND=1 IG_SECURE_COOKIE=1 IG_ALLOW_REGISTRATION=0 IG_ENFORCE_QUOTA=1 IG_AI_USER_DAILY=6 IG_AI_GLOBAL_DAILY=12
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 appuser
COPY backend/app ./app
COPY --from=frontend /build/dist /app/frontend/dist
USER appuser
EXPOSE 10000
CMD ["sh", "-c", "exec python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000} --workers 1 --no-proxy-headers"]
