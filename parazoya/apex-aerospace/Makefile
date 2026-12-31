.PHONY: test demo interop qualify package

test:
	PYTHONPATH=src python -m unittest discover -s tests -v

demo:
	PYTHONPATH=src python -m apex_aerospace demo

interop:
	PYTHONPATH=src python -m apex_aerospace interoperability

qualify:
	python scripts/qualify.py

package:
	python scripts/build_package.py
