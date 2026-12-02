
PYTHON ?= python3

.PHONY: examen-test examen-e2e

examen-test:
	mkdir -p resultados
	$(PYTHON) -m pytest examen/tests/unit -v --junitxml=resultados/unit.xml

examen-e2e:
	PYTHON=$(PYTHON) bash examen/tests/run-e2e.sh
