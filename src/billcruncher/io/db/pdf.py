"""
PDF-backed bill storage backend.

Stores and retrieves raw PDF files under a state root.
"""

from pathlib import Path
import shutil
import os

from ..fs_permissions import PathMode, temporarily_writable, initialize_dir
from .base import BaseBillRepo


class PdfBillRepo(BaseBillRepo[Path]):
    """
    PDF-based implementation of BaseBillRepo.

    Each bill is stored as a single PDF file named "<bill_id>.pdf" under
    the `<state_root>/files/` directory.
    """

    def __init__(self, state_root: Path, mode: PathMode = PathMode.READ):
        super().__init__(state_root, mode)
        self.db_root = initialize_dir(state_root / "files", mode)

    def _path_for(self, bill_id: str) -> Path:
        """Return the filesystem path for the bill's PDF file."""
        return self.db_root / f"{bill_id}.pdf"

    def dump(self, bill_id: str, path: Path) -> None:  # pylint: disable=W0237
        """Store a PDF file under the canonical repo location."""
        target = self._path_for(bill_id)
        tmp = target.with_suffix(".tmp")
        with temporarily_writable(self.db_root):
            shutil.copy2(path, tmp)
            os.replace(tmp, target)

    def load(self, bill_id: str) -> Path | None:
        """Load raw PDF bytes, returning None if missing."""
        path = self._path_for(bill_id)
        if not path.exists():
            return None
        return path

    def exists(self, bill_id: str) -> bool:
        """Check whether a PDF file exists for the given bill_id."""
        return self._path_for(bill_id).exists()

    def list_ids(self) -> list[str]:
        """List all bill_ids stored as PDF files."""
        if not self.db_root.exists():
            return []
        return [p.stem for p in self.db_root.glob("*.pdf")]
