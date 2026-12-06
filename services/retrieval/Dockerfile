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
COPY services/collection/ ./services/collection/
COPY services/retrieval/ ./services/retrieval/
COPY schemas/ ./schemas/
COPY services/agentops/ ./services/agentops/
COPY services/gateway/ ./services/gateway/
COPY services/orchestration/ ./services/orchestration/
COPY services/profile/ ./services/profile/
COPY services/scoring/src/ ./services/scoring/src/
COPY services/verdict/ ./services/verdict/
COPY scripts/ ./scripts/
COPY eval/ ./eval/
USER app
EXPOSE 8000
ENV PYTHONPATH=/app
CMD ["uvicorn", "services.retrieval.src.api:app", "--host", "0.0.0.0", "--port", "8000"]
