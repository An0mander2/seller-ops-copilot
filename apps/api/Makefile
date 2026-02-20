# Run from apps/api. On Windows use: scripts\run_api.ps1 from repo root instead.
PYTHON := .venv/bin/python
PIP := .venv/bin/python -m pip
UVICORN := .venv/bin/python -m uvicorn

# Windows: use .venv\Scripts\python.exe (run_api.ps1 handles this)
ifeq ($(OS),Windows_NT)
	PYTHON := .venv/Scripts/python.exe
	PIP := .venv/Scripts/python.exe -m pip
	UVICORN := .venv/Scripts/python.exe -m uvicorn
endif

venv:
	python -m venv .venv

install: venv
	$(PIP) install -r requirements.txt

run: install
	$(UVICORN) main:app --reload --port 8000

.PHONY: venv install run
