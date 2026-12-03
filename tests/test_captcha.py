from __future__ import annotations

from pathlib import Path
from typing import Any

from mcp_jumpserver_gui_sucks import captcha


def test_default_captcha_path_uses_platform_temp_directory(
    monkeypatch: Any,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(captcha.tempfile, "gettempdir", lambda: str(tmp_path))

    assert captcha.default_captcha_path("abc123") == tmp_path / "jumpserver-captcha-abc123.png"


def test_open_captcha_uses_windows_default_viewer(
    monkeypatch: Any,
    tmp_path: Path,
) -> None:
    opened: list[str] = []
    monkeypatch.setattr(captcha.sys, "platform", "win32")
    monkeypatch.setattr(captcha.os, "startfile", lambda path: opened.append(path), raising=False)

    assert captcha.open_captcha_path(tmp_path / "captcha.png") is None
    assert opened == [str(tmp_path / "captcha.png")]


def test_open_captcha_reports_windows_viewer_errors(
    monkeypatch: Any,
    tmp_path: Path,
) -> None:
    def fail_to_open(_path: str) -> None:
        raise OSError("No associated image viewer")

    monkeypatch.setattr(captcha.sys, "platform", "win32")
    monkeypatch.setattr(captcha.os, "startfile", fail_to_open, raising=False)

    assert captcha.open_captcha_path(tmp_path / "captcha.png") == (
        "The image opener failed: No associated image viewer"
    )


def test_open_captcha_launches_posix_viewer_without_blocking(
    monkeypatch: Any,
    tmp_path: Path,
) -> None:
    launched: list[tuple[list[str], dict[str, Any]]] = []
    monkeypatch.setattr(captcha.sys, "platform", "linux")
    monkeypatch.setattr(
        captcha.subprocess,
        "Popen",
        lambda command, **kwargs: launched.append((command, kwargs)),
    )

    assert captcha.open_captcha_path(tmp_path / "captcha.png") is None
    assert launched[0][0] == ["xdg-open", str(tmp_path / "captcha.png")]
