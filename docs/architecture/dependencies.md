# Package Architecture and Dependencies

This is a map of the internal package dependencies. 

`A -> B` means package `A` imports package `B` at runtime.

## Runtime dependency tree

```text
filecrunch.cli
├──> filecrunch.app
├──> filecrunch.domain
└──> filecrunch.io

filecrunch.app
├──> filecrunch.core
├──> filecrunch.exceptions
├──> filecrunch.io
├──> filecrunch.logging
└──> filecrunch.parse

filecrunch.domain
├──> filecrunch.core
├──> filecrunch.io
└──> filecrunch.parse

filecrunch.parse
├──> filecrunch.core
└──> filecrunch.exceptions

filecrunch.io
└──> filecrunch.exceptions

filecrunch.core
└──> filecrunch.exceptions

filecrunch.exceptions
└──> no internal dependencies

filecrunch.logging
└──> no internal dependencies
```

## Package responsibilities

| Package | Responsibility |
| --- | --- |
| `filecrunch.cli` | Terminal interaction (command-line parsing, command registration, and progress reporting) |
| `filecrunch.app` | Application orchestration (ingestion pipeline and home projection) and runtime/bootstrap wiring |
| `filecrunch.domain` | Domain plugin bundle; currently `domain.bills` provides data models, file projections, and supplier-specific parsing layouts. |
| `filecrunch.parse` | Parser contract, parser dispatch, parser registry, and regex helpers. |
| `filecrunch.io` | Storage, filesystem access, configuration, and user-home/app-path services. |
| `filecrunch.core` | Hashing, PDF input extraction, text normalization, and path sanitization. |
| `filecrunch.exceptions` | Shared exception hierarchy. |
| `filecrunch.logging` | Logging setup. |

## Annotation-only imports

These imports are used only in type annotations, not as runtime values. They still execute at module import time because the project does not use `from __future__ import annotations` or `if TYPE_CHECKING:` blocks. They are listed separately because they are type-only from an architectural perspective.

| Source module | Imported name | Target |
| --- | --- | --- |
| `cli/commands/admin.py` | `AppContext` | `app/runtime.py` |
| `cli/commands/data.py` | `AppContext` | `app/runtime.py` |
| `cli/commands/file.py` | `AppContext` | `app/runtime.py` |
| `cli/commands/home.py` | `AppContext` | `app/runtime.py` |
| `app/home_projection.py` | `UserHomeService` | `io/services` |
| `app/home_projection.py` | `FileRepo`, `DataRepo` | `io/storage.py` |
| `app/ingest_pipeline.py` | `FileRepo`, `DataRepo` | `io/storage.py` |
| `app/ingest_pipeline.py` | `BaseParser` | `parse` |
| `app/runtime.py` | `PathMode` | `io/filesystem.py` |
| `app/runtime.py` | `DataBaseSchema` | `io/storage.py` |
| `app/runtime.py` | `BaseParser` | `parse` |

At package level these do not create separate type-only package edges because each source package also has real runtime imports to the same target package.

## Third-party imported packages

Standard-library imports are omitted from this table.

| Package | Third-party imported packages |
| --- | --- |
| `filecrunch.cli` | `pydantic`, `tqdm` |
| `filecrunch.app` | `pydantic` |
| `filecrunch.domain` | `pandas`, `pydantic`, `sqlalchemy` |
| `filecrunch.parse` | `pandas`, `pydantic` |
| `filecrunch.io` | `pydantic`, `sqlalchemy` |
| `filecrunch.core` | `pdfplumber` |
| `filecrunch.exceptions` | none |
| `filecrunch.logging` | none |

In `cli` and `app`, `pydantic` is used for type annotations/parameters only; the imports still execute at module load time.
