FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app
RUN pip install --no-cache-dir fastapi uvicorn pydantic httpx
COPY services/shared /app/services/shared
COPY services/__init__.py /app/services/__init__.py
COPY services/agent-service /app/services/agent-service
WORKDIR /app/services/agent-service
EXPOSE 8004
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8004"]
