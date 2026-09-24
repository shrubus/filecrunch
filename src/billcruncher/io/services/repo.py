"""
Service definitions for repository aggregation within the I/O subsystem.
"""

from dataclasses import dataclass
from pydantic import BaseModel

from ..storage import JsonDataRepo, FileRepo


@dataclass(frozen=True)
class RepoService[T: BaseModel]:
    """
    Aggregate the file and data repositories used by the application. Both repositories
    operate in parallel, and file-specific data is associated by a shared identifier (UUID
    or hash). This service provides the infrastructure-level persistence layer for a single
    runtime session.
    """

    data: JsonDataRepo[T]
    file: FileRepo
