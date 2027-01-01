from pathlib import Path

import pytest

from ucmagic.config import (
    DEFAULT_BASE_URL,
    Settings,
    default_config_paths,
    load_settings,
    read_config_file,
)
from ucmagic.errors import ConfigError

JWT = "aaa.bbb.ccc"


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def load(
    tmp_path: Path,
    env: dict[str, str] | None = None,
    *,
    config_path: Path | None = None,
    overrides: dict[str, object | None] | None = None,
) -> Settings:
    return load_settings(
        env or {},
        cwd=tmp_path / "cwd",
        home=tmp_path,
        config_path=config_path,
        overrides=overrides,
    )


def test_defaults_are_anonymous(tmp_path: Path) -> None:
    settings = load(tmp_path)
    assert settings == Settings()
    assert settings.auth_headers() == {}
    assert settings.base_url == DEFAULT_BASE_URL


def test_env_token_jwt_uses_bearer(tmp_path: Path) -> None:
    settings = load(tmp_path, {"UCMAGIC": JWT})
    assert settings.resolved_scheme() == "bearer"
    assert settings.auth_headers() == {"Authorization": f"Bearer {JWT}"}


def test_env_token_non_jwt_uses_api_key(tmp_path: Path) -> None:
    settings = load(tmp_path, {"UCMAGIC": "plainkey"})
    assert settings.auth_headers() == {"X-API-KEY": "plainkey"}


@pytest.mark.parametrize("token", ["a.b", "a..c", ".b.c"])
def test_malformed_jwt_is_api_key(token: str) -> None:
    assert Settings(token=token).resolved_scheme() == "api_key"


def test_explicit_scheme_wins() -> None:
    assert Settings(token=JWT, auth_scheme="api_key").auth_headers() == {
        "X-API-KEY": JWT
    }
    assert Settings(token="k", auth_scheme="bearer").resolved_scheme() == "bearer"


def test_default_paths_honour_xdg(tmp_path: Path) -> None:
    paths = default_config_paths({"XDG_CONFIG_HOME": "/x"}, tmp_path, tmp_path)
    assert paths == [tmp_path / ".ucmagic.toml", Path("/x/ucmagic/config.toml")]
    home_paths = default_config_paths({}, tmp_path, tmp_path)
    assert home_paths[1] == tmp_path / ".config" / "ucmagic" / "config.toml"


def test_user_config_file(tmp_path: Path) -> None:
    write(
        tmp_path / ".config/ucmagic/config.toml",
        'token = "filekey"\nbase_url = "http://local/"\ntimeout = 5\n'
        'jucy_url = "https://sandbox"\nauth_scheme = "bearer"\n',
    )
    settings = load(tmp_path)
    assert settings == Settings(
        token="filekey",
        auth_scheme="bearer",
        base_url="http://local",
        jucy_url="https://sandbox",
        timeout=5.0,
    )


def test_local_file_before_user_file(tmp_path: Path) -> None:
    write(tmp_path / ".config/ucmagic/config.toml", 'token = "user"\n')
    write(tmp_path / "cwd/.ucmagic.toml", 'token = "local"\n')
    assert load(tmp_path).token == "local"


def test_env_overrides_file_and_overrides_win(tmp_path: Path) -> None:
    write(tmp_path / "cwd/.ucmagic.toml", 'token = "file"\nbase_url = "https://f"\n')
    env = {
        "UCMAGIC": "env",
        "UCMAGIC_URL": "https://e",
        "UCMAGIC_AUTH_SCHEME": "bearer",
    }
    settings = load(tmp_path, env, overrides={"token": "cli", "base_url": None})
    assert settings.token == "cli"
    assert settings.base_url == "https://e"
    assert settings.auth_scheme == "bearer"


def test_explicit_config_path_and_env_path(tmp_path: Path) -> None:
    conf = write(tmp_path / "custom.toml", 'token = "custom"\n')
    assert load(tmp_path, config_path=conf).token == "custom"
    assert load(tmp_path, {"UCMAGIC_CONFIG": str(conf)}).token == "custom"


def test_missing_explicit_config_path(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="not found"):
        load(tmp_path, config_path=tmp_path / "nope.toml")


def test_invalid_toml(tmp_path: Path) -> None:
    conf = write(tmp_path / "bad.toml", "token = \n")
    with pytest.raises(ConfigError, match="invalid TOML"):
        read_config_file(conf)


def test_unreadable_file(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="cannot read"):
        read_config_file(tmp_path)


def test_unknown_keys(tmp_path: Path) -> None:
    conf = write(tmp_path / "c.toml", 'tokn = "x"\n')
    with pytest.raises(ConfigError, match=r"unknown keys in .*: tokn"):
        read_config_file(conf)


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("token = 1\n", "token must be a string"),
        ('auth_scheme = "oauth"\n', "auth_scheme must be one of"),
        ('timeout = "x"\n', "timeout must be a number"),
        ("timeout = true\n", "timeout must be a number"),
        ("timeout = 0\n", "timeout must be positive"),
        ('base_url = "ftp://x"\n', "base_url must be an http"),
        ("jucy_url = 3\n", "jucy_url must be an http"),
    ],
)
def test_invalid_values(tmp_path: Path, content: str, message: str) -> None:
    conf = write(tmp_path / "c.toml", content)
    with pytest.raises(ConfigError, match=message):
        load(tmp_path, config_path=conf)


def test_timeout_from_env_and_override(tmp_path: Path) -> None:
    assert load(tmp_path, {"UCMAGIC_TIMEOUT": "180"}).timeout == 180.0
    settings = load(tmp_path, {"UCMAGIC_TIMEOUT": "180"}, overrides={"timeout": 5.0})
    assert settings.timeout == 5.0
    with pytest.raises(ConfigError, match="UCMAGIC_TIMEOUT must be a number"):
        load(tmp_path, {"UCMAGIC_TIMEOUT": "slow"})


def test_refresh_token_from_file_and_env(tmp_path: Path) -> None:
    conf = write(tmp_path / "c.toml", 'refresh_token = "file-r"\n')
    assert load(tmp_path, config_path=conf).refresh_token == "file-r"
    env = {"UCMAGIC_REFRESH_TOKEN": "env-r"}
    assert load(tmp_path, env, config_path=conf).refresh_token == "env-r"
    with pytest.raises(ConfigError, match="refresh_token must be a string"):
        load(tmp_path, config_path=write(tmp_path / "d.toml", "refresh_token = 1\n"))
