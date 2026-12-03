from __future__ import annotations

from urllib.parse import quote

import keyring
from keyring.errors import KeyringError

from .config import APP_NAME


def credential_account(*, base_url: str, username: str) -> str:
    """Build a stable account name without putting a password in process arguments."""
    return f"{quote(base_url.rstrip('/'), safe='')}|{quote(username.strip(), safe='')}"


def get_password(*, base_url: str, username: str, service: str = APP_NAME) -> str | None:
    try:
        return keyring.get_password(service, credential_account(base_url=base_url, username=username))
    except KeyringError as exc:
        raise RuntimeError(f"Could not read the Windows credential store: {exc}") from exc


def set_password(
    *,
    base_url: str,
    username: str,
    password: str,
    service: str = APP_NAME,
) -> None:
    try:
        keyring.set_password(
            service,
            credential_account(base_url=base_url, username=username),
            password,
        )
    except KeyringError as exc:
        raise RuntimeError(f"Could not write the Windows credential store: {exc}") from exc
