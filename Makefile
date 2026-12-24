PYTHON ?= python3
CONFIG ?= config.json
MAZE_WHEEL ?=

.PHONY: install run debug clean lint lint-strict test package
install:
	$(PYTHON) -m pip install -e '.[dev]'
	$(if $(MAZE_WHEEL),$(PYTHON) -m pip install "$(MAZE_WHEEL)",@echo 'Set MAZE_WHEEL to the assigned wheel path to install it.')

run:
	$(PYTHON) pac-man.py "$(CONFIG)"

debug:
	$(PYTHON) -m pdb pac-man.py "$(CONFIG)"

clean:
	$(PYTHON) -c "from pathlib import Path; import shutil; p=Path('.'); [shutil.rmtree(d) for d in list(p.rglob('__pycache__')) if '.venv' not in d.parts and '.git' not in d.parts]; [shutil.rmtree(p/d,ignore_errors=True) for d in ('.pytest_cache','.mypy_cache','build')]"

lint:
	flake8 .
	mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	flake8 .
	mypy . --strict

test:
	$(PYTHON) -m pytest

package:
	$(PYTHON) package.py "$(MAZE_WHEEL)"
