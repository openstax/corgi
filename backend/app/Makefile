.PHONY: default
default: help

.PHONY: help
help:
	@echo "make help		Show this help message"
	@echo "make clean-pyc	Clean pyc files from every directory"
	@echo "install_main_requirements	Install core app dependencies"
	@echo "install_dev_requirements	Install developer dependencies"

.PHONY: clean-pyc
clean-pyc: ## remove Python file artifacts
	find . -name '*.pyc' -exec rm -f {} +
	find . -name '*.pyo' -exec rm -f {} +
	find . -name '*~' -exec rm -f {} +
	find . -name '__pycache__' -exec rm -fr {} +

.PHONY: check-uv
check-uv:
	@expected="$$(cat .uv-version)"; actual="$$(uv --version | awk '{print $$2}')"; \
	  test "$$actual" = "$$expected" || { echo "Expected uv $$expected, found $$actual" >&2; exit 1; }

.PHONY: install_main_requirements
install_main_requirements: check-uv
	uv sync --locked --no-dev

.PHONY: install_dev_requirements
install_dev_requirements: check-uv
	uv sync --locked
