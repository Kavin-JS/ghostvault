.PHONY: run test lint install uninstall clean

run:
	PYTHONPATH=src python3 -m ghostvault

test:
	python3 -m pytest -q

lint:
	ruff check .

install:
	./scripts/install.sh

uninstall:
	./scripts/uninstall.sh

clean:
	rm -rf build dist *.egg-info src/*.egg-info .pytest_cache .ruff_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
