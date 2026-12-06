PY ?= python3

.PHONY: install demo test

install:
	$(PY) -m pip install -e ".[dev]"

demo: install
	$(PY) -m seo_pillar_agents --demo

test: install
	$(PY) -m pytest -q
