PYTHON ?= python3
.PHONY: verify reproduce
verify:
	$(PYTHON) -m comparisons.city_transfer.audit
	$(PYTHON) -m comparisons.field_times
	$(PYTHON) -m comparisons.explorer
	$(PYTHON) -m comparisons.prior_days
	$(PYTHON) -m unittest discover -s tests -v
	$(PYTHON) -m tools.audit
	$(PYTHON) -m tools.sensitivity --verify-only
reproduce:
	$(PYTHON) -m tools.reproduce --workers 3

.PHONY: verify-guard
verify-guard:
	$(PYTHON) -m comparisons.guard_panel
	$(PYTHON) -m comparisons.service_guard --workers 2
