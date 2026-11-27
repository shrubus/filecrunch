# Application Flow-Control Maps

These maps describe the current control flow of the FileCrunch CLI.

Notation:

- `A -> B` means `A` calls `B`.
- `[condition]` marks a branch or guard.
- `continue` means skip to the next loop item.
- `raise` means stop the current flow and propagate the error.

## 1. Startup and command dispatch

```text
at import time (cli.main)

  -> rc: RuntimeConfig = RuntimeConfig(resolve_cli_*_root(), user_home=Path.home(), mode=PathMode.READ)
  -> domain_plugin: DomainPlugin = DomainPlugin(bills.InvoiceModel, bills.InvoiceTable, file_ext="pdf", layouts_pkg=bills.layouts, project_file=bills.project_file)

$ fcrunch ...

  -> build_cli_argparser() -> parse_args()
  -> ctx: AppContext = bootstrap(rc, domain_plugin, debug=args.debug)
       -> app_paths: AppPathsService = _build_app_paths(rc)
       -> setup_logging(app_paths.log, debug)
       -> with log_unexpected_error():
            -> home_service: UserHomeService = _build_home_service(rc, app_paths)
            -> file_repo: FileRepo, data_repo: DataRepo = _build_storage(app_paths, domain_plugin)
            -> parser_registry = load_layouts(domain_plugin.layouts_pkg)
            -> return AppContext(...)
  -> with log_unexpected_error():
       -> args.func(ctx, args)    # dispatch
  -> [exception] print error; exit 1
```

The CLI currently chooses the `bills` domain at import time in `cli/main.py`. A future composition/registry layer should move that choice out of the CLI.

## 2. Batch data parsing and persistence

```text
$ fcrunch file process SRC...

  -> process_directory(ctx: AppContext, args)
       -> for each src in args.sources
            -> process_files(src, ctx.*, ...)

process_files(src, file_ext, file_repo, data_repo, parser_registry, ...)
  -> [src not a directory] raise IngestionSourceError
  -> for each selected file
       -> _process_file(file_path, file_repo, data_repo, parser_registry, reparse)
            -> file_id = hash_file_content(file_path)
            -> record = data_repo.load(file_id)
            -> [record missing or reparse]
                 -> record = parse_file(parser_registry, file_path)
                 -> data_repo.dump(file_id, record)
            -> [file not stored] file_repo.dump(file_id, file_path)
       -> [ParsingError | InputReadingError | TextNormalizationError] log; continue
       -> [unexpected error] raise

parse_file(parser_registry, file_path)
  -> file_text = extract_pdf_text(file_path)
  -> parser = _select_parser(parser_registry, file_text, file_path)
       -> for each ParserClass in parser_registry
            -> [parser.is_match()] return parser
       -> [no match] raise MissingLayoutError
  -> return parser.parse()
```

## 3. Data export

```text
$ fcrunch data export --to-csv PATH
  -> export_data(ctx: AppContext, args)
       -> _export_to_csv(ctx, args)
            -> records = ctx.data_repo.records()
            -> write CSV to args.to_csv [PATH] (model fields, one row per record)
```

## 4. Project files to user home directory

```text
$ fcrunch home update

  -> update_home(ctx: AppContext, args)
       -> build_home_dir(ctx.*, ...)

build_home_dir(home_service, file_repo, data_repo, project_file, ...)
  -> file_ids = data_repo.ids()
  -> home_root = home_service.get_path()    # [no home config] raises UserHomeDirError
  -> for each file_id
       -> file_path, record = file_repo.load(file_id), data_repo.load(file_id)
       -> [missing file or record] continue
       -> project_file(file_path=file_path, home_root=home_root, record=record)
       -> [FilesystemNameError] log; continue

project_file(*, file_path, home_root, record)    # domain.bills.projection
  -> [record not InvoiceModel] raise TypeError
  -> dirpath = project_directories(<supplier>/acc_<account>/<year>, into=home_root)
  -> target = dirpath/<start>_<end>_<hash>.pdf
  -> [target exists] return
  -> copy to temp file; atomically replace target
```

## Source files

| Flow | Main source files |
| --- | --- |
| Startup/bootstrap | `cli/main.py`, `app/runtime.py`, `parse/registry.py`, `io/storage.py` |
| File processing | `cli/commands/file.py`, `app/ingest_pipeline.py`, `parse/dispatch.py` |
| Data export | `cli/commands/data.py`, `io/storage.py` |
| Plugin wiring | `cli/main.py`, `app/runtime.py` |
| Home update | `cli/commands/home.py`, `app/home_projection.py`, `domain/bills/projection.py` |
| Home management | `cli/commands/home.py`, `io/services/user_home.py` |
| Admin | `cli/commands/admin.py`, `io/services/app_paths.py` |
