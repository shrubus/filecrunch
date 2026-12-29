# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Defines classes that represent and manage persistent storage of files and extracted data
"""

import shutil
import os
from pathlib import Path
from datetime import datetime

from pydantic import BaseModel

import sqlalchemy as sa
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from .exceptions import IoError
from .filesystem import PathMode, init_internal_dir, temporarily_writable


class StorageError(IoError):
    """Base class for data storage backend related errors."""


class DataBaseSchema(DeclarativeBase):  # pylint: disable=too-few-public-methods
    """Shared declarative base; owns the metadata registry."""

    fid: Mapped[str] = mapped_column(primary_key=True)


class FileIndex(DataBaseSchema):  # pylint: disable=too-few-public-methods
    """Database schema metadata for 'file' table"""

    __tablename__ = "file"

    original_path: Mapped[str]
    added_at: Mapped[datetime] = mapped_column(
        insert_default=sa.func.now()  # pylint: disable=not-callable
    )

    def __repr__(self) -> str:
        return f"FileIndex(fid={self.fid}, original_path={self.original_path})"


def setup_database(root: Path) -> sa.Engine:
    """
    Create SQLite engine at data root path, initiate schema and return engine

    This function should be called after the domain table modules are imported and
    before constructing any repository; repos assume schema already exists
    """

    if root.is_file():
        raise StorageError("data root path should be a directory")

    url = sa.URL.create("sqlite", database=str(root / "sqlite.db"))
    engine = sa.create_engine(url)

    DataBaseSchema.metadata.create_all(bind=engine)

    return engine


class FileRepo:
    """
    Class for repositories that store filesystem artifacts.

    Each file is named after a unique "file_id" under the designated
    "path" directory.

    """

    def __init__(self, engine: sa.Engine, root: Path) -> None:

        if root.is_file():
            raise StorageError(f"{self.__class__.__name__} path should be a directory")

        self.path = init_internal_dir(path=root / "files", mode=PathMode.READ)
        self.engine = engine

    def _path_for(self, file_id: str) -> Path:
        """Construct and return the repository path for the data file."""
        return self.path / f"{file_id}"

    def dump(self, file_id: str, path: Path) -> None:
        """Store a file under the canonical repo location."""

        target = self._path_for(file_id)
        tmp = target.with_suffix(".tmp")

        file_idx = insert(FileIndex).values(fid=file_id, original_path=str(path.resolve()))
        Session = sessionmaker(self.engine)  # pylint: disable=invalid-name
        with Session.begin() as session:  # pylint: disable=no-member
            with temporarily_writable(self.path):
                shutil.copy2(path, tmp)
                os.replace(tmp, target)
            # A restored file keeps its first import path and timestamp.
            session.execute(file_idx.on_conflict_do_nothing(index_elements=[FileIndex.fid]))

    def load(self, file_id: str) -> Path | None:
        """Return the path to the stored file, or None if missing."""
        path = self._path_for(file_id)
        return path if path.exists() else None

    def exists(self, file_id: str) -> bool:
        """Check whether a file exists for the given file_id."""
        return self._path_for(file_id).exists()

    def ids(self) -> set[str]:
        """Returns all ids of stored files."""
        if not self.path.exists():
            return set()
        return {p.name for p in self.path.iterdir() if p.is_file() and p.suffix != ".tmp"}


class DataRepo[DataModel: BaseModel]:
    """
    Class for repositories that store extracted data on a sqlite database.

    Each pydantic data model is expected to have a mirror sqlalchemy table.
    """

    def __init__(
        self, engine: sa.Engine, model_cls: type[DataModel], table_cls: type[DataBaseSchema]
    ) -> None:

        if "fid" in model_cls.model_fields:
            raise StorageError(
                f"Data model {model_cls.__name__} must not define a 'fid' field; 'fid' is "
                f"owned by the ({table_cls.__name__}) table and managed by the repository."
            )

        if "fid" not in table_cls.__table__.columns:
            raise StorageError(f"Table class {table_cls.__name__} must have a 'fid' column")

        self.engine = engine
        self.model_cls = model_cls
        self.table_cls = table_cls

    def _get_record_for(self, file_id: str, data: DataModel) -> DataBaseSchema:
        if not isinstance(data, self.model_cls):
            dtype = data.__class__.__name__
            raise StorageError(f"Wrong data type: {dtype}; expected {self.model_cls.__name__}")

        return self.table_cls(**data.model_dump() | {"fid": file_id})

    def dump(self, file_id: str, data: DataModel) -> None:
        """Write data from file to database."""

        record = self._get_record_for(file_id, data)
        Session = sessionmaker(bind=self.engine)  # pylint: disable=invalid-name
        with Session.begin() as session:  # pylint: disable=no-member
            session.add(record)

    def upsert(self, file_id: str, data: DataModel) -> None:
        """Insert or update file data in database."""

        record = self._get_record_for(file_id, data)
        Session = sessionmaker(bind=self.engine)  # pylint: disable=invalid-name
        with Session.begin() as session:  # pylint: disable=no-member
            session.merge(record)

    def load(self, file_id: str) -> DataModel | None:
        """Load file_id related information from database, returning None if missing."""

        Session = sessionmaker(bind=self.engine)  # pylint: disable=invalid-name
        with Session.begin() as session:  # pylint: disable=no-member
            record = session.get(self.table_cls, file_id)
            data = None if record is None else self.model_cls.model_validate(record)
        return data

    def records(self) -> list[DataModel]:
        """Return all records in deterministic file-id order."""

        stmt = sa.select(self.table_cls).order_by(self.table_cls.fid)
        Session = sessionmaker(bind=self.engine)  # pylint: disable=invalid-name
        with Session.begin() as session:  # pylint: disable=no-member
            records = session.scalars(stmt).all()
            return [self.model_cls.model_validate(record) for record in records]

    def exists(self, file_id: str) -> bool:
        """Return True if the record exists for file_id."""

        Session = sessionmaker(bind=self.engine)  # pylint: disable=invalid-name
        with Session.begin() as session:  # pylint: disable=no-member
            record = session.get(self.table_cls, file_id)
        return bool(record)

    def ids(self) -> set[str]:
        """Return all file_id's for the database Table associated with the repo."""

        stmt = sa.select(self.table_cls.fid)
        Session = sessionmaker(bind=self.engine)  # pylint: disable=invalid-name
        with Session.begin() as session:  # pylint: disable=no-member
            records = session.scalars(stmt)
        return set(records)
