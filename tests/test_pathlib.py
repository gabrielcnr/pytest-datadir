import sys
from pathlib import Path

import pytest
from pytest_datadir.plugin import _win32_longpath


def test_win32_longpath_idempotent(datadir: Path) -> None:
    """Double application should not prepend twice."""
    first = _win32_longpath(str(datadir))
    second = _win32_longpath(first)
    assert first == second


@pytest.mark.skipif(
    not sys.platform.startswith("win"), reason="Only makes sense on Windows"
)
def test_win32_longpath_relative(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Relative paths are made absolute, as the long path prefix disables parsing."""
    monkeypatch.chdir(tmp_path)
    for filename in ("file.txt", "file with spaces.txt", "caf\u00e9.txt"):
        Path(filename).write_text("contents")
        result = _win32_longpath(filename)
        assert Path(result).is_absolute()
        assert Path(result).read_text() == "contents"


@pytest.mark.skipif(
    not sys.platform.startswith("win"), reason="Only makes sense on Windows"
)
def test_win32_longpath_absolute() -> None:
    """Absolute paths only get the long path prefix."""
    assert _win32_longpath(r"C:\example\file.txt") == r"\\?\C:\example\file.txt"


def test_win32_longpath_non_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    """Paths are returned unchanged on other platforms."""
    monkeypatch.setattr(sys, "platform", "linux")
    assert _win32_longpath("file.txt") == "file.txt"


@pytest.mark.skipif(
    not sys.platform.startswith("win"), reason="Only makes sense on Windows"
)
def test_win32_longpath_unc(datadir: Path) -> None:
    """UNC paths need the `UNC` marker after the long path prefix."""
    unc_path = r"\\ComputerName\SharedFolder\Resource"
    longpath = _win32_longpath(unc_path)
    assert longpath.startswith("\\\\?\\UNC\\")
