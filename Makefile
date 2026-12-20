# Interview-prep checks. Run from the repository root: `make test-prep`.
PY ?= .venv/bin/python

.PHONY: algomonster-docs pages test-pages test-prep test-prep-docs test-prep-labs test-prep-inventory test-algomonster test-tradermath

test-prep: test-prep-inventory test-prep-docs test-prep-labs test-algomonster test-tradermath

test-prep-docs:       ## Markdown examples, drills, links (quant-prep/core)
	$(PY) -m unittest discover -s tests -p 'test_quant_prep_examples.py'

test-prep-labs:       ## each broken lab fails its check; each reference fix passes
	$(PY) -m unittest discover -s tests -p 'test_debugging_labs.py'

test-prep-inventory:  ## README counts match files
	$(PY) -m unittest discover -s tests -p 'test_prep_inventory.py'

test-algomonster:
	uv run pytest -q quant-prep/algomonster-quant-course

test-tradermath:      ## tradermath is its own uv project
	cd quant-prep/tradermath && uv run pytest -q

algomonster-docs:     ## regenerate the AlgoMonster module pages from the .py docstrings
	$(PY) tools/pages/gen_algomonster_docs.py

pages:                ## build the GitHub Pages site into _site/ (preview: python3 -m http.server -d _site 8000)
	PYTHON=$(PY) bash tools/pages/assemble.sh _site

test-pages:           ## Markdown book sites build, links resolve, pages render
	$(PY) -m unittest discover -s tests -p 'test_pages_build.py'
