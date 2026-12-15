FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app
RUN apt-get update && apt-get install -y --no-install-recommends fonts-liberation && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir fastapi uvicorn pydantic PyJWT httpx python-multipart openpyxl python-calamine python-docx pymupdf
COPY services /app/services
COPY Project/excel_templates /app/Project/excel_templates
WORKDIR /app/services/api-gateway
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port 8000 --workers ${GATEWAY_WORKERS:-1} --limit-concurrency ${GATEWAY_LIMIT_CONCURRENCY:-500} --backlog 2048"]
