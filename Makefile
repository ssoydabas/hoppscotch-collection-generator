.PHONY: help install init validate generate clean

# Default Python command (uses uv if available, falls back to python)
PYTHON := $(shell command -v uv >/dev/null 2>&1 && echo "uv run python" || echo "python")

# Default output file
OUTPUT := output.json

# Default config and requests files
CONFIG := src/files/config.yaml
REQUESTS := src/files/requests.yaml

help: ## Show this help message
	@echo "Hoppscotch Collection Generator - Available Commands:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'
	@echo ""
	@echo "Examples:"
	@echo "  make install    # Set up the environment"
	@echo "  make init      # Initialize project with template files"
	@echo "  make validate  # Validate YAML files"
	@echo "  make generate  # Generate collection JSON"

install: ## Install dependencies using uv
	@echo "📦 Installing dependencies..."
	@uv sync
	@echo "✅ Installation complete!"

init: ## Initialize project with template files
	@echo "🚀 Initializing project..."
	@$(PYTHON) src/generator.py --init
	@echo "✅ Project initialized!"

validate: ## Validate YAML files without generating JSON
	@echo "🔍 Validating YAML files..."
	@$(PYTHON) src/generator.py --validate

generate: ## Generate Hoppscotch collection JSON (default: output.json)
	@echo "🚀 Generating Hoppscotch collection..."
	@$(PYTHON) src/generator.py --generate --output $(OUTPUT)
	@echo "✅ Collection generated: $(OUTPUT)"

generate-custom: ## Generate with custom output file (usage: make generate-custom OUTPUT=my-collection.json)
	@echo "🚀 Generating Hoppscotch collection..."
	@$(PYTHON) src/generator.py --generate --output $(OUTPUT)
	@echo "✅ Collection generated: $(OUTPUT)"

generate-with-files: ## Generate with custom config/requests (usage: make generate-with-files CONFIG=config1.yaml REQUESTS=requests1.yaml OUTPUT=collection1.json)
	@echo "🚀 Generating Hoppscotch collection..."
	@$(PYTHON) src/generator.py --generate --config $(CONFIG) --requests $(REQUESTS) --output $(OUTPUT)
	@echo "✅ Collection generated: $(OUTPUT)"

clean: ## Remove generated files and virtual environment
	@echo "🧹 Cleaning up..."
	@rm -f output.json
	@rm -rf .venv
	@echo "✅ Cleanup complete!"

setup: install init ## Set up the project (install dependencies and initialize)

all: validate generate ## Validate and generate collection
