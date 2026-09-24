.PHONY: create-env fetch-data prepare-data data refresh-data run test lint compose-up compose-down compose-refresh

UV ?= uv
UV_CACHE_DIR ?= $(CURDIR)/.uv-cache
UV_RUN = $(UV) run --locked

export UV_CACHE_DIR

create-env:
	$(UV) sync

fetch-data:
	$(UV_RUN) python scripts/fetch_data.py

prepare-data:
	$(UV_RUN) python scripts/prepare_data.py

data:
	$(MAKE) fetch-data
	$(MAKE) prepare-data


refresh-data:
	$(UV_RUN) python scripts/run_refresh.py --refresh

run: prepare-data
	$(UV_RUN) python app.py

test:
	PYTHONPATH=src $(UV_RUN) python -m unittest discover -s tests -v

lint:
	PYLINTHOME=/tmp/pylint PYTHONPATH=src $(UV_RUN) pylint app.py scripts src tests

compose-up:
	docker compose up --build dashboard

compose-down:
	docker compose down

compose-refresh:
	docker compose --profile pipeline run --rm refresh
