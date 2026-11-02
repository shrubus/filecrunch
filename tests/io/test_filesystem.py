"""Tests for io.filesystem module"""

# pylint: disable=missing-function-docstring
# pylint: disable=missing-class-docstring
# pylint: disable=redefined-outer-name

import os
from unittest.mock import patch
import pytest

from billcruncher.io.filesystem import (
    temporarily_writable,
    init_internal_dir,
    PathMode,
    IoPermissionError,
)
from billcruncher.io import IoError


def assert_is_mode(path, mode):
    assert path.stat().st_mode & 0o777 == mode


@pytest.fixture(scope="session", autouse=True)
def require_non_root():
    if not hasattr(os, "geteuid"):
        pytest.exit("These tests require POSIX geteuid()", returncode=pytest.ExitCode.USAGE_ERROR)
    if os.geteuid() == 0:
        pytest.exit(
            "Refusing to run as root: root bypasses POSIX permission checks, "
            "so chmod-based tests would silently pass. Run pytest as an "
            "unprivileged user (e.g. `docker run --user $(id -u):$(id -g)`).",
            returncode=pytest.ExitCode.USAGE_ERROR,
        )


@pytest.fixture
def tmp_removable(tmp_path):
    """Relax permissions after each test so pytest can remove tmp_path."""

    try:
        yield tmp_path
    finally:
        if tmp_path.exists():
            for path in tmp_path.rglob("*"):
                if path.is_symlink():
                    continue
                path.chmod(0o755)
            tmp_path.chmod(0o755)


modes = [
    0o500,  # typical read-only owner
    0o555,  # read-only for everyone
    0o700,  # normal private dir
    0o755,  # normal public dir
    0o777,  # fully open
]


class TestTemporarilyWritable:

    @pytest.mark.parametrize("mode", modes)
    def test_path_permissions_are_relaxed(self, tmp_removable, mode):

        tmp_removable.chmod(mode)
        with temporarily_writable(tmp_removable):
            assert_is_mode(tmp_removable, 0o700)

    @pytest.mark.parametrize("mode", modes)
    def test_path_permissions_are_restored(self, tmp_removable, mode):

        tmp_removable.chmod(mode)
        with temporarily_writable(tmp_removable):
            pass
        assert_is_mode(tmp_removable, mode)

    @pytest.mark.parametrize("mode", modes)
    def test_path_is_writable(self, tmp_removable, mode):

        subdir = tmp_removable / "subdir"
        subdir.mkdir()
        subdir.chmod(mode)

        file = tmp_removable / "file"
        file.touch()
        file.chmod(mode)

        tmp_removable.chmod(mode)
        with temporarily_writable(tmp_removable):
            new_file = file.rename(file.parent / "new_file")
            file.touch()
            new_dir = subdir.rename(subdir.parent / "new_dir")

        assert new_file.is_file()
        assert new_file.name == "new_file"
        assert file.exists()
        assert new_dir.is_dir()
        assert not subdir.exists()

    @pytest.mark.parametrize("mode", modes)
    def test_raises_if_path_deleted(self, tmp_removable, mode):

        tmp_removable.chmod(mode)
        with pytest.raises(IoError):
            with temporarily_writable(tmp_removable):
                tmp_removable.rmdir()

    @pytest.mark.parametrize("mode", modes)
    def test_raises_if_path_moved(self, tmp_removable, mode):

        path = tmp_removable / "old"
        path.mkdir(mode)

        new_location = tmp_removable / "other" / "old"
        new_location.parent.mkdir()

        with pytest.raises(IoError):
            with temporarily_writable(path):
                path.rename(new_location)

    def test_raises_if_permissions_cannot_be_relaxed(self, tmp_removable):

        with patch("os.chmod", side_effect=PermissionError):
            with pytest.raises(IoPermissionError):
                with temporarily_writable(tmp_removable):
                    pass

    def test_raises_if_path_is_symlink(self, tmp_removable):

        link = tmp_removable / "link"
        link.symlink_to(tmp_removable)

        with pytest.raises(IoError):
            with temporarily_writable(link):
                pass

    def test_raises_if_path_is_file(self, tmp_removable):

        file = tmp_removable / "file"
        file.touch()

        with pytest.raises(IoError):
            with temporarily_writable(file):
                pass


@pytest.mark.parametrize("mode_enum", [PathMode.READ, PathMode.WRITE])
class TestInitInternalDirectory:

    err_msg_prefix = "Internal directory cannot be created"

    def test_create_on_writable_external_directory(self, tmp_removable, mode_enum):

        internal_dir = init_internal_dir(tmp_removable / "internal", mode=mode_enum)

        assert internal_dir.exists()
        assert internal_dir.is_dir()
        assert_is_mode(internal_dir, mode_enum.value)

    def test_create_on_readonly_external_directory(self, tmp_removable, mode_enum):
        """
        The function does not differentiate internal from external directories.
        If the caller has sufficient permissions or owns the directory it relax
        the permissions, create the internal directory and then restores parent
        permissions
        """

        external_mode = 0o500
        tmp_removable.chmod(external_mode)

        internal_dir = init_internal_dir(tmp_removable / "internal", mode=mode_enum)

        assert internal_dir.exists()
        assert internal_dir.is_dir()
        assert_is_mode(internal_dir, mode_enum.value)
        assert_is_mode(tmp_removable, external_mode)

    def test_create_on_internal_directory(self, tmp_removable, mode_enum):

        parent = init_internal_dir(tmp_removable / "parent", mode=mode_enum)
        internal_dir = init_internal_dir(parent / "internal", mode=mode_enum)

        assert internal_dir.exists()
        assert internal_dir.is_dir()
        assert_is_mode(internal_dir, mode_enum.value)
        assert_is_mode(parent, mode_enum.value)

    @pytest.mark.parametrize("existing_mode", modes)
    def test_path_is_existing_directory(self, tmp_removable, mode_enum, existing_mode):

        existing = tmp_removable / "existing"
        existing.mkdir(mode=existing_mode)

        internal = init_internal_dir(existing, mode=mode_enum)

        assert internal.exists()
        assert internal.is_dir()
        assert internal.samefile(existing)
        assert_is_mode(internal, mode=mode_enum.value)

    def test_raises_if_parent_does_not_exist(self, tmp_removable, mode_enum):

        parent = tmp_removable / "parent"

        with pytest.raises(IoError, match=self.err_msg_prefix):
            _ = init_internal_dir(parent / "internal", mode=mode_enum)

    def test_raises_if_parent_is_a_file(self, tmp_removable, mode_enum):

        parent = tmp_removable / "parent"
        parent.touch()

        with pytest.raises(IoError, match=self.err_msg_prefix):
            _ = init_internal_dir(parent / "internal", mode=mode_enum)

    def test_raises_if_parent_is_a_symlink(self, tmp_removable, mode_enum):

        parent = tmp_removable / "parent"
        parent.mkdir()

        link = tmp_removable / "link"
        link.symlink_to(parent)

        with pytest.raises(IoError, match=self.err_msg_prefix):
            _ = init_internal_dir(link / "internal", mode=mode_enum)

    def test_raises_if_path_is_file(self, tmp_removable, mode_enum):

        existing = tmp_removable / "existing"
        existing.touch()

        with pytest.raises(IoError, match=self.err_msg_prefix):
            _ = init_internal_dir(existing, mode=mode_enum)

    def test_raises_if_path_is_symlink(self, tmp_removable, mode_enum):

        existing = tmp_removable / "existing"
        existing.mkdir()

        link = tmp_removable / "link"
        link.symlink_to(existing)

        with pytest.raises(IoError, match=self.err_msg_prefix):
            _ = init_internal_dir(link, mode=mode_enum)


class TestRemoveInternalTree:  # pylint: disable=too-few-public-methods
    def test_remove_internal_tree(self):
        pass


class TestProjectDirectories:  # pylint: disable=too-few-public-methods

    def test_project_directories(self):
        pass
