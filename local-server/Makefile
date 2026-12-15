.PHONY: benchmark-canon help

REPORTS_DIR := reports
DATE := $(shell date +%Y%m%d)
CANON_DIR ?= datafiles/canon/software_architecture

help:
	@echo "Context Studio Benchmarking Makefile"
	@echo ""
	@echo "Targets:"
	@echo "  benchmark-canon                       Run the canon benchmark"
	@echo ""
	@echo "Example:"
	@echo "  make benchmark-canon"

benchmark-canon: create-reports
	@echo "=== Running canon-software-architecture benchmark (standalone) ==="
	python scripts/run_canon_benchmark.py \
		--canon-dir $(CANON_DIR) \
		--out $(REPORTS_DIR)/$(DATE)-canon.json

create-reports:
	@mkdir -p $(REPORTS_DIR)
	@echo "✓ Reports directory ready: $(REPORTS_DIR)"
