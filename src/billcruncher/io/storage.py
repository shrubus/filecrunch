"""
Defines classes that represent and manage persistent storage of files and extracted data
"""

import shutil
import os
from pathlib import Path
from datetime import datetime
from typing import TypeVar

from pydantic import BaseModel

import sqlalchemy as sa
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from .exceptions import IoError
from .filesystem import PathMode, init_internal_dir, temporarily_writable

DataModel = TypeVar("DataModel", bound=BaseModel)
Table = TypeVar("Table", bound="DataBaseSchema")


class StorageError(IoError):
    """Base class for data storage backend related errors."""


class DataBaseSchema(DeclarativeBase):  # pylint: disable=too-few-public-methods
    """Shared declarative base; owns the metadata registry."""


class FileIndex(DataBaseSchema):  # pylint: disable=too-few-public-methods
    """Database schema metadata for 'file' table"""

    __tablename__ = "file"

    fid: Mapped[str] = mapped_column(primary_key=True)
    extension: Mapped[str]
    original_path: Mapped[str]
    added_at: Mapped[datetime] = mapped_column(
        insert_default=sa.func.now()  # pylint: disable=not-callable
    )

    def __repr__(self) -> str:
        return f"FileIndex(fid={self.fid}, original_path={self.original_path})"


class Invoice(DataBaseSchema):  # pylint: disable=too-few-public-methods
    """Database table schema for extracted fields defined in the data model"""

    __tablename__ = "invoice"

    fid: Mapped[str] = mapped_column(sa.ForeignKey("file.fid"), primary_key=True)
    supplier: Mapped[str]
    acc_id: Mapped[str]
    start: Mapped[datetime]
    end: Mapped[datetime]
    total: Mapped[float]
    is_credit: Mapped[bool]

    def __repr__(self) -> str:
        return (
            f"InvoiceTable(fid={self.fid}, supplier={self.supplier}, "
            f"acc_id={self.acc_id}, start={self.start}, end={self.end},)"
        )


def setup_database(root: Path) -> sa.Engine:
    """Create SQLite engine at data root path, initiate schema and return engine"""

    if root.is_file():
        raise StorageError("data root path should be a directory")

    url = sa.URL.create("sqlite", database=str(root / "sqlite.db"))
    engine = sa.create_engine(url)
    DataBaseSchema.metadata.create_all(engine)
    return engine


class FileRepo:
    """
    Class for repositories that store filesystem artifacts.

    Each file is named after a unique "file_id" under the designated
    "path" directory.

    """

    def __init__(self, root: Path, engine: sa.Engine) -> None:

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

        file_idx = FileIndex(
            fid=file_id,
            original_path=str(path),
            extension=ext if (ext := path.suffix) else None,
        )
        Session = sessionmaker(self.engine)  # pylint: disable=invalid-name
        with Session.begin() as session:  # pylint: disable=no-member
            with temporarily_writable(self.path):
                shutil.copy2(path, tmp)
                os.replace(tmp, target)
            session.add(file_idx)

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


class DataRepo:
    """
    Class for repositories that store extracted data on a sqlite database.

    Each pydantic data model is expected to have a mirror sqlalchemy table.
    """

    def __init__(self, engine: sa.Engine) -> None:
        self.engine = engine

    def dump(self, file_id: str, data: DataModel) -> None:
        """Write bill data to database."""

        record = Invoice(**{"fid": file_id}, **data.model_dump())
        Session = sessionmaker(bind=self.engine)  # pylint: disable=invalid-name
        with Session.begin() as session:  # pylint: disable=no-member
            session.add(record)

    def load(self, file_id: str, model_cls: type[DataModel]) -> DataModel | None:
        """Load bill information from database, returning None if missing."""

        stmt = sa.select(Invoice).where(Invoice.fid == file_id)
        Session = sessionmaker(bind=self.engine)  # pylint: disable=invalid-name
        with Session.begin() as session:  # pylint: disable=no-member
            record = session.scalar(stmt)
            data = None if record is None else model_cls.model_validate(record)

        return data

    def exists(self, file_id: str) -> bool:
        """Return True if the record exists for bill_id."""

        Session = sessionmaker(bind=self.engine)  # pylint: disable=invalid-name
        with Session.begin() as session:  # pylint: disable=no-member
            record = session.get(Invoice, file_id)
        return bool(record)

    def ids(self) -> set[str]:
        """Return all bill_ids stored as JSON files."""

        stmt = sa.select(Invoice.fid)
        Session = sessionmaker(bind=self.engine)  # pylint: disable=invalid-name
        with Session.begin() as session:  # pylint: disable=no-member
            records = session.scalars(stmt)
        return set(records)
