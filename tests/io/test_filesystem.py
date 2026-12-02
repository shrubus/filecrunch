# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""Tests for io.filesystem module"""

# pylint: disable=missing-function-docstring
# pylint: disable=missing-class-docstring
# pylint: disable=redefined-outer-name

import os
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch

import pytest

from filecrunch.io.exceptions import IoError
from filecrunch.io.filesystem import (
    get_canonical_mode,
    IoPathModeError,
    temporarily_writable,
    init_internal_dir,
    PathMode,
    IoPermissionError,
    remove_internal_tree,
    move_internal_tree,
    project_directories,
)


def is_mode(path, mode):
    return path.stat().st_mode & 0o777 == mode


@pytest.fixture(scope="session", autouse=True)
def require_non_root_user():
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


@pytest.fixture
def internal_tree(tmp_removable, mode_enum):
    """
    Create the following structure and return path to internal/

    tmp/
    └── internal_parent/
        └── internal/
            ├── file_a.txt
            ├── file_b.txt
            └── dir1/
                ├── nested.txt
                └── dir2/
                    └── deep.txt

    All managed directories are created with `mode_enum`.
    """

    internal_parent = tmp_removable / "internal_parent"
    internal_parent.mkdir()

    internal = init_internal_dir(internal_parent / "internal", mode=mode_enum)
    dir1 = init_internal_dir(internal / "dir1", mode=mode_enum)
    dir2 = init_internal_dir(dir1 / "dir2", mode=mode_enum)

    with temporarily_writable(internal):
        (internal / "file_a.txt").write_text("a")
        (internal / "file_b.txt").write_text("b")

    with temporarily_writable(dir1):
        (dir1 / "nested.txt").write_text("nested")

    with temporarily_writable(dir2):
        (dir2 / "deep.txt").write_text("deep")

    assert internal.is_dir(follow_symlinks=False)
    assert dir2.is_dir(follow_symlinks=False)
    assert (dir2 / "deep.txt").is_file(follow_symlinks=False)

    return internal


modes = (
    0o500,  # typical read-only owner
    0o555,  # read-only for everyone
    0o700,  # normal private dir
    0o755,  # normal public dir
    0o777,  # fully open
)

mode_enums = PathMode.READ, PathMode.WRITE

modes_non_canonical = tuple(m for m in modes if m not in PathMode)
assert modes_non_canonical, f"No non-canonical modes to test: {modes_non_canonical}"


@pytest.mark.parametrize("mode_enum", mode_enums)
class TestGetCanonicalMode:

    ERR_MATCH = "non-canonical mode"

    def test_get_canonical_mode(self, mode_enum, internal_tree):

        internal_tree.chmod(mode_enum.value)
        extracted_mode_enum = get_canonical_mode(internal_tree)
        assert extracted_mode_enum == mode_enum

    @pytest.mark.parametrize("invalid_mode", modes_non_canonical)
    def test_raises_if_not_canonical_mode(self, invalid_mode, internal_tree):

        internal_tree.chmod(invalid_mode)

        with pytest.raises(IoPathModeError, match=self.ERR_MATCH):
            get_canonical_mode(internal_tree)

        assert is_mode(internal_tree, invalid_mode)


class TestTemporarilyWritable:

    ERR_PREFIX_RELAX = "Cannot relax permissions"
    ERR_PREFIX_RESTORE = "Cannot restore directory permissions"

    @pytest.mark.parametrize("mode", modes)
    def test_path_permissions_are_relaxed(self, tmp_removable, mode):

        tmp_removable.chmod(mode)
        with temporarily_writable(tmp_removable):
            assert is_mode(tmp_removable, 0o700)

    @pytest.mark.parametrize("mode", modes)
    def test_path_permissions_are_restored(self, tmp_removable, mode):

        tmp_removable.chmod(mode)
        with temporarily_writable(tmp_removable):
            pass
        assert is_mode(tmp_removable, mode)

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
        with pytest.raises(IoError, match=self.ERR_PREFIX_RESTORE):
            with temporarily_writable(tmp_removable):
                tmp_removable.rmdir()

    @pytest.mark.parametrize("mode", modes)
    def test_raises_if_path_moved(self, tmp_removable, mode):

        path = tmp_removable / "old"
        path.mkdir(mode)

        new_location = tmp_removable / "other" / "old"
        new_location.parent.mkdir()

        with pytest.raises(IoError, match=self.ERR_PREFIX_RESTORE):
            with temporarily_writable(path):
                path.rename(new_location)

    def test_raises_if_permissions_cannot_be_relaxed(self, tmp_removable):

        with patch("os.chmod", side_effect=PermissionError):
            with pytest.raises(IoPermissionError, match=self.ERR_PREFIX_RELAX):
                with temporarily_writable(tmp_removable):
                    pass

    def test_raises_if_path_is_symlink(self, tmp_removable):

        link = tmp_removable / "link"
        link.symlink_to(tmp_removable)

        with pytest.raises(IoError, match=self.ERR_PREFIX_RELAX):
            with temporarily_writable(link):
                pass

    def test_raises_if_path_is_file(self, tmp_removable):

        file = tmp_removable / "file"
        file.touch()

        with pytest.raises(IoError, match=self.ERR_PREFIX_RELAX):
            with temporarily_writable(file):
                pass


@pytest.mark.parametrize("mode_enum", mode_enums)
class TestInitInternalDirectory:

    ERR_PREFIX = "Internal directory cannot be created"

    def test_create_on_writable_external_directory(self, tmp_removable, mode_enum):

        internal_dir = init_internal_dir(tmp_removable / "internal", mode=mode_enum)

        assert internal_dir.exists()
        assert internal_dir.is_dir()
        assert is_mode(internal_dir, mode_enum.value)

    def test_idempotency(self, tmp_removable, mode_enum):

        first = init_internal_dir(tmp_removable / "internal", mode=mode_enum)
        second = init_internal_dir(tmp_removable / "internal", mode=mode_enum)

        assert first == second
        assert second.samefile(first)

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
        assert is_mode(internal_dir, mode_enum.value)
        assert is_mode(tmp_removable, external_mode)

    def test_create_on_internal_directory(self, tmp_removable, mode_enum):

        parent = init_internal_dir(tmp_removable / "parent", mode=mode_enum)
        internal_dir = init_internal_dir(parent / "internal", mode=mode_enum)

        assert internal_dir.exists()
        assert internal_dir.is_dir()
        assert is_mode(internal_dir, mode_enum.value)
        assert is_mode(parent, mode_enum.value)

    @pytest.mark.parametrize("existing_mode", modes)
    def test_create_if_path_is_existing_directory(self, tmp_removable, mode_enum, existing_mode):

        existing = tmp_removable / "existing"
        existing.mkdir(mode=existing_mode)

        internal = init_internal_dir(existing, mode=mode_enum)

        assert internal.exists()
        assert internal.is_dir()
        assert internal.samefile(existing)

        # overrides mode of existing directory:
        assert is_mode(internal, mode=mode_enum.value)

    def test_raises_if_parent_does_not_exist(self, tmp_removable, mode_enum):

        parent = tmp_removable / "parent"

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            _ = init_internal_dir(parent / "internal", mode=mode_enum)

    def test_raises_if_parent_is_a_file(self, tmp_removable, mode_enum):

        parent = tmp_removable / "parent"
        parent.touch()

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            _ = init_internal_dir(parent / "internal", mode=mode_enum)

    def test_raises_if_parent_is_a_symlink(self, tmp_removable, mode_enum):

        parent = tmp_removable / "parent"
        parent.mkdir()

        link = tmp_removable / "link"
        link.symlink_to(parent)

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            _ = init_internal_dir(link / "internal", mode=mode_enum)

    def test_raises_if_path_is_file(self, tmp_removable, mode_enum):

        existing = tmp_removable / "existing"
        existing.touch()

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            _ = init_internal_dir(existing, mode=mode_enum)

    def test_raises_if_path_is_symlink(self, tmp_removable, mode_enum):

        existing = tmp_removable / "existing"
        existing.mkdir()

        link = tmp_removable / "link"
        link.symlink_to(existing)

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            _ = init_internal_dir(link, mode=mode_enum)


@pytest.mark.parametrize("mode_enum", mode_enums)
class TestProjectDirectories:

    ERR_PREFIX = "Internal tree cannot be created"

    invalid_relative = (
        Path("~"),
        Path("~/ground/stem"),
        Path("."),
        Path(".."),
        Path("../ground/stem"),
        Path("ground/../stem"),
        Path("ground/stem/.."),
    )

    @pytest.fixture
    def into(self, tmp_removable, mode_enum):
        return init_internal_dir(tmp_removable / "user_home_dir", mode=mode_enum)

    @pytest.fixture
    def relative(self):
        return Path("ground", "root", "stem", "leaf")

    @staticmethod
    def assert_projection(relative, into, mode):
        """Check directories created according to specifications"""

        path = into / relative
        while path != into:
            assert path.is_dir(follow_symlinks=False)
            assert is_mode(path, mode)
            path = path.parent

    @staticmethod
    def assert_no_partial_projection(relative, into):
        """Check no partial internal tree is created on fail"""

        path = into / relative
        while path != into:
            assert not path.is_dir(follow_symlinks=False)
            path = path.parent

    def test_projection(self, relative, into):

        into_mode = into.stat().st_mode & 0o777

        result = project_directories(relative, into=into)

        assert is_mode(into, into_mode)
        assert result == (into / relative).resolve()
        self.assert_projection(relative, into, into_mode)

    def test_projection_is_idempotent(self, relative, into):

        into_mode = into.stat().st_mode & 0o777

        first = project_directories(relative, into=into)
        self.assert_projection(relative, into, into_mode)

        second = project_directories(relative, into=into)
        self.assert_projection(relative, into, into_mode)

        assert first == second
        assert second.samefile(first)

    @pytest.mark.parametrize("mode", modes)
    def test_projection_overrides_mode(self, relative, into, mode):

        into_mode = into.stat().st_mode & 0o777
        into.chmod(0o700)
        (into / relative).mkdir(parents=True, exist_ok=True, mode=mode)
        into.chmod(into_mode)

        project_directories(relative, into=into)

        self.assert_projection(relative, into, into_mode)

    @pytest.mark.parametrize("mode", modes)
    def test_projection_overrides_existing_partial_relative(self, relative, into, mode):

        into_mode = into.stat().st_mode & 0o777
        into.chmod(0o700)
        (into / relative.parent).mkdir(parents=True, exist_ok=True, mode=mode)
        into.chmod(into_mode)

        project_directories(relative, into=into)

        self.assert_projection(relative, into, into_mode)

    def test_raises_if_relative_is_absolute(self, relative, into):

        absolute = (into / relative).resolve()
        original_mode = into.stat().st_mode & 0o777

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            project_directories(absolute, into=into)

        assert is_mode(into, original_mode)
        self.assert_no_partial_projection(relative, into)

    @pytest.mark.parametrize("invalid", invalid_relative)
    def test_raises_if_relative_contains_forbidden_symbols(self, invalid, into):

        tree_signature = TestMoveInternalTree.tree_signature
        before = tree_signature(into.parent)

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            project_directories(invalid, into=into)

        assert tree_signature(into.parent) == before

    def test_raises_if_into_not_exists(self, relative, into):

        into.rmdir()

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            project_directories(relative, into=into)

        assert not into.exists()

    def test_raises_if_into_is_file(self, relative, into):

        into.rmdir()
        into.touch()
        original_mode = into.stat().st_mode & 0o777

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            project_directories(relative, into=into)

        assert into.is_file(follow_symlinks=False)
        assert is_mode(into, original_mode)
        self.assert_no_partial_projection(relative, into)

    def test_raises_if_into_is_symlink(self, tmp_removable, relative, into):

        original_mode = into.stat().st_mode & 0o777
        link = tmp_removable / "link"
        link.symlink_to(into)

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            project_directories(relative, into=link)

        assert link.exists() and link.is_symlink()
        assert into.is_dir(follow_symlinks=False) and is_mode(into, original_mode)
        self.assert_no_partial_projection(relative, into)

    def test_raises_if_into_is_dangling_symlink(self, tmp_removable, relative, into):

        link = tmp_removable / "link"
        link.symlink_to(into)
        into.rmdir()

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            project_directories(relative, into=link)

        assert link.is_symlink() and not link.exists()

    def test_raises_if_relative_path_is_a_file(self, relative, into):

        original_mode = into.stat().st_mode & 0o777
        file = into / relative
        into.chmod(0o700)
        file.parent.mkdir(parents=True)
        into.chmod(original_mode)
        file.write_text("file")

        with pytest.raises(IoError, match=TestInitInternalDirectory.ERR_PREFIX):
            project_directories(relative, into=into)

        assert into.is_dir(follow_symlinks=False) and is_mode(into, original_mode)
        assert file.read_text() == "file"

    def test_raises_if_relative_path_is_a_symlink(self, tmp_removable, relative, into):

        original_mode = into.stat().st_mode & 0o777
        random_dir = tmp_removable / "random_dir"
        random_dir.mkdir()
        link = into / relative
        into.chmod(0o700)
        link.parent.mkdir(parents=True)
        into.chmod(original_mode)
        link.symlink_to(random_dir)

        with pytest.raises(IoError, match=TestInitInternalDirectory.ERR_PREFIX):
            project_directories(relative, into=into)

        assert into.is_dir(follow_symlinks=False) and is_mode(into, original_mode)
        assert link.is_symlink() and link.resolve() == random_dir.resolve()

    def test_raises_if_relative_path_is_a_dangling_symlink(self, tmp_removable, relative, into):

        original_mode = into.stat().st_mode & 0o777
        random_dir = tmp_removable / "random_dir"
        random_dir.mkdir()
        link = into / relative
        into.chmod(0o700)
        link.parent.mkdir(parents=True)
        into.chmod(original_mode)
        link.symlink_to(random_dir)
        random_dir.rmdir()

        with pytest.raises(IoError, match=TestInitInternalDirectory.ERR_PREFIX):
            project_directories(relative, into=into)

        assert into.is_dir(follow_symlinks=False) and is_mode(into, original_mode)
        assert link.is_symlink() and not link.exists()

    @pytest.mark.parametrize("invalid", modes_non_canonical)
    def test_raises_if_into_mode_is_non_canonical(self, relative, into, invalid):

        into.chmod(invalid)

        with pytest.raises(IoPathModeError, match=TestGetCanonicalMode.ERR_MATCH):
            project_directories(relative, into=into)

        assert into.is_dir(follow_symlinks=False) and is_mode(into, invalid)
        self.assert_no_partial_projection(relative, into)


@pytest.mark.parametrize("mode_enum", mode_enums)
class TestRemoveInternalTree:

    ERR_PREFIX = "Internal directory cannot be removed"

    @pytest.fixture
    def symlinks(self, internal_tree):
        """
        Add symlinks to internal tree:

        tmp/
        └── internal_parent/
            ├── internal/
            │   ├── link_to_external_dir -> ../external_dir
            │   ├── link_to_external_file -> ../external_file
            │
            ├── external_dir/
            └── external_file

        """

        ext_dir = internal_tree.parent / "external_dir"
        ext_dir.mkdir()
        ext_file = internal_tree.parent / "external_file"
        ext_file.write_text("external file")

        with temporarily_writable(internal_tree):
            link_ext_dir = internal_tree / "link_to_external_dir"
            link_ext_dir.symlink_to(ext_dir, target_is_directory=True)
            link_ext_file = internal_tree / "link_to_external_file"
            link_ext_file.symlink_to(ext_file)

        assert link_ext_dir.is_symlink()
        assert link_ext_file.is_symlink()

        symlinks = {
            "dir": {"target": ext_dir, "link": link_ext_dir},
            "file": {"target": ext_file, "link": link_ext_file},
        }
        return symlinks

    def test_remove_from_writable_parent(self, internal_tree):

        remove_internal_tree(internal_tree)

        assert internal_tree.parent.exists()
        assert not internal_tree.exists()

    def test_remove_from_readonly_parent(self, internal_tree):

        internal_tree.parent.chmod(0o500)
        remove_internal_tree(internal_tree)

        assert internal_tree.parent.exists()
        assert is_mode(internal_tree.parent, 0o500)
        assert not internal_tree.exists()

    def test_remove_symlink_to_but_keep_external_directory(self, internal_tree, symlinks):

        remove_internal_tree(internal_tree)

        assert internal_tree.parent.exists()
        assert not internal_tree.exists()
        assert symlinks["dir"]["target"].is_dir(follow_symlinks=False)
        assert not symlinks["dir"]["link"].exists()

    def test_remove_symlink_to_but_keep_external_file(self, internal_tree, symlinks):

        remove_internal_tree(internal_tree)

        assert internal_tree.parent.exists()
        assert not internal_tree.exists()
        assert symlinks["file"]["target"].is_file(follow_symlinks=False)
        assert not symlinks["file"]["link"].exists()

    def test_raises_if_path_is_file(self, internal_tree):

        file = internal_tree / "file_a.txt"
        assert file.is_file(follow_symlinks=False)

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            remove_internal_tree(file)

    def test_raises_if_path_is_symlink(self, internal_tree):

        link = internal_tree.parent / "link"
        link.symlink_to(internal_tree, target_is_directory=True)
        assert link.is_symlink()

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            remove_internal_tree(link)


@pytest.mark.parametrize("mode_enum", mode_enums)
class TestMoveInternalTree:

    ERR_PREFIX = "Cannot move internal directory"

    @pytest.fixture
    def dst(self, tmp_removable, internal_tree):
        """
        Create the following structure and return path to destination/

        tmp/
        └── destination_parent/
            └── internal/

        """

        destination_parent = tmp_removable / "destination_parent"
        destination_parent.mkdir()
        assert not destination_parent.samefile(internal_tree.parent)

        return destination_parent / internal_tree.name

    @staticmethod
    def tree_entries(root):
        result = set()
        for p in root.rglob("*"):
            rel = p.relative_to(root)
            if p.is_symlink():
                result.add((str(rel), "link"))
            elif p.is_dir():
                result.add((str(rel), "dir"))
            else:
                result.add((str(rel), "file"))
        return result

    @staticmethod
    def tree_file_content(root):
        result = set()
        for p in root.rglob("*"):
            rel = p.relative_to(root)
            if p.is_file(follow_symlinks=False):
                result.add((str(rel), sha256(p.read_bytes()).hexdigest()))
        return result

    @staticmethod
    def tree_modes(root):
        result = {(".", root.stat().st_mode & 0o777)}

        for p in root.rglob("*"):
            rel = p.relative_to(root)
            result.add((str(rel), p.stat().st_mode & 0o777))

        return result

    @classmethod
    def tree_signature(cls, root):
        return {
            "entries": cls.tree_entries(root),
            "file_content": cls.tree_file_content(root),
            "modes": cls.tree_modes(root),
        }

    def test_move_if_writable_parents(self, internal_tree, dst):

        expected_signature = self.tree_signature(internal_tree)

        move_internal_tree(internal_tree, dst)

        assert dst.is_dir()
        assert not internal_tree.exists()

        assert self.tree_signature(dst) == expected_signature

    def test_move_if_src_parent_readonly(self, internal_tree, dst):

        expected_signature = self.tree_signature(internal_tree)

        internal_tree.parent.chmod(0o500)  # read only
        move_internal_tree(internal_tree, dst)

        assert is_mode(internal_tree.parent, 0o500)

        assert dst.is_dir()
        assert not internal_tree.exists()

        assert self.tree_signature(dst) == expected_signature

    def test_raises_if_dst_parent_is_readonly(self, internal_tree, dst):

        expected_signature = self.tree_signature(internal_tree)

        dst.parent.chmod(0o500)

        with pytest.raises(IoPermissionError, match=self.ERR_PREFIX):
            move_internal_tree(internal_tree, dst)

        assert internal_tree.exists()
        assert not dst.exists()
        assert self.tree_signature(internal_tree) == expected_signature

    def test_raises_if_src_is_file(self, internal_tree, dst):

        file = internal_tree.parent / "file"
        file.write_text("src is file")

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            move_internal_tree(file, dst)

        assert file.read_text() == "src is file"
        assert not dst.exists()

    def test_raises_if_src_is_symlink(self, internal_tree, dst):

        link = internal_tree.parent / "link"
        link.symlink_to(internal_tree)
        expected_signature = self.tree_signature(internal_tree)

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            move_internal_tree(link, dst)

        assert link.is_symlink() and link.resolve() == internal_tree.resolve()
        assert not dst.exists()
        assert self.tree_signature(internal_tree) == expected_signature

    def test_raises_if_src_not_exists(self, internal_tree, dst):

        src_not_exists = internal_tree.parent / "src_not_exists"

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            move_internal_tree(src_not_exists, dst)

        assert not src_not_exists.exists()
        assert not dst.exists()

    def test_raises_if_dst_exists(self, internal_tree, dst):

        dst.mkdir()
        expected_dst = self.tree_signature(dst)
        expected_internal_tree = self.tree_signature(internal_tree)

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            move_internal_tree(internal_tree, dst)

        assert self.tree_signature(dst) == expected_dst
        assert self.tree_signature(internal_tree) == expected_internal_tree

    def test_raises_if_dst_parent_not_exists(self, internal_tree, dst):

        dst.parent.rmdir()
        expected_internal_tree = self.tree_signature(internal_tree)

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            move_internal_tree(internal_tree, dst)

        assert not dst.parent.exists() and not dst.exists()
        assert self.tree_signature(internal_tree) == expected_internal_tree

    def test_raises_if_dst_parent_is_file(self, internal_tree, dst):

        dst.parent.rmdir()
        dst.parent.touch()
        expected_internal_tree = self.tree_signature(internal_tree)

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            move_internal_tree(internal_tree, dst)

        assert dst.parent.is_file()
        assert not dst.exists()
        assert self.tree_signature(internal_tree) == expected_internal_tree

    def test_raises_if_dst_parent_is_symlink(self, internal_tree, dst):

        random_dir = internal_tree.parent / "random_dir"
        random_dir.mkdir()

        dst.parent.rmdir()
        dst.parent.symlink_to(random_dir, target_is_directory=True)

        expected_internal_tree = self.tree_signature(internal_tree)

        with pytest.raises(IoError, match=self.ERR_PREFIX):
            move_internal_tree(internal_tree, dst)

        assert dst.parent.is_symlink() and dst.parent.resolve() == random_dir.resolve()
        assert not dst.exists()
        assert self.tree_signature(internal_tree) == expected_internal_tree
