.PHONY: install test run report site serve
install: ; python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
test: ; .venv/bin/pytest -q
run: ; .venv/bin/agentchoice run --models haiku,sonnet,opus --workers 8
report: ; .venv/bin/agentchoice report latest -o results/REPORT.md
site: ; .venv/bin/agentchoice export-site latest -o site
serve: ; .venv/bin/agentchoice serve
