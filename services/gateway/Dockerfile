FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS build

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
ARG SECURITY_REFRESH=2026-12-05
RUN test -n "$SECURITY_REFRESH" && apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*
RUN useradd --create-home --shell /usr/sbin/nologin app
WORKDIR /app
COPY --from=build /install /usr/local
COPY schemas/ ./schemas/
COPY services/__init__.py ./services/__init__.py
COPY services/agentops/ ./services/agentops/
COPY services/gateway/ ./services/gateway/
COPY services/guardrails/ ./services/guardrails/
COPY services/collection/src/ ./services/collection/src/
COPY services/orchestration/ ./services/orchestration/
COPY services/profile/ ./services/profile/
COPY services/scoring/ ./services/scoring/
COPY services/verdict/ ./services/verdict/
COPY web/ ./web/
USER app
EXPOSE 8000
ENV PYTHONPATH=/app
CMD ["uvicorn", "services.gateway.src.main:app", "--host", "0.0.0.0", "--port", "8000"]
