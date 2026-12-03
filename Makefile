.PHONY: install test
install: ; python3 -m venv .venv && . .venv/bin/activate && pip install -e .
test: ; python3 -m pytest -q
