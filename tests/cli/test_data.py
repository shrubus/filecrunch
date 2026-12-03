# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""Tests for the data export command."""

# pylint: disable=missing-function-docstring
# pylint: disable=redefined-outer-name

import argparse
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Mapped

from filecrunch.cli.commands.data import export_data, register
from filecrunch.io.storage import DataBaseSchema, DataRepo, setup_database


class SampleModel(BaseModel):
    """Small configured record used to exercise CSV export."""

    model_config = ConfigDict(from_attributes=True)

    name: str
    amount: float
    active: bool
    created: date | None


class SampleTable(DataBaseSchema):  # pylint: disable=too-few-public-methods
    """Storage table mirroring SampleModel."""

    __tablename__ = "sample_export_rows"

    name: Mapped[str]
    amount: Mapped[float]
    active: Mapped[bool]
    created: Mapped[date | None]


@pytest.fixture
def data_repo(tmp_path):

    data_root = tmp_path / "data"
    data_root.mkdir()
    repo = DataRepo(
        engine=setup_database(data_root),
        model_cls=SampleModel,
        table_cls=SampleTable,
    )
    repo.dump("b", SampleModel(name="beta", amount=-3.0, active=False, created=None))
    repo.dump("a", SampleModel(name="alpha", amount=12.5, active=True, created=date(2026, 1, 2)))

    return repo


def test_records_returns_all_records_in_file_id_order(data_repo):
    records = data_repo.records()

    assert [record.name for record in records] == ["alpha", "beta"]
    assert records[0].created == date(2026, 1, 2)


def test_export_data_writes_configured_fields_without_fid(data_repo, tmp_path):
    output = tmp_path / "bills.csv"
    ctx = SimpleNamespace(data_repo=data_repo)
    args = SimpleNamespace(to_csv=output)

    export_data(ctx, args)

    assert output.read_text(encoding="utf-8").splitlines() == [
        "name,amount,active,created",
        "alpha,12.5,True,2026-01-02",
        "beta,-3.0,False,",
    ]


def _build_data_parser():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    register(commands)
    return parser


def test_data_export_requires_format():
    with pytest.raises(SystemExit) as exc_info:
        _build_data_parser().parse_args(["data", "export"])

    assert exc_info.value.code == 2


def test_data_export_parser_selects_csv_adapter():
    args = _build_data_parser().parse_args(["data", "export", "--to-csv", "bills.csv"])

    assert args.to_csv == Path("bills.csv")
    assert args.func is export_data
