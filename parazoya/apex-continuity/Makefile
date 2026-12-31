.PHONY: test demo converge compare invariants interop qualify package verify

test:
	PYTHONPATH=src python -m unittest discover -s tests -v

demo:
	PYTHONPATH=src python -m apex_continuity demo

converge:
	PYTHONPATH=src python -m apex_continuity converge

compare:
	PYTHONPATH=src python -m apex_continuity compare

invariants:
	PYTHONPATH=src python -m apex_continuity invariants

interop:
	PYTHONPATH=src python -m apex_continuity interoperability

qualify:
	python scripts/qualify.py

package:
	python scripts/build_package.py

verify:
	python scripts/verify_release.py
