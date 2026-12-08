.PHONY: setup test lint eval bench audit demo check

setup:  ## install Python and web dependencies (needs network once)
	uv sync
	npm --prefix web install

test:  ## all tests, no network
	uv run --offline pytest -q

lint:
	uv run --offline ruff check .

eval:  ## scores, rules only and with recorded model answers
	uv run --offline python -m evals.run_eval

bench:  ## time the invoice search
	uv run --offline python -m evals.bench_search

audit:  ## check the audit log's hash chain
	uv run --offline python -m clearline.audit audit.jsonl

demo:  ## clean state, rehearsal, then the web app
	uv run --offline python demo.py

check: lint test eval
