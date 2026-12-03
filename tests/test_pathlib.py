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
    monkeypatch.chdir(tmp_path)
    for filename in ("file.txt", "file with spaces.txt", "caf\u00e9.txt"):
        Path(filename).write_text("contents")
        result = _win32_longpath(filename)
        assert Path(result).is_absolute()
        assert Path(result).read_text() == "contents"

    absolute = r"C:\example\file.txt"
    prefixed = r"\\?\C:\example\file.txt"
    assert _win32_longpath(absolute) == prefixed
    assert _win32_longpath(prefixed) == prefixed

    monkeypatch.setattr(sys, "platform", "linux")
    assert _win32_longpath("file.txt") == "file.txt"


@pytest.mark.skipif(
    not sys.platform.startswith("win"), reason="Only makes sense on Windows"
)
def test_win32_longpath_unc(datadir: Path) -> None:
    unc_path = r"\\ComputerName\SharedFolder\Resource"
    longpath = _win32_longpath(unc_path)
    assert longpath.startswith("\\\\?\\UNC\\")
