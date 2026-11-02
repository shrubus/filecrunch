"""Tests for io.filesystem module"""

# pylint: disable=missing-function-docstring
# pylint: disable=missing-class-docstring
# pylint: disable=redefined-outer-name

import os
from unittest.mock import patch
import pytest

from billcruncher.io.filesystem import temporarily_writable, IoPermissionError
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


class TestInitInternalDirectory:  # pylint: disable=too-few-public-methods

    def test_init_internal_directory(self):
        pass


class TestRemoveInternalTree:  # pylint: disable=too-few-public-methods
    def test_remove_internal_tree(self):
        pass


class TestProjectDirectories:  # pylint: disable=too-few-public-methods

    def test_project_directories(self):
        pass
