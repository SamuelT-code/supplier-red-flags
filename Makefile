PY ?= .venv/bin/python

.PHONY: all test data build flags model suppliers report app

# every result again, from the two tables in the repo
all: test flags model suppliers report

test:
	$(PY) -m pytest -q

# 1.7 GB of raw files, only needed to rebuild the tables
data:
	$(PY) src/download.py

build:
	$(PY) src/build.py

flags:
	$(PY) src/flags.py

model:
	$(PY) src/model.py choose
	$(PY) src/model.py test
	$(PY) src/model.py save

suppliers:
	$(PY) src/suppliers.py

report:
	$(PY) src/report.py

app:
	$(PY) -m streamlit run app.py
