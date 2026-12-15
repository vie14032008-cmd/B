FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app
RUN pip install --no-cache-dir fastapi uvicorn pydantic openpyxl python-calamine python-docx pymupdf python-multipart
COPY services/shared /app/services/shared
COPY services/__init__.py /app/services/__init__.py
COPY services/ingestion-service /app/services/ingestion-service
WORKDIR /app/services/ingestion-service
EXPOSE 8001
CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port 8001 --workers ${UVICORN_WORKERS:-2} --backlog 2048"]
