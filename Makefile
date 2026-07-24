.PHONY: install test smoke report clean

install:
	pip install -e ".[retrieval,dev]"

test:
	pytest -q

# End-to-end smoke test on the synthetic fixture with a mock model — no API key, no cost.
# Confirms dataset -> solver -> scorer -> log wiring is intact before you spend on real runs.
smoke:
	inspect eval src/indiafin_eval/task.py@indiafin_topk --model mockllm/model --log-dir logs/smoke

report:
	python -m indiafin_eval.report logs

clean:
	rm -rf logs *.eval taxonomy_audit.csv .pytest_cache src/*.egg-info
