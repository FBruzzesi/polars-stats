SHELL=/bin/bash

.PHONY: audit security lint test benchmark typing install install-release talks docs docs-serve notebook-snapshot

audit:
	uv run --group tools -m tools.accuracy.audit

# Dependency advisories: the Rust graph through deny.toml (licenses and sources too), then every uv.lock group.
security:
	cargo deny check
	uv audit --preview-features audit --locked

lint:
	SKIP=no-commit-to-branch uvx prek run --all-files --show-diff-on-failure
	cargo +nightly fmt --all --check
	cargo clippy --all-features --all-targets -- -D warnings

test:
	POLARS_MAX_THREADS=4 uv run --group testing pytest tests

benchmark:
	uv run --group tools -m tools.benchmarks.run

typing:
	uv run --group typing pyrefly check
	uv run --group typing pyright
	uv run --group typing mypy

install:
	uvx maturin develop

install-release:
	uvx maturin develop --release

# Each docs/talks/<name>/ deck builds into its own dist/, published at talks/<name>/dist/.
# The base path repeats site_url's /polars-stats/ prefix from zensical.toml.
talks:
	for slides in docs/talks/*/slides.md; do \
		deck=$$(dirname "$$slides"); \
		(cd "$$deck" && npx -y @slidev/cli@53.0.0 build slides.md \
			--base "/polars-stats/talks/$$(basename "$$deck")/dist/" --out dist --without-notes) || exit 1; \
	done

docs: talks
	uv run --group docs zensical build --strict

docs-serve: talks
	uv run --group docs zensical serve

# molab's GitHub preview renders the saved outputs in docs/notebooks/__marimo__/session/; CI fails when they are stale.
# PYTHONPATH puts this checkout before the released polars-stats that the notebook's own requirements install.
notebook-snapshot:
	PYTHONPATH=$(CURDIR) uv run --with-requirements docs/notebooks/explore.py marimo export session --no-sandbox --force-overwrite docs/notebooks/explore.py
