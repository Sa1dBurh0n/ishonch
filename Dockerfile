FROM node:24-bookworm-slim AS web
WORKDIR /src
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM node:24-bookworm-slim AS ocr
WORKDIR /src
COPY backend/package*.json ./
RUN npm ci --omit=dev --no-audit --no-fund --ignore-scripts

FROM python:3.12-slim-bookworm
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY backend/requirements.txt backend/requirements.lock backend/
RUN pip install --no-cache-dir -r backend/requirements.txt -c backend/requirements.lock && useradd -m -u 10001 ishonch && mkdir /app/data && chown ishonch:ishonch /app/data
COPY --from=ocr /usr/local/bin/node /usr/local/bin/node
COPY --from=ocr --chown=ishonch:ishonch /src/node_modules/ backend/node_modules/
COPY backend/ backend/
COPY --from=web /src/dist/ frontend/dist/
USER ishonch
RUN node --version && python -c "import aiogram, fastapi, openai"
CMD ["sh","-c","exec python -m uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]
