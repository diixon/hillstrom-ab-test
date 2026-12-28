PY := PYTHONPATH=src python3

.PHONY: help analyse test clean
help:
	@grep -E '^[a-z-]+:.*?## ' $(MAKEFILE_LIST) | sed 's/:.*## /\t/'

analyse: ## download the data, run the analysis, write the memo and the tables
	$(PY) -m abtest.analysis

test: ## run the statistics tests
	$(PY) -m pytest tests -q

chart: ## redraw docs/evidence/visit-rate-by-arm.png from reports/results.json
	$(PY) scripts/make_chart.py

clean: ## remove the download and the generated reports
	rm -f data/*.csv reports/*.json reports/*.md reports/*.csv
