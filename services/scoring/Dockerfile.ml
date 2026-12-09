FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS build

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir --prefix=/install --index-url https://download.pytorch.org/whl/cpu \
    torch==2.11.0
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt transformers==5.24.1
# The inference process loads safetensors and does not install or compile Python packages.
RUN rm -rf /install/lib/python3.12/site-packages/setuptools* \
    /install/lib/python3.12/site-packages/pkg_resources \
    /install/lib/python3.12/site-packages/_distutils_hack \
    /install/lib/python3.12/site-packages/distutils-precedence.pth

FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*
RUN useradd --create-home --shell /usr/sbin/nologin app
WORKDIR /app
COPY --from=build /install /usr/local
COPY schemas/ ./schemas/
COPY services/scoring/ ./services/scoring/
USER app
EXPOSE 8000
ENV PYTHONPATH=/app
ENV M10_MODEL_PATH=/models/merged M10_REQUIRE_PRIMARY=1 HF_HUB_OFFLINE=1 \
    M10_TORCH_DEVICE=cpu M10_TORCH_DTYPE=float16 M10_QUANTIZATION=cpu-int8 \
    M10_MAX_NEW_TOKENS=96 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3 \
    TOKENIZERS_PARALLELISM=false M10_BATCH_DIMENSIONS=1
COPY --from=m10-model --chown=app:app / /models/merged/
RUN python -c 'import json,pathlib; from safetensors import safe_open; p=pathlib.Path("/models/merged"); shards=set(json.loads((p/"model.safetensors.index.json").read_text())["weight_map"].values()); assert shards; [list(safe_open(str(p/name), framework="pt").keys()) for name in sorted(shards)]'
CMD ["uvicorn", "services.scoring.src.api:app", "--host", "0.0.0.0", "--port", "8000"]
