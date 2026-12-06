.PHONY: doctor verify schema-export verify-cluster verify-delivery verify-docker verify-scheduled-evaluation verify-network-policy verify-rollout-policy collect-corpus audit-corpus build-index-manifest build-trend-report setup dev lint typecheck test test-integration test-e2e eval-rag eval-agents eval-model build deploy smoke-test rollback

PYTHON ?= python
STAGING_CONTEXT ?=
REGISTRY ?=
COMMIT ?=
CORPUS ?= data/local/corpus/cards.jsonl
RECOVERY_STATE ?= .staging-state/manual-release.json
GATEWAY_URL ?= http://127.0.0.1:8000
SMOKE_NICHE ?= education

doctor:
	python scripts/doctor.py

verify:
	python scripts/verify_docs.py

schema-export:
	python -m scripts.export_schemas

verify-cluster:
	$(PYTHON) scripts/verify_cluster.py --manifest-only

verify-delivery:
	$(PYTHON) scripts/verify_delivery.py

verify-docker:
	$(PYTHON) scripts/verify_docker.py

verify-scheduled-evaluation:
	$(PYTHON) scripts/verify_scheduled_evaluation.py

verify-network-policy:
	$(PYTHON) scripts/verify_network_policy.py

verify-rollout-policy:
	$(PYTHON) scripts/verify_rollout_policy.py

collect-corpus:
	$(PYTHON) -m scripts.collect_corpus --target 1500

audit-corpus:
	$(PYTHON) -m scripts.audit_corpus data/local/corpus/cards.jsonl --report data/local/corpus/audit.json

build-index-manifest:
	$(PYTHON) -m scripts.build_index_manifest data/local/corpus/cards.jsonl --output data/local/corpus/index-manifest.json

build-trend-report:
	$(PYTHON) -m scripts.build_trend_report data/local/corpus/cards.jsonl --output data/local/corpus/trend-report.json

setup:
	python scripts/doctor.py
	@echo "Baseline verified. Install requirements-dev.txt before running service checks."

dev:
	docker compose up --build --wait

lint:
	$(PYTHON) -m ruff check .

typecheck:
	$(PYTHON) -m mypy schemas services scripts

test:
	$(PYTHON) -m pytest -q

test-integration:
	$(PYTHON) -m pytest -q tests/profile tests/gateway tests/collection tests/retrieval tests/guardrails tests/agents

build:
	docker build --file services/gateway/Dockerfile --tag idea-validator-gateway:local .
	docker build --file services/profile/Dockerfile --tag idea-validator-profile:local .
	docker build --file services/collection/Dockerfile --tag idea-validator-collection:local .
	docker build --file services/retrieval/Dockerfile --tag idea-validator-retrieval:local .
	docker build --file services/guardrails/Dockerfile --tag idea-validator-guardrails:local .
	docker build --file services/agents/Dockerfile --tag idea-validator-agents:local .
	docker build --file services/orchestration/Dockerfile --tag idea-validator-orchestration:local .
	docker build --file services/scoring/Dockerfile --tag idea-validator-scoring:local .
	docker build --file services/verdict/Dockerfile --tag idea-validator-verdict:local .
	docker build --file services/agentops/Dockerfile --tag idea-validator-agentops:local .

eval-rag:
	$(PYTHON) -m scripts.evaluate_retrieval

deploy:
	$(PYTHON) -m scripts.render_staging_release --registry "$(REGISTRY)" --commit "$(COMMIT)" --suspend-schedules --output staging-release/manual
	$(PYTHON) -m scripts.deploy_staging_release --context "$(STAGING_CONTEXT)" --release staging-release/manual --niche "$(SMOKE_NICHE)" --corpus "$(CORPUS)" --state "$(RECOVERY_STATE)"
	$(PYTHON) scripts/verify_cluster.py --context "$(STAGING_CONTEXT)"
	$(PYTHON) -m scripts.deploy_staging_release --context "$(STAGING_CONTEXT)" --activate-schedules --state "$(RECOVERY_STATE)"

smoke-test test-e2e:
	$(PYTHON) -m scripts.smoke_core --base-url "$(GATEWAY_URL)" --niche "$(SMOKE_NICHE)"

rollback:
	$(PYTHON) -m scripts.deploy_staging_release --context "$(STAGING_CONTEXT)" --rollback --state "$(RECOVERY_STATE)"

eval-agents:
	$(PYTHON) -m pytest -q tests/agents tests/guardrails tests/orchestration
	$(PYTHON) -m scripts.evaluate_agent_behavior --output eval/results/agent-behavior.json

eval-model:
	@test -n "$(M10_COMPARISON_INPUT)" || (echo "Set M10_COMPARISON_INPUT to executed base/fine_tuned/hosted rows" && exit 1)
	$(PYTHON) scripts/compare_models.py --input "$(M10_COMPARISON_INPUT)" --output eval/results/model-comparison.json
