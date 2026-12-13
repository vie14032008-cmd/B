FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app
RUN pip install --no-cache-dir fastapi uvicorn pydantic
COPY services/shared /app/services/shared
COPY services/__init__.py /app/services/__init__.py
COPY services/clo-engine-service /app/services/clo-engine-service
WORKDIR /app/services/clo-engine-service
EXPOSE 8002
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8002"]
