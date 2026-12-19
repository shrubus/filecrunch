# FileCrunch

FileCrunch is a local-first Python CLI that extracts data from recurring documents into structured records, each referencing an internally archived copy of its original file.

Recurring documents are usually structured enough for deterministic parsers, but small layout variations make them brittle. LLM-based extraction can handle that variation, but its compute, financial, and environmental cost scales with the number of documents.

FileCrunch keeps large-scale extraction deterministic, local, and low-cost, with no document data egress. LLMs are intended only for understanding document content and proposing layout configurations, while document processing remains deterministic.

![Python](https://img.shields.io/badge/python-3.13-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/license-AGPL--3.0--only-blue)
[![FileCrunch-CI](https://github.com/shrubus/filecrunch/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/shrubus/filecrunch/actions/workflows/ci.yml)

> **Status**: working prototype. LLM-assisted layout configuration not yet implemented.

## Current capabilities

FileCrunch processes documents in target directories, extracts fields through layout-specific parsers, validates the result into typed records, and stores both the original files and the structured data. The parser and storage layers support pluggable document domains. The current demo domain is household bills.

![what-it-does-scheme](https://raw.githubusercontent.com/shrubus/filecrunch/refs/heads/master/docs/assets/what-it-does.png)

The main operations are:

- recursively scan directories for PDF documents
- auto-discover document-matching parsers from a layout package
- validate extracted fields against a Pydantic model
- deduplicate files by SHA-256 content hash
- store originals and structured records separately (related by content hash id)
- export stored records to CSV
- rebuild a browsable home directory from records (supplier/account/year demo layout)

## Install and quickstart

FileCrunch requires Python 3.13 or newer.

### Installed CLI

From PyPI:

```bash
pipx install --python 3.13 filecrunch
fcrunch --version
```

The package also exposes the `filecrunch` command as an alias.

### Development setup

```bash
poetry install
poetry run fcrunch --help
```

### First run

Extract the bundled quickstart sample:

```bash
fcrunch data sample --into .
fcrunch file process ./filecrunch-sample-bills
fcrunch data export --to-csv bills.csv
```

The repository also keeps the full synthetic dataset under `data/sample` for development and CI.

Create and populate a user-facing document home:

```bash
fcrunch home create --into . --name filecrunch
# fcrunch home create # default: ~/filecrunch

fcrunch home update
fcrunch home show
```

## Walkthrough

### Process documents

```bash
fcrunch file process ./filecrunch-sample-bills
```

Files already present in the store are skipped by content hash. Use `--reparse` to parse them again and overwrite their records.

```bash
fcrunch file process --reparse ./filecrunch-sample-bills
```

### Export records

```bash
fcrunch data export --to-csv bills.csv
```

CSV columns are derived from the active domain model.

### Build the home directory

```bash
fcrunch home create
fcrunch home update
```

The home directory is disposable and can be rebuilt from the stored files and records. Files are organised using extracted fields.

### Modify the home directory

Do not manually edit, rename, move or remove the home directory or its contents (read-only).

```bash
fcrunch home rename utility_bills
fcrunch home show
```

```bash
mkdir house_docs/
fcrunch home move --into house_docs/
fcrunch home show
```

```bash
fcrunch home remove
fcrunch home show
```

### Inspect application paths

```bash
fcrunch admin show --path all
```

Other administrative commands can reset selected paths or remove all internal application data. Use them carefully.

## How it works

The codebase is split into a small number of packages with explicit responsibilities.

```text
src/filecrunch/
├── cli/           command-line interface and adapters
├── app/           bootstrap and application pipelines
├── parse/         parser contract, dispatch, and layout registry
├── domain/        domain models, layouts, and projections
├── io/            storage, filesystem, configuration, and services
├── core/          hashing, input extraction, text, and path utilities
├── exceptions.py
└── logging.py
```

A file moves through the system in the following steps:

1. Hash content to get a unique, stable file id
2. If no record exists for that id or `--reparse` is set, try registered parsers in order, until one passes all matching criteria:
    - the file contains all cheap discriminators
    - all mandatory fields are extracted
    - all field values are validated by the domain model
3. If step 2 parsed a record, persist in the SQLite database
4. Store a file copy in the internal archive, if not already stored

Files and records are persisted under the same hash id.

## Engineering highlights

- **Content-addressed ingestion.** File ids are SHA-256 digests, so repeated runs are idempotent and identical files are stored once.
- **Typed boundaries.** Pydantic models describe application records; SQLAlchemy table classes describe persistence. Repositories bridge the two.
- **Pattern-based extraction rules.** Layout parsers define patterns rather than extraction code, keeping supplier-specific logic isolated.
- **Safe filesystem operations.** Managed directories use canonical permission modes, temporary write access, symlink checks, and atomic replacement.
- **Separated storage.** Records live in SQLite, original files live in a content-addressed repository, and the user-facing home can be rebuilt at any time.
- **Explicit error flow.** Expected parse/read failures are logged per file; unexpected bugs propagate.

## Testing and quality

The repository's strict local gate is the Git pre-commit hook:

```bash
make git_precommit_hook
```

It blocks commits on failure. The hook enforces staged changes, runs `git diff --cached --check`, checks SPDX license headers, verifies formatting, scans for redundant code, runs lint/type checks, runs tests, runs CLI smoke tests, checks runtime dependency licenses, re-checks that no unstaged changes remain, then cleans generated artifacts.

Common commands during development:

```bash
make precommit-check   # fast static gates only (no lint/test/smoke)
make format_dry_run
make lint
make test
make smoke
make smoke-data-only
```

Quality checks used by these targets:

- `pytest` for unit/integration tests
- `mypy --strict` and `pylint` for static checks
- `black --check` for formatting
- CLI smoke tests (`scripts/test_cli.sh`) against `data/sample/fake_bills/2024-*.pdf`
- filesystem tests for permissions, symlinks, moves, and atomic updates (`tests/io/test_filesystem.py`; intentionally refuse to run as root)
- SPDX license-header and runtime-dependency license checks (`scripts/license/`, `scripts/deps-license-scan.sh`)

## Documentation

- [Architecture at a glance](docs/architecture/at-a-glance.md)
- [Application flows](docs/architecture/app-flows.md)
- [Dependencies](docs/architecture/dependencies.md)
- [Exceptions hierarchy](docs/architecture/exceptions_hierarchy.puml)

## Limitations and roadmap

Current limitations:

- Supports PDF input and CSV exports only.
- PDF reader backend is text-only, not OCR.
- The `bills` domain is wired explicitly in `cli/main.py`.
- Layouts are currently code-based and incompatible with safe LLM-assisted configuration.
- Storage is local: SQLite for records and a filesystem repository for original files.
- The CLI is single-user.
- There is no server or web interface.

Planned directions:

- Move domain selection out of the CLI and into an explicit composition layer.
- Migrate layouts toward a declarative plugin contract suitable for safe LLM-assisted configuration.
- Implement LLM-assisted configuration.
- Expand the layout catalogue and test coverage.
- Add richer export and reporting options.

## Contributors

Created and maintained by Ricardo M. P. da Silva.

- [GitHub](https://github.com/shrubus)
- [LinkedIn](https://www.linkedin.com/in/ricardompdasilva/)

## License

FileCrunch is licensed under the GNU Affero General Public License v3.0 only. See [`LICENSE`](LICENSE) for details.
