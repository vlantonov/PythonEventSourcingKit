# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.1] - 2026-11-29

### Fixed

- **Doxygen docstring rendering** — special commands (`@brief`, `@param`, `@ref`, `@c`, `@return`, `@throws`) inside Python `"""..."""` docstrings were being emitted verbatim in the generated HTML (e.g. the class detail pages literally showed `@brief Base class for event-sourced aggregates.`, `@var aggregate_id ...`, `@ref record`, `@c version`). Root cause was twofold: the `Doxyfile` left `PYTHON_DOCSTRING` at its default (`YES`), which shows docstrings verbatim rather than interpreting their special commands; and three class docstrings (`StoredEvent`, `SnapshotRecord` in `domain.py`; `AggregateRoot` in `aggregate.py`) misused the structural `@var` command, which reclassifies the docstring as variable documentation and drops the class pages entirely once docstrings are interpreted. Fixed by setting `PYTHON_DOCSTRING = NO` and removing the misused `@var` lines, documenting each attribute at its declaration site with a trailing `##<` Doxygen member comment instead. No executable code or behaviour changed.

## [0.2.0] - 2026-11-29

### Added

- **Doxygen documentation setup** (`Doxyfile`, `docs/mainpage.dox`) — API reference generation for the whole `event_sourcing` package. Every module under `src/event_sourcing/` (including `examples/`) gained Doxygen-style documentation (`@file`/`@brief` module blocks and `@param`/`@return`/`@throws` on public interfaces); no executable code or behaviour was changed. The build is configured with Graphviz (`HAVE_DOT = YES`) and PlantUML enabled, writes HTML to `docs/doxygen/html/` (git-ignored), and renders a **C4 Component Diagram** (C4 model Level 3) of the library — Public API, Domain, Persistence, and Orchestration layers plus the `bank_account` example consumer — via [C4-PlantUML](https://github.com/plantuml-stdlib/C4-PlantUML), mirroring `docs/design/DESIGN.md` §1. The C4-PlantUML macros are vendored under `docs/c4-plantuml/` and resolved through `PLANTUML_INCLUDE_PATH`, so the diagram builds offline and reproducibly; `PLANTUML_JAR_PATH` is read from the environment so the same `Doxyfile` works locally and in CI. An equivalent Graphviz `\dot` component diagram is embedded as a fallback. Build locally from the repo root with `doxygen Doxyfile`.
- **GitHub Actions CI** (`.github/workflows/ci.yml`) — automated test pipeline triggered on every push and pull request. Runs a matrix across Python 3.11, 3.12, and 3.13; installs dev dependencies, lints with `ruff`, type-checks with `mypy`, and executes the full `pytest` suite with `--cov` coverage reporting. `fail-fast: false` ensures all matrix legs run to completion.
- **Documentation publishing pipelines** — the Doxygen HTML docs (including the C4 Component Diagram) are now built and deployed automatically on every push to `main`:
  - **GitHub Pages** (`.github/workflows/docs.yml`) — a separate `Docs` workflow (kept independent of the test matrix in `ci.yml`). A `build` job installs `doxygen graphviz default-jre`, downloads the pinned PlantUML jar (**v1.2024.7**), exports `PLANTUML_JAR_PATH`, runs `doxygen Doxyfile`, verifies `docs/doxygen/html/index.html` and `docs/doxygen/html/C4_Component_Diagram.svg` exist, and uploads the HTML via `actions/upload-pages-artifact@v3`; a `deploy` job publishes it with `actions/deploy-pages@v4`. Uses least-privilege `permissions` (`pages: write`, `id-token: write`, `contents: read`) and a `pages` concurrency group. Published at <https://vlantonov.github.io/PythonEventSourcingKit/>.
  - **GitLab Pages** (`.gitlab-ci.yml`) — a `pages` job (default branch only) on a `debian:bookworm-slim` image that installs the same toolchain, downloads the pinned PlantUML jar, runs `doxygen Doxyfile`, moves `docs/doxygen/html` to `public/`, and exposes it as an artifact. Published at `https://vlantonov.gitlab.io/PythonEventSourcingKit/`.
  - Both pipelines pin PlantUML **v1.2024.7** (the distro-packaged 1.2020 jar is too old for the C4-PlantUML macros) and never cache or commit generated HTML — each build is reproducible from a clean checkout.

### Fixed

- **Ruff linting violations** — resolved all issues reported by `ruff check` on first CI run: sorted `__all__` alphabetically in `__init__.py` (RUF022); replaced `timezone.utc` with the `UTC` alias throughout source and tests (UP017); replaced `Decimal("0")` string literals with `Decimal(0)` in `bank_account.py` (FURB157); updated `SQLiteEventStore.__enter__` return annotation to `Self` (PYI034).

## [0.1.0] - 2026-08-23

### Added

- **`EventStore` ABC** (`store.py`) — backend-agnostic interface declaring `append`, `load`, `save_snapshot`, and `load_snapshot` with full PEP 484 type annotations.
- **`SQLiteEventStore`** (`sqlite_store.py`) — fully ACID-compliant concrete implementation using the standard-library `sqlite3` module. Enforces per-aggregate monotonically increasing version numbers via a `UNIQUE(aggregate_id, version)` constraint; translates `IntegrityError` to `OptimisticConcurrencyError`.
- **`AggregateRoot`** (`aggregate.py`) — base class with integer `version` tracking, `pending_events` collection, `record()` / `apply()` / `clear_pending_events()` lifecycle methods, `on_<EventType>` handler dispatch convention, and `snapshot_state()` / `_restore_from_snapshot()` hooks.
- **`Repository`** (`repository.py`) — orchestration layer that loads the latest snapshot, fetches subsequent events, calls `AggregateRoot.rehydrate()`, auto-triggers snapshot saves when the post-snapshot event count reaches the configurable `snapshot_threshold` (default 50), and persists pending events via `save()`.
- **`StoredEvent` and `SnapshotRecord`** (`domain.py`) — immutable `frozen=True` dataclasses carrying `aggregate_id`, `version`, `event_type`/`state`, `payload`, and a UTC `occurred_at`/`taken_at` timestamp.
- **Exception hierarchy** (`exceptions.py`) — `EventSourcingError` base; `OptimisticConcurrencyError`, `AggregateNotFoundError`, `UnknownEventTypeError`, `InsufficientFundsError`, `AccountClosedError` concrete exceptions, all with human-readable messages identifying the `aggregate_id` and, where applicable, conflicting version numbers.
- **`BankAccount` worked example** (`examples/bank_account.py`) — concrete aggregate demonstrating `AccountOpened`, `MoneyDeposited`, `MoneyWithdrawn`, and `AccountClosed` events; enforces `InsufficientFundsError` and `AccountClosedError` guard conditions; implements `snapshot_state()` / `_restore_from_snapshot()` for snapshot-aware rehydration.
- **Full `pytest` test suite** — 69 tests across `test_sqlite_store.py`, `test_aggregate.py`, `test_rehydration.py`, `test_domain.py`, and `test_bank_account.py`; 100% line coverage of the `event_sourcing` package.
- **`pyproject.toml` packaging** — PEP 517/518 build configuration via Hatchling; `dev` extras for `pytest` and `pytest-cov`; `src/` layout with `event_sourcing` as the sole wheel package; `requires-python = ">=3.11"`.

### Architecture

- SQLite (stdlib `sqlite3`) was chosen as the sole backend for this release to provide zero-infrastructure, fully ACID, CI/CD-friendly event storage. The `EventStore` interface is designed so a PostgreSQL or other server-backed implementation can be substituted without changing application code. See `docs/requirements/SRS.md` §4 for the full trade-off analysis.

### Documentation

- `docs/requirements/SRS.md` — Software Requirements Specification covering functional requirements (FR-01 – FR-25), non-functional requirements, backend trade-off analysis, out-of-scope items, glossary, and acceptance criteria.
- `docs/design/DESIGN.md` — Architecture and design document covering the three-layer architecture, module responsibilities, key interfaces (with full type-hinted pseudocode), SQLite schema, rehydration algorithm, snapshot strategy, and concurrency model.

[Unreleased]: https://github.com/vladiant/PythonEventSourcingKit/compare/v0.2.1...HEAD
[0.2.1]: https://github.com/vladiant/PythonEventSourcingKit/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/vladiant/PythonEventSourcingKit/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/vladiant/PythonEventSourcingKit/releases/tag/v0.1.0
