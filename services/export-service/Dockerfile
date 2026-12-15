FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app
RUN apt-get update && apt-get install -y --no-install-recommends fonts-liberation && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir fastapi uvicorn pydantic openpyxl python-docx pymupdf
COPY services/shared /app/services/shared
COPY services/__init__.py /app/services/__init__.py
COPY Project/excel_templates /app/Project/excel_templates
COPY services/export-service /app/services/export-service
WORKDIR /app/services/export-service
EXPOSE 8003
CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port 8003 --workers ${UVICORN_WORKERS:-2} --backlog 2048"]
