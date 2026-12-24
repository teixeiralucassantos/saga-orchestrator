FROM python:3.12-slim

WORKDIR /app
COPY src ./src
COPY pyproject.toml .

ENV PYTHONPATH=/app/src
CMD ["python", "-c", "print('Orquestrador de saga -- importe saga_orchestrator no seu script.')"]
