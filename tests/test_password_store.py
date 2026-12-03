from __future__ import annotations

from typing import Any

from mcp_jumpserver_gui_sucks import password_store


def test_credential_account_scopes_password_to_url_and_username() -> None:
    account = password_store.credential_account(
        base_url="https://jumpserver.example.com/",
        username=" alice ",
    )

    assert account == "https%3A%2F%2Fjumpserver.example.com|alice"


def test_password_store_uses_keyring(monkeypatch: Any) -> None:
    saved: list[tuple[str, str, str]] = []
    monkeypatch.setattr(
        password_store.keyring,
        "set_password",
        lambda service, account, password: saved.append((service, account, password)),
    )
    monkeypatch.setattr(
        password_store.keyring,
        "get_password",
        lambda _service, _account: "stored-password",
    )

    password_store.set_password(
        base_url="https://jumpserver.example.com",
        username="alice",
        password="stored-password",
    )

    assert saved == [
        (
            "mcp-jumpserver-gui-sucks",
            "https%3A%2F%2Fjumpserver.example.com|alice",
            "stored-password",
        )
    ]
    assert password_store.get_password(
        base_url="https://jumpserver.example.com",
        username="alice",
    ) == "stored-password"
