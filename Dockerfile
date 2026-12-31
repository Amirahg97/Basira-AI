FROM node:22-alpine AS frontend-build

WORKDIR /build/frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund

ARG VITE_BASIRA_PUBLIC_DEMO_ONLY=1
ENV VITE_BASIRA_PUBLIC_DEMO_ONLY=$VITE_BASIRA_PUBLIC_DEMO_ONLY

COPY frontend/ ./
RUN npm run build


FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    BASIRA_PUBLIC_DEMO_ONLY=1 \
    PORT=8000

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && adduser --disabled-password --gecos "" basira

COPY backend/ ./backend/
COPY data/ ./data/
COPY --from=frontend-build /build/frontend/dist ./frontend/dist

USER basira

EXPOSE 8000

CMD ["sh", "-c", "exec python -m uvicorn backend.app.main:app --no-access-log --host 0.0.0.0 --port ${PORT:-8000}"]
