# Architecture at a Glance

FileCrunch parses files into canonical records, stores the originals and records, and projects a user-facing home directory. The current domain is `bills`; the intended direction is pluggable domains.

## 1. Main package static dependencies

There are six main packages: `cli`, `app`, `domain`, `parse`, `io`, and `core`, of which some depend on lower level packages. The architecture is not fully stable yet, and the package dependency tree is expected to be further simplified upon the introduction of the declarative domain plugin.

```text
cli ──────> app, domain, io
app ──────> parse, io, core, exceptions, logging
domain ───> parse, io, core
parse ────> core, exceptions
io ───────> exceptions
core ─────> exceptions
```

## 2. Simplified workflows

### 2.1. Batch data parsing and persistence

```text
$ fcrunch file process

-> process_directory()              # cli.commands.file
-> process_files()                  # app.ingest_pipeline
    -> _process_file()              # app.ingest_pipeline
        -> hash_file_content()      # core
        -> DataRepo.load()          # io.storage
        -> [missing or --reparse] parse_file()      # parse.dispatch
        -> [missing or --reparse] DataRepo.dump()   # io.storage
        -> [file not stored] FileRepo.dump()        # io.storage
```

Read order:
1. `src/filecrunch/cli/main.py` — entrypoint and wiring
2. `src/filecrunch/app/runtime.py` — builds `AppContext`
3. `src/filecrunch/cli/commands/file.py` — CLI adapter
4. `src/filecrunch/app/ingest_pipeline.py` — ingestion loop
5. `src/filecrunch/parse/dispatch.py` — parser selection
6. `src/filecrunch/io/storage.py` — file and record storage

### 2.2. Manage home directory

```text
$ fcrunch home create

-> create_home()                    # cli.commands.home
    -> UserHomeService.create()     # io.services.user_home
        -> init_internal_dir()      # io.filesystem
```

Read order:
1. `src/filecrunch/cli/commands/home.py`
2. `src/filecrunch/io/services/user_home.py`
3. `src/filecrunch/io/filesystem.py`

```text
$ fcrunch home update

-> update_home()                        # cli.commands.home
    -> build_home_dir()                 # app.home_projection
        -> project_file()               # domain.bills.projection
            -> sanitize_filesystem_name()   # core.path
            -> project_directories()        # io.filesystem
                -> init_internal_dir()      # io.filesystem
```

Read order:
1. `src/filecrunch/cli/commands/home.py`
2. `src/filecrunch/app/home_projection.py`
3. `src/filecrunch/domain/bills/projection.py`
4. `src/filecrunch/io/filesystem.py`

```text
$ fcrunch home remove

-> remove_home()                        # cli.commands.home
    -> UserHomeService.remove()         # io.services.user_home
        -> remove_internal_tree()       # io.filesystem
```

Read order:
1. `src/filecrunch/cli/commands/home.py`
2. `src/filecrunch/io/services/user_home.py`
3. `src/filecrunch/io/filesystem.py`

### 2.3. Export parsed data

```text
$ fcrunch data export --to-csv records.csv

-> export_data()                # cli.commands.data
    -> _export_to_csv()        # cli.commands.data
        -> DataRepo.records()   # io.storage
```

Read order:
1. `src/filecrunch/cli/commands/data.py`
2. `src/filecrunch/io/storage.py`
