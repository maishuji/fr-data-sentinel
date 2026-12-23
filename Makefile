.PHONY: create-env fetch-data housing-data refresh-housing-data prepare-data data refresh-data run demo demo-fixture test lint compose-up compose-down compose-refresh smoke-image

UV ?= uv
UV_CACHE_DIR ?= $(CURDIR)/.uv-cache
UV_RUN = $(UV) run --locked
GOLD_DIR = $(or $(FRANCE_DASHBOARD_DATA_DIR),data/gold)
DEMO_HOST ?= 127.0.0.1

export UV_CACHE_DIR

create-env:
	$(UV) sync

fetch-data:
	$(UV_RUN) python scripts/fetch_data.py

# Housing sources (docs/prd/housing.md): about 1 GB, fetched only on request.
# Run it again after each DVF release (April, October): retired years stay archived.
HOUSING_SOURCES = --source dgfip_dvf --source dgfip_rei --source contours_departements --source eurostat_hicp_monthly_fr

housing-data:
	$(UV_RUN) python scripts/fetch_data.py $(HOUSING_SOURCES)

refresh-housing-data:
	$(UV_RUN) python scripts/fetch_data.py --refresh $(HOUSING_SOURCES)

prepare-data:
	$(UV_RUN) python scripts/prepare_data.py

data:
	$(MAKE) fetch-data
	$(MAKE) prepare-data


refresh-data:
	$(UV_RUN) python scripts/run_refresh.py --refresh

# Serve the existing Gold table. Run `make prepare-data` first to rebuild it.
run:
	@test -f "$(GOLD_DIR)/indicators.csv" || { \
		echo "No Gold data in $(GOLD_DIR)."; \
		echo "  make demo          start now from the committed sample"; \
		echo "  make data          download every source (about 550 MB) and prepare Gold"; \
		echo "  make prepare-data  rebuild Gold from sources already downloaded"; \
		exit 1; }
	$(UV_RUN) python app.py

# Serve the committed sample; data/ is neither read nor written.
demo:
	FRANCE_DASHBOARD_DATA_DIR=demo/gold DASH_HOST=$(DEMO_HOST) $(UV_RUN) python app.py

# Maintainers only: regenerate demo/gold from a complete local Gold table.
demo-fixture:
	$(UV_RUN) python scripts/build_demo_fixture.py

test:
	PYTHONPATH=src $(UV_RUN) python -m unittest discover -s tests -v

lint:
	PYLINTHOME=/tmp/pylint PYTHONPATH=src $(UV_RUN) pylint app.py gunicorn.conf.py scripts src tests

compose-up:
	docker compose up --build dashboard

compose-down:
	docker compose down

smoke-image:
	docker build --tag fr-data-sentinel:smoke .
	scripts/smoke_test_image.sh fr-data-sentinel:smoke demo/gold

compose-refresh:
	docker compose --profile pipeline run --rm refresh
