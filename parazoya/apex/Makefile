.PHONY: test demo qualify package

test:
	PYTHONPATH=src python -m unittest discover -s tests -v

demo:
	PYTHONPATH=src python -m apex demo

qualify:
	python scripts/qualify.py

package:
	python scripts/build_package.py
