import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from pytest_datadir.plugin import _win32_longpath
from pytest_datadir.plugin import LazyDataDir


@pytest.fixture(autouse=True, scope="module")
def create_long_file_path() -> Iterator[None]:
    """
    Create a very long file name to ensure datadir can copy it correctly.

    We don't just create this file in the repository because this makes it
    problematic to clone on Windows without LongPaths enabled in the system.
    """
    filename = Path(__file__).with_suffix("") / ("a" * 250 + ".txt")
    long_filename = Path(_win32_longpath(str(filename)))
    long_filename.touch()
    try:
        yield
    finally:
        long_filename.unlink(missing_ok=True)


def test_read_hello(datadir: Path) -> None:
    assert set(os.listdir(str(datadir))) == {
        "local_directory",
        "hello.txt",
        "over.txt",
        "a" * 250 + ".txt",
    }
    with (datadir / "hello.txt").open() as fp:
        contents = fp.read()
    assert contents == "Hello, world!\n"


def test_attribute_preservation_of_test_file(
    datadir: Path,
    original_datadir: Path,
    shared_datadir: Path,
    request: pytest.FixtureRequest,
) -> None:
    original_filename = original_datadir / "hello.txt"
    filename = datadir / "hello.txt"
    old_attributes = os.stat(original_filename)
    new_attributes = os.stat(filename)
    assert new_attributes.st_mode == old_attributes.st_mode
    assert new_attributes.st_uid == old_attributes.st_uid
    assert new_attributes.st_gid == old_attributes.st_gid
    assert new_attributes.st_size == old_attributes.st_size
    assert new_attributes.st_mtime == old_attributes.st_mtime


def test_change_test_files(
    datadir: Path,
    original_datadir: Path,
    shared_datadir: Path,
    request: pytest.FixtureRequest,
) -> None:
    filename = datadir / "hello.txt"
    with filename.open("w") as fp:
        fp.write("Modified text!\n")

    original_filename = original_datadir / "hello.txt"
    with original_filename.open() as fp:
        assert fp.read() == "Hello, world!\n"

    with filename.open() as fp:
        assert fp.read() == "Modified text!\n"

    shared_filename = shared_datadir / "over.txt"
    with shared_filename.open("w") as fp:
        fp.write("changed")
    shared_original = os.path.join(request.fspath.dirname, "data", "over.txt")
    with open(shared_original) as fp:
        assert fp.read().strip() == "8000"


def test_read_spam_from_other_dir(shared_datadir: Path) -> None:
    filename = shared_datadir / "spam.txt"
    with filename.open() as fp:
        contents = fp.read()
    assert contents == "eggs\n"


def test_file_override(shared_datadir: Path, datadir: Path) -> None:
    """The same file is in the module dir and global data.
    Shared files are kept in a different temp directory"""
    shared_filepath = shared_datadir / "over.txt"
    private_filepath = datadir / "over.txt"
    assert shared_filepath.is_file()
    assert private_filepath.is_file()
    assert shared_filepath != private_filepath


def test_local_directory(datadir: Path) -> None:
    directory = datadir / "local_directory"
    assert directory.is_dir()
    filename = directory / "file.txt"
    assert filename.is_file()
    with filename.open() as fp:
        contents = fp.read()
    assert contents.strip() == "local contents"


def test_shared_directory(shared_datadir: Path) -> None:
    assert shared_datadir.is_dir()
    filename = shared_datadir / "shared_directory" / "file.txt"
    assert filename.is_file()
    with filename.open() as fp:
        contents = fp.read()
    assert contents.strip() == "global contents"


def test_lazy_copy(lazy_datadir: LazyDataDir) -> None:
    # The temporary directory starts empty.
    assert {x.name for x in lazy_datadir.tmp_path.iterdir()} == set()

    # Lazy copy file.
    hello = lazy_datadir / "hello.txt"
    assert {x.name for x in lazy_datadir.tmp_path.iterdir()} == {"hello.txt"}
    assert hello.read_text() == "Hello, world!\n"

    # Accessing the same file multiple times does not copy the file again.
    hello.write_text("Hello world, hello world.")
    hello = lazy_datadir / Path("hello.txt")
    assert hello.read_text() == "Hello world, hello world."

    # Lazy copy data directory.
    local_dir = lazy_datadir / "local_directory"
    assert {x.name for x in lazy_datadir.tmp_path.iterdir()} == {
        "hello.txt",
        "local_directory",
    }
    assert local_dir.is_dir() is True
    assert local_dir.joinpath("file.txt").read_text() == "local contents"

    # It is OK to request a file that does not exist in the data directory.
    fn = lazy_datadir / "new-file.txt"
    assert fn.exists() is False
    fn.write_text("new contents")
    assert {x.name for x in lazy_datadir.tmp_path.iterdir()} == {
        "hello.txt",
        "local_directory",
        "new-file.txt",
    }


def test_lazy_copy_sub_directory(lazy_datadir: LazyDataDir) -> None:
    """Copy via file by using a sub-directory (#99)."""
    # The temporary directory starts empty.
    assert {x.name for x in lazy_datadir.tmp_path.iterdir()} == set()

    # Lazy copy file in a sub-directory.
    fn = lazy_datadir / "local_directory/file.txt"
    assert {x.name for x in lazy_datadir.tmp_path.iterdir()} == {
        "local_directory",
    }
    assert fn.read_text() == "local contents"


def test_shared_lazy_copy(lazy_shared_datadir: LazyDataDir, tmp_path: Path) -> None:
    # The temporary directory starts containing only an empty data directory.
    assert {x.name for x in tmp_path.iterdir()} == {"data"}
    assert {x.name for x in lazy_shared_datadir.tmp_path.iterdir()} == set()

    # Lazy copy file.
    spam = lazy_shared_datadir / "spam.txt"
    assert {x.name for x in lazy_shared_datadir.tmp_path.iterdir()} == {"spam.txt"}
    assert spam.read_text() == "eggs\n"

    # Accessing the same file multiple times does not copy the file again.
    spam.write_text("eggs and ham\n")
    spam = lazy_shared_datadir / Path("spam.txt")
    assert spam.read_text() == "eggs and ham\n"

    # Lazy copy data directory.
    shared_dir = lazy_shared_datadir / "shared_directory"
    assert {x.name for x in lazy_shared_datadir.tmp_path.iterdir()} == {
        "spam.txt",
        "shared_directory",
    }
    assert shared_dir.is_dir() is True
    assert shared_dir.joinpath("file.txt").read_text() == "global contents"

    # It is OK to request a file that does not exist in the data directory.
    fn = lazy_shared_datadir / "new-file.txt"
    assert fn.exists() is False
    fn.write_text("new contents")
    assert {x.name for x in lazy_shared_datadir.tmp_path.iterdir()} == {
        "spam.txt",
        "shared_directory",
        "new-file.txt",
    }


def test_shared_lazy_copy_sub_directory(
    lazy_shared_datadir: LazyDataDir, tmp_path: Path
) -> None:
    """Copy via file by using a sub-directory (#99)."""
    # The temporary directory starts containing only an empty data directory.
    assert {x.name for x in tmp_path.iterdir()} == {"data"}
    assert {x.name for x in lazy_shared_datadir.tmp_path.iterdir()} == set()

    # Lazy copy file in a sub-directory.
    fn = lazy_shared_datadir / "shared_directory/file.txt"
    assert {x.name for x in lazy_shared_datadir.tmp_path.iterdir()} == {
        "shared_directory",
    }
    assert fn.read_text() == "global contents"


def test_lazy_datadir_rejects_parent_traversal(lazy_datadir: LazyDataDir) -> None:
    with pytest.raises(ValueError, match="escapes the data directory"):
        lazy_datadir / "../outside.txt"


def test_lazy_datadir_rejects_absolute_path(
    lazy_datadir: LazyDataDir, tmp_path: Path
) -> None:
    with pytest.raises(ValueError, match="must be relative"):
        lazy_datadir / (tmp_path / "outside.txt")


def test_lazy_shared_datadir_rejects_parent_traversal(
    lazy_shared_datadir: LazyDataDir,
) -> None:
    with pytest.raises(ValueError, match="escapes the data directory"):
        lazy_shared_datadir / "../outside.txt"


def test_lazy_datadir_allows_normalized_relative_path(
    lazy_datadir: LazyDataDir,
) -> None:
    fn = lazy_datadir / "local_directory/../hello.txt"
    assert fn.read_text() == "Hello, world!\n"


def test_lazy_datadir_rejects_escaping_symlink(tmp_path: Path) -> None:
    original_dir = tmp_path / "original"
    target_dir = tmp_path / "target"
    original_dir.mkdir()
    target_dir.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("secret")
    link = original_dir / "escape.txt"
    try:
        link.symlink_to(outside)
    except OSError:
        pytest.skip("symlinks are not supported in this environment")

    lazy = LazyDataDir(original_dir, target_dir)
    with pytest.raises(ValueError, match="escapes the data directory"):
        lazy / "escape.txt"
    assert not (target_dir / "escape.txt").exists()
