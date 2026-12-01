PYTHON ?= python3
.PHONY: verify reproduce
verify:
	$(PYTHON) -m unittest discover -s tests -v
	$(PYTHON) -m tools.audit
	$(PYTHON) -m tools.sensitivity --verify-only
reproduce:
	$(PYTHON) -m tools.reproduce --workers 3
