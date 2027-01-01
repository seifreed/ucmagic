"""CLI tests for ``ucmagic auth``.

Secrets reach the CLI through stdin (``--*-stdin``) or :func:`getpass.getpass`;
only the terminal prompt of the standard library is replaced.
"""

import io
import json
import os
import stat
import tomllib
from pathlib import Path

import pytest

from tests.conftest import FakeApi, RunCli
from ucmagic.cli.auth import save_token
from ucmagic.errors import UCMagicError


def assert_mode(path: Path, mode: int) -> None:
    """POSIX permissions; Windows only has a read-only flag, so check writability."""
    if os.name == "posix":
        assert stat.S_IMODE(path.stat().st_mode) == mode
    else:
        assert path.stat().st_mode & stat.S_IWRITE


PUBLIC_FIELDS = {"refresh_expires_at": "2027-01-02T19:18:15+00:00"}
TOKENS = {"resource": {"refresh": "r.e.f", "access": "a.c.c", **PUBLIC_FIELDS}}


@pytest.fixture
def stdin(monkeypatch: pytest.MonkeyPatch) -> "StdinFeeder":
    return StdinFeeder(monkeypatch)


class StdinFeeder:
    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self._monkeypatch = monkeypatch

    def feed(self, text: str) -> None:
        self._monkeypatch.setattr("sys.stdin", io.StringIO(text))


@pytest.fixture
def prompts(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Answer getpass prompts with ``secret-N`` and record the prompts shown."""
    shown: list[str] = []

    def fake_getpass(prompt: str = "Password: ") -> str:
        shown.append(prompt)
        return f"secret-{len(shown)}"

    monkeypatch.setattr("getpass.getpass", fake_getpass)
    return shown


@pytest.fixture
def xdg(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    config_home = tmp_path / "xdg"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config_home))
    return config_home / "ucmagic" / "config.toml"


def test_login_prompts_for_password(
    cli: RunCli, fake_api: FakeApi, prompts: list[str]
) -> None:
    fake_api.queue(TOKENS)
    result = cli("auth", "login", "alice")
    assert result.code == 0
    assert json.loads(result.stdout) == TOKENS["resource"]
    assert prompts == ["Password: "]
    assert fake_api.last.url.path == "/auth/tokens/jwt/issue/"
    assert fake_api.last_json() == {"username": "alice", "password": "secret-1"}


def test_login_reads_password_from_stdin(
    cli: RunCli, fake_api: FakeApi, stdin: StdinFeeder
) -> None:
    stdin.feed("s3cret\r\n")
    assert cli("auth", "login", "alice", "--password-stdin").code == 0
    assert fake_api.last_json() == {"username": "alice", "password": "s3cret"}


def test_login_rejects_empty_password(
    cli: RunCli, fake_api: FakeApi, stdin: StdinFeeder
) -> None:
    stdin.feed("")
    result = cli("auth", "login", "alice", "--password-stdin")
    assert result.code == 1
    assert "empty value for password" in result.stderr
    assert fake_api.requests == []


def test_login_save_creates_private_config(
    cli: RunCli, fake_api: FakeApi, stdin: StdinFeeder, xdg: Path
) -> None:
    fake_api.queue(TOKENS)
    stdin.feed("s3cret\n")
    result = cli("auth", "login", "alice", "--password-stdin", "--save")
    assert result.code == 0
    assert json.loads(result.stdout) == {"saved_to": str(xdg), **PUBLIC_FIELDS}
    assert "a.c.c" not in result.stdout
    assert "r.e.f" not in result.stdout
    assert tomllib.loads(xdg.read_text(encoding="utf-8")) == {
        "token": "a.c.c",
        "refresh_token": "r.e.f",
    }
    assert_mode(xdg, 0o600)
    assert_mode(xdg.parent, 0o700)


def test_refresh_save_keeps_other_keys_of_given_config(
    cli: RunCli, fake_api: FakeApi, stdin: StdinFeeder, tmp_path: Path
) -> None:
    config = tmp_path / "custom.toml"
    config.write_text(
        'token = "old"\nrefresh_token = "r.e.f"\ntimeout = 5\n', encoding="utf-8"
    )
    config.chmod(0o644)
    fake_api.queue({"resource": {"access": "n.e.w"}})
    stdin.feed("r.e.f\n")
    result = cli(
        "--config", str(config), "auth", "refresh", "--refresh-stdin", "--save"
    )
    assert result.code == 0
    assert json.loads(result.stdout) == {"saved_to": str(config)}
    assert fake_api.last.url.path == "/auth/tokens/jwt/refresh/"
    assert fake_api.last_json() == {"refresh": "r.e.f"}
    assert tomllib.loads(config.read_text(encoding="utf-8")) == {
        "token": "n.e.w",
        "refresh_token": "r.e.f",
        "timeout": 5,
    }
    assert_mode(config, 0o600)


def test_refresh_from_config_saves_rotated_refresh_token(
    cli: RunCli, fake_api: FakeApi, tmp_path: Path
) -> None:
    config = tmp_path / "config.toml"
    config.write_text('token = "old"\nrefresh_token = "r.e.f"\n', encoding="utf-8")
    fake_api.queue({"resource": {"access": "n.e.w", "refresh": "n.e.w.r"}})
    result = cli("--config", str(config), "auth", "refresh", "--from-config", "--save")
    assert result.code == 0
    assert json.loads(result.stdout) == {"saved_to": str(config)}
    assert fake_api.last_json() == {"refresh": "r.e.f"}
    assert tomllib.loads(config.read_text(encoding="utf-8")) == {
        "token": "n.e.w",
        "refresh_token": "n.e.w.r",
    }


@pytest.mark.parametrize(
    "content", ['token = "old"\n', 'token = "old"\nrefresh_token = ""\n']
)
def test_refresh_from_config_without_stored_token_fails(
    cli: RunCli, fake_api: FakeApi, tmp_path: Path, content: str
) -> None:
    config = tmp_path / "config.toml"
    config.write_text(content, encoding="utf-8")
    result = cli("--config", str(config), "auth", "refresh", "--from-config")
    assert result.code == 1
    assert f"no refresh_token stored in {config}" in result.stderr
    assert fake_api.requests == []


def test_refresh_from_missing_user_config_fails(
    cli: RunCli, fake_api: FakeApi, xdg: Path
) -> None:
    result = cli("auth", "refresh", "--from-config")
    assert result.code == 1
    assert f"no refresh_token stored in {xdg}" in result.stderr
    assert fake_api.requests == []


def test_refresh_sources_are_exclusive(cli: RunCli, fake_api: FakeApi) -> None:
    with pytest.raises(SystemExit):
        cli("auth", "refresh", "--from-config", "--refresh-stdin")
    assert fake_api.requests == []


def test_group_login(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue(TOKENS)
    assert cli("auth", "group-login", "g1").code == 0
    assert fake_api.last.url.path == "/auth/groups/login/"
    assert fake_api.last_json() == {"id": "g1"}


def test_group_logout_save_without_access_token_fails(
    cli: RunCli, fake_api: FakeApi, xdg: Path
) -> None:
    fake_api.queue({"resource": {}})
    result = cli("auth", "group-logout", "--save")
    assert result.code == 1
    assert "no access token" in result.stderr
    assert not xdg.exists()


def test_group_logout_save_with_non_json_response_fails(
    cli: RunCli, fake_api: FakeApi, xdg: Path
) -> None:
    fake_api.queue(content=b"")
    result = cli("auth", "group-logout", "--save")
    assert result.code == 1
    assert "no access token" in result.stderr


def test_register_prompts_twice(
    cli: RunCli, fake_api: FakeApi, prompts: list[str]
) -> None:
    result = cli(
        "auth",
        "register",
        "a@example.com",
        "--first-name",
        "Ada",
        "--last-name",
        "Lovelace",
        "--name",
        "ada",
        "--public",
    )
    assert result.code == 0
    assert prompts == ["Password: ", "Confirm password: "]
    assert fake_api.last.url.path == "/auth/account/register/"
    assert fake_api.last_json() == {
        "email": "a@example.com",
        "password": "secret-1",
        "password2": "secret-2",
        "first_name": "Ada",
        "last_name": "Lovelace",
        "name": "ada",
        "is_public": True,
    }


def test_register_from_stdin_with_defaults(
    cli: RunCli, fake_api: FakeApi, stdin: StdinFeeder
) -> None:
    stdin.feed("pw\npw\n")
    assert cli("auth", "register", "a@example.com", "--password-stdin").code == 0
    assert fake_api.last_json() == {
        "email": "a@example.com",
        "password": "pw",
        "password2": "pw",
    }


@pytest.mark.parametrize(
    ("command", "path"),
    [
        ("resend-activation", "/auth/account/activate/"),
        ("reset-password", "/auth/password/reset/"),
    ],
)
def test_email_commands(
    cli: RunCli, fake_api: FakeApi, command: str, path: str
) -> None:
    assert cli("auth", command, "a@example.com").code == 0
    assert fake_api.last.url.path == path
    assert fake_api.last_json() == {"email": "a@example.com"}


def test_change_password(cli: RunCli, fake_api: FakeApi, stdin: StdinFeeder) -> None:
    stdin.feed("old\nnew\nnew\n")
    assert cli("auth", "change-password", "--password-stdin").code == 0
    assert fake_api.last.url.path == "/auth/password/change/"
    assert fake_api.last_json() == {
        "current_password": "old",
        "new_password": "new",
        "re_new_password": "new",
    }


def test_change_password_missing_confirmation(
    cli: RunCli, fake_api: FakeApi, stdin: StdinFeeder
) -> None:
    stdin.feed("old\nnew\n")
    result = cli("auth", "change-password", "--password-stdin")
    assert result.code == 1
    assert "empty value for confirm new password" in result.stderr
    assert fake_api.requests == []


def test_deactivate_account(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("auth", "deactivate-account", "--force").code == 0
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == "/auth/account/deactivate/"
    assert fake_api.last_query() == {"force": "true"}


def test_save_token_escapes_strings(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text('base_url = "https://x.example"\n', encoding="utf-8")
    save_token(path, 'we"ird\\tok\nen')
    assert tomllib.loads(path.read_text(encoding="utf-8")) == {
        "base_url": "https://x.example",
        "token": 'we"ird\\tok\nen',
    }


def test_save_token_stores_refresh_token(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    save_token(path, "tok", "ref")
    assert tomllib.loads(path.read_text(encoding="utf-8")) == {
        "token": "tok",
        "refresh_token": "ref",
    }


def test_save_token_rejects_unsupported_values(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text("timeout = true\n", encoding="utf-8")
    with pytest.raises(UCMagicError, match="cannot save config key 'timeout'"):
        save_token(path, "tok")


def test_save_token_reports_write_errors(tmp_path: Path) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("", encoding="utf-8")
    with pytest.raises(UCMagicError, match="cannot write config file"):
        save_token(blocker / "config.toml", "tok")
