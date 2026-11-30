.PHONY: doctor verify schema-export setup dev lint typecheck test test-integration test-e2e eval-rag eval-agents eval-model build deploy smoke-test rollback

doctor:
	python scripts/doctor.py

verify:
	python scripts/verify_docs.py

schema-export:
	python -m scripts.export_schemas

setup:
	python scripts/doctor.py
	@echo "Baseline verified. Service dependency installation is added with Phase 1."

dev:
	@echo "Development services are not implemented yet; see harness/PROJECT_STATE.json."
	@exit 1

lint typecheck test test-integration test-e2e eval-rag eval-agents eval-model build deploy smoke-test rollback:
	@echo "Target '$@' is pending its phase implementation; it will fail closed until then."
	@exit 1
