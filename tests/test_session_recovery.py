from __future__ import annotations

import asyncio
import io
from argparse import Namespace
from pathlib import Path
from typing import Any

from mcp_jumpserver_gui_sucks import cli, service
from mcp_jumpserver_gui_sucks.auth_refresh import (
    TerminalCookieRefreshResult,
    TerminalSessionRefreshRequiredError,
)
from mcp_jumpserver_gui_sucks.auth_state import AuthState, CookieState
from mcp_jumpserver_gui_sucks.cli_login import CLILoginResult
from mcp_jumpserver_gui_sucks.config import Settings
from mcp_jumpserver_gui_sucks.session_store import SessionStore


def test_expired_cookie_can_be_recovered_with_saved_password(
    monkeypatch: Any,
    tmp_path: Path,
    capsys: Any,
) -> None:
    class InteractiveInput(io.StringIO):
        def isatty(self) -> bool:
            return True

    monkeypatch.setattr(cli.sys, "stdin", InteractiveInput())
    state_file = tmp_path / "auth-state.json"
    auth_state = AuthState(
        base_url="https://jumpserver.example.com",
        metadata={"username": "alice"},
        access_key_id="key-id",
        access_key_secret="key-secret",
        cookies=[CookieState(name="jms_sessionid", value="expired-cookie")],
    )
    store = SessionStore(state_file)
    store.save(auth_state)
    settings = Settings(
        base_url="",
        org_id="",
        state_dir=tmp_path,
        state_file=state_file,
        log_level="INFO",
        verify_tls=True,
        request_timeout_seconds=20.0,
        terminal_idle_timeout_seconds=3600.0,
        terminal_reap_interval_seconds=30.0,
        max_terminal_sessions=8,
    )
    monkeypatch.setattr(Settings, "from_env", classmethod(lambda _cls: settings))
    monkeypatch.setattr(
        cli,
        "refresh_terminal_auth_payload",
        lambda **_kwargs: _raise_expired_session(),
    )
    monkeypatch.setattr(
        cli,
        "get_stored_password",
        lambda **kwargs: "saved-password" if kwargs["username"] == "alice" else None,
    )
    captured: dict[str, Any] = {}

    def recover_login(_settings: Settings, **kwargs: Any) -> CLILoginResult:
        captured.update(kwargs)
        return CLILoginResult(
            auth_state=AuthState(
                base_url=kwargs["base_url"],
                metadata={"username": kwargs["username"]},
                access_key_id="key-id",
                access_key_secret="key-secret",
                cookies=[CookieState(name="jms_sessionid", value="new-cookie")],
            ),
            state_file=str(state_file),
            username=kwargs["username"],
            auth_modes=["access_key", "cookie"],
            durable_auth=True,
            access_key_created=False,
            access_key_reused=True,
        )

    monkeypatch.setattr(cli, "run_cli_login", recover_login)
    args = Namespace(
        force=True,
        login_if_expired=True,
        credential_key="jms-work",
        username="",
    )

    assert cli.refresh_session_command(args) == 0
    assert captured["password"] == "saved-password"
    assert captured["username"] == "alice"
    assert captured["base_url"] == "https://jumpserver.example.com"
    assert store.load().cookies[0].value == "new-cookie"
    assert '"session_recovered": true' in capsys.readouterr().out


def _raise_expired_session() -> None:
    raise TerminalSessionRefreshRequiredError("expired")


def test_terminal_auth_automatically_relogs_with_credential_store(
    monkeypatch: Any,
    tmp_path: Path,
) -> None:
    state_file = tmp_path / "auth-state.json"
    old_state = AuthState(
        base_url="https://jumpserver.example.com",
        metadata={"username": "alice", "password_credential_key": "jms-work"},
        cookies=[CookieState(name="jms_sessionid", value="expired-cookie")],
    )
    store = SessionStore(state_file)
    store.save(old_state)
    settings = Settings(
        base_url="",
        org_id="",
        state_dir=tmp_path,
        state_file=state_file,
        log_level="INFO",
        verify_tls=True,
        request_timeout_seconds=20.0,
        terminal_idle_timeout_seconds=3600.0,
        terminal_reap_interval_seconds=30.0,
        max_terminal_sessions=8,
    )
    monkeypatch.setattr(service, "require_auth_state", lambda: (settings, store, old_state))
    refresh_calls = 0

    async def refresh(_settings: Settings, _state: AuthState, **_kwargs: Any) -> Any:
        nonlocal refresh_calls
        refresh_calls += 1
        if refresh_calls == 1:
            raise TerminalSessionRefreshRequiredError("expired")
        return TerminalCookieRefreshResult(
            auth_state=_state,
            refreshed=True,
            checked_at="now",
            cookie_session_authenticated=True,
            cookie_expires_in_seconds=3600.0,
            cookie_expires_at=None,
            reason="re-authenticated",
        )

    monkeypatch.setattr(service, "maybe_refresh_terminal_cookie_session", refresh)
    monkeypatch.setattr(service, "get_stored_password", lambda **_kwargs: "saved-password")

    new_state = AuthState(
        base_url="https://jumpserver.example.com",
        metadata={"username": "alice", "password_credential_key": "jms-work"},
        cookies=[CookieState(name="jms_sessionid", value="new-cookie")],
    )
    monkeypatch.setattr(
        service,
        "run_cli_login",
        lambda *_args, **_kwargs: CLILoginResult(
            auth_state=new_state,
            state_file=str(state_file),
            username="alice",
            auth_modes=["cookie"],
            durable_auth=False,
            access_key_created=False,
            access_key_reused=False,
        ),
    )

    _settings, _store, result_state, payload = asyncio.run(
        service.ensure_terminal_auth_state()
    )

    assert result_state is new_state
    assert payload["automatic_login"] is True
    assert refresh_calls == 2
    assert store.load().cookies[0].value == "new-cookie"
