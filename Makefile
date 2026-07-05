.PHONY: setup demo test eval mcp ui quality

setup:
	python3 -m venv .venv
	./.venv/bin/python -m pip install -e ".[all]"

demo:
	./.venv/bin/plantops demo

test:
	./.venv/bin/python -m pytest -vv --cov=plantops_guardian

eval:
	./.venv/bin/python scripts/run_evals.py

mcp:
	./.venv/bin/python scripts/smoke_test_mcp.py

ui:
	./.venv/bin/streamlit run app.py

quality:
	./.venv/bin/python -m ruff check src tests scripts app.py
	./.venv/bin/python -m pytest
	./.venv/bin/python scripts/run_evals.py
	./.venv/bin/python scripts/smoke_test_mcp.py

