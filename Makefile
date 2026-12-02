#################################################################################
# GLOBALS                                                                       #
#################################################################################

PROJECT_NAME = filecrunch
PYTHON_VERSION = 3.13
PYTHON_INTERPRETER = python


#################################################################################
# COMMANDS                                                                      #
#################################################################################

## Install Python dependencies with Poetry
.PHONY: requirements
requirements:
	$ poetry install


## Delete all compiled Python files + other trash files
.PHONY: clean
clean:
	@find . -type f -name "*.py[co]" -delete
	@find . -type d -name "__pycache__" -exec rm -r {} +
	@find . -type d -name ".ipynb_checkpoints" -exec rm -r {} +
	@find . -type d -name ".mypy_cache" -exec rm -r {} +
	@find . -type d -name ".pytest_cache" -exec rm -r {} +
	@find . -name "*:com.dropbox.attrs" -exec rm -r {} +
	@find . -name "*:Zone.Identifier" -exec rm -r {} +


## Delete all log files 
.PHONY: clean_log
clean_log:
	@find . -type f -name "*.log" -delete


## Inspect notebooks for malformed cell ids (created by VS Code or nbstripout)
.PHONY: nb_inspect_cell_id
nb_inspect_cell_id:
	@find . -type d -name ".ipynb_checkpoints" -prune -o \
			-type f -name "*.ipynb" -exec nb-uuid inspect {} +


## Fix notebooks malformed cell ids (created by VS Code or nbstripout)
.PHONY: nb_fix_cell_id
nb_fix_cell_id:
	@find . -type d -name ".ipynb_checkpoints" -prune -o \
			-type f -name "*.ipynb" -exec nb-uuid fix {} +


## Linting using mypy and pylint
.PHONY: lint
lint:
	mypy --strict src/
	pylint src/


## Format source code (not implemented)
.PHONY: format
format:
	@black .

.PHONY: format_dry_run
format_dry_run:
	@black --check .


## Run cli app tests 
.PHONY: smoke 
smoke:
	@./scripts/test_cli.sh all || { \
	  printf "\n\n====================== SMOKE TEST FAILED ======================\n"; \
	  printf "\nApp logs and data scrap can be inspected at './.test-cli'.\n"; \
	  printf "\nTo remove app logs and data scrap, run '$ make smoke-clear'.\n\n"; \
	  exit 1; \
	}

.PHONY: smoke-data-only 
smoke-data-only:
	@./scripts/test_cli.sh data


## Delete all data files created by processing raw data
.PHONY: smoke-clear
smoke-clear:
	@find .state/ -type d -name "files" -exec chmod +w {} +
	@rm -rf .state/files/
	@find .state/ -type d -name "*db" -exec chmod +w {} +
	@find .state/ -type d -name "*db" -exec rm -rf {} +
	@find data/ -type d -name "*crunched" -exec chmod +w {} +
	@find data/ -type d -name "*crunched" -exec rm -rf {} +
	@chmod -R u+w .test-cli 2>/dev/null|| true
	@rm -rf .test-cli
	@$(MAKE) --no-print-directory clean_log


## Run tests
.PHONY: test
test:
	python -m pytest tests


## Run code redundancy check
## Ignores directories, which, by its config nature, contains heavily repeated code.
.PHONY: symilar
symilar:
	@symilar $(shell find src/ -type f ! -path '*filecrunch/domain/bills/layouts/*')


## Generate the runtime dependency license inventory
# Fails if any runtime dependency does not use an allowed open-source license
.PHONY: deps-license-scan
deps-license-scan:
	@printf "\n\n====================== EXTERNAL DEPENDENCY LICENSES ======================\n"
	@./scripts/deps-license-scan.sh || { printf "\nREJECTED\n\n"; exit 1;}
	@printf "\nAPPROVED\n\n"


## Check all source code files have a license notice header
.PHONY: license-notice-check
license-notice-check:
	@python -m scripts.license.check

## Apply the license notice header to all source code files
.PHONY: license-notice-apply
license-notice-apply:
	@python -m scripts.license.apply

## Pre-commit procedures
# Soft diagnostics
.PHONY: precommit-check
precommit-check:
	@git diff --cached --check
	@$(MAKE) --no-print-directory license-notice-check
	@$(MAKE) --no-print-directory format_dry_run
	@$(MAKE) --no-print-directory symilar
	@$(MAKE) --no-print-directory deps-license-scan

## Strict pre-commit hook: block commits on any failure
.PHONY: git_precommit_hook
git_precommit_hook:
	@./scripts/git_enforce_staged.sh
	@git diff --cached --check
	@$(MAKE) license-notice-check
	@$(MAKE) format_dry_run
	@$(MAKE) symilar
	@$(MAKE) lint
	@$(MAKE) test
	@$(MAKE) smoke
# Enforces runtime dependencies use allowed open-source licenses:
	@$(MAKE) deps-license-scan
# Enforces all changes and new files are staged:
	@./scripts/git_enforce_staged.sh
	@$(MAKE) clean

#################################################################################
# Self Documenting Commands                                                     #
#################################################################################

.DEFAULT_GOAL := help

define PRINT_HELP_PYSCRIPT
import re, sys; \
lines = '\n'.join([line for line in sys.stdin]); \
matches = re.findall(r'\n## (.*)\n[\s\S]+?\n([a-zA-Z_-]+):', lines); \
print('Available rules:\n'); \
print('\n'.join(['{:25}{}'.format(*reversed(match)) for match in matches]))
endef
export PRINT_HELP_PYSCRIPT

help:
	@$(PYTHON_INTERPRETER) -c "${PRINT_HELP_PYSCRIPT}" < $(MAKEFILE_LIST)
