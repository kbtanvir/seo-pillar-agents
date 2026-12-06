VENV := .venv
BIN := $(VENV)/bin

.PHONY: demo test clean

$(BIN)/seo-pillar-agents: pyproject.toml
	@if command -v uv >/dev/null 2>&1; then \
		uv venv $(VENV) -q && uv pip install -q -p $(BIN)/python -e ".[dev]"; \
	else \
		python3 -m venv $(VENV) && $(BIN)/pip install -q -e ".[dev]"; \
	fi

# Whole flow on canned data: no API key, no network.
demo: $(BIN)/seo-pillar-agents
	$(BIN)/seo-pillar-agents --demo

test: $(BIN)/seo-pillar-agents
	$(BIN)/pytest -q

clean:
	rm -rf $(VENV) export
