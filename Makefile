.PHONY: create-env fetch-data prepare-data data run test lint

create-env:
	@echo "Creating virtual environment..."
	python3 -m venv venv
	. venv/bin/activate && python -m pip install -r requirements.txt

fetch-data:
	. venv/bin/activate && python scripts/fetch_data.py

prepare-data:
	. venv/bin/activate && python scripts/prepare_data.py

data:
	$(MAKE) fetch-data
	$(MAKE) prepare-data

run: prepare-data
	. venv/bin/activate && python app.py

test:
	PYTHONPATH=src venv/bin/python -m unittest discover -s tests -v

lint:
	PYLINTHOME=/tmp/pylint PYTHONPATH=src venv/bin/python -m pylint app.py scripts src tests
