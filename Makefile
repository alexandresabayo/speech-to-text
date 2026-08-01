SHELL := /bin/bash
CONDA := source $$(conda info --base)/etc/profile.d/conda.sh

-include backend/.env
export
BACKEND_PORT ?= 8000
FRONTEND_PORT ?= 5173

.PHONY: install models dev-backend dev-frontend dev test clean

install:
	$(CONDA) && conda create -n stt python=3.12 -y
	$(CONDA) && conda activate stt && cd backend && pip install -r requirements.txt
	cd frontend && npm install

models:
	$(CONDA) && conda activate stt && python -m backend.download_models

dev-backend:
	$(CONDA) && conda activate stt && uvicorn backend.main:app --reload --port $(BACKEND_PORT)

dev-frontend:
	cd frontend && npm run dev -- --port $(FRONTEND_PORT)

dev:
	@$(MAKE) -j2 dev-backend dev-frontend

test:
	$(CONDA) && conda activate stt && pytest backend/tests

clean:
	find . -name __pycache__ -o -name .pytest_cache | xargs rm -rf