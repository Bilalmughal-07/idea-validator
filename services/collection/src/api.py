"""M4/M5/M6 service health and policy boundary."""

from fastapi import FastAPI, HTTPException

from .policy import PolicyViolation, SourcePolicy

app = FastAPI(title="Idea Validator Collection Service", version="m4-m5-m6@v1")
policy = SourcePolicy(
    allowed_hosts=frozenset({"hacker-news.firebaseio.com", "api.github.com", "dev.to"})
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"service": "collection", "status": "ok", "version": "m4-m5-m6@v1"}


@app.get("/ready")
def ready() -> dict[str, str]:
    return {"service": "collection", "status": "ready", "version": "m4-m5-m6@v1"}


@app.get("/policy/check")
def check_policy(url: str) -> dict[str, str | bool]:
    try:
        host = policy.validate_url(url)
    except PolicyViolation as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    return {"allowed": True, "host": host}
