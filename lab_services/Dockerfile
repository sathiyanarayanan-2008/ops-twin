FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN pip install --no-cache-dir fastapi==0.115.6 uvicorn==0.34.0 httpx==0.28.1 psutil==6.1.1 pydantic==2.10.4

COPY lab_services /app/lab_services

RUN useradd --create-home --uid 10002 labsvc
USER labsvc

EXPOSE 9101 9102 9103
