# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""Tests for io.storage data repository behavior."""

# pylint: disable=missing-function-docstring
# pylint: disable=missing-class-docstring
# pylint: disable=redefined-outer-name
# pylint: disable=too-few-public-methods

from pathlib import Path

import pytest
from pydantic import BaseModel, ConfigDict
from sqlalchemy import String
from sqlalchemy.orm import Mapped, Session, mapped_column

from filecrunch.core.hash import hash_file_content
from filecrunch.io.filesystem import PathMode
from filecrunch.io.storage import DataBaseSchema, DataRepo, FileIndex, FileRepo, setup_database


class DemoModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str


class DemoTable(DataBaseSchema):
    __tablename__ = "demo"
    name: Mapped[str] = mapped_column(String)


@pytest.fixture
def data_repo(tmp_path: Path) -> DataRepo[DemoModel]:
    engine = setup_database(tmp_path)
    return DataRepo(engine=engine, model_cls=DemoModel, table_cls=DemoTable)


def test_upsert_inserts_and_updates_same_fid(data_repo: DataRepo[DemoModel]) -> None:
    file_id = "abc123"

    assert data_repo.load(file_id) is None

    data_repo.upsert(file_id, DemoModel(name="first"))
    assert data_repo.load(file_id) == DemoModel(name="first")

    data_repo.upsert(file_id, DemoModel(name="second"))
    assert data_repo.load(file_id) == DemoModel(name="second")
    assert data_repo.ids() == {file_id}


def test_restore_missing_archive_preserves_original_path(tmp_path: Path) -> None:
    source = tmp_path / "first.pdf"
    source.write_bytes(b"sample document")
    file_id = hash_file_content(source)
    engine = setup_database(tmp_path)
    repo = FileRepo(engine, tmp_path)
    repo.dump(file_id, source)

    # Only the archived copy is missing. The index still records the first import.
    archived = repo.load(file_id)
    assert archived is not None
    repo.path.chmod(PathMode.WRITE.value)
    archived.unlink()
    renamed = source.rename(tmp_path / "renamed.pdf")

    repo.dump(file_id, renamed)

    assert archived.read_bytes() == renamed.read_bytes()
    with Session(engine) as session:
        entry = session.get(FileIndex, file_id)
        assert entry is not None
        assert entry.original_path == str(source.resolve())
