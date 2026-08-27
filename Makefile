.PHONY: dev dev-down tools-api gateway dataset degrade eval report clean

dev:
	docker compose up --build

dev-down:
	docker compose down

# local (non-Docker) dev — faster iteration, run in two terminals alongside Postgres
tools-api:
	python -m uvicorn server.tools_api.main:app --host 127.0.0.1 --port 8001

gateway:
	python -m uvicorn server.gateway.main:app --host 127.0.0.1 --port 8000

dataset:
	python eval/dataset/generate_dataset.py

degrade:
	python eval/degrade.py

eval:
	python eval/run_eval.py

report:
	cat eval/report/report.md

clean:
	rm -rf eval/dataset/utterances_degraded eval/report/report.json eval/report/report.md
