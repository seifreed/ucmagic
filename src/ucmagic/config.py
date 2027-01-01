"""Settings resolution from the ``UCMAGIC`` environment variable or a TOML file.

Precedence (highest first): explicit arguments, environment variables,
config file, built-in defaults.

Config file lookup order when no path is given:
``./.ucmagic.toml``, then ``$XDG_CONFIG_HOME/ucmagic/config.toml``
(``~/.config/ucmagic/config.toml`` when ``XDG_CONFIG_HOME`` is unset).

Example file::

    token = "eyJ..."            # JWT or group API key
    refresh_token = "eyJ..."    # optional: renews an expired JWT automatically
    auth_scheme = "auto"        # auto | bearer | api_key
    base_url = "https://api.unknowncyber.com"
    timeout = 60
"""

import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from ucmagic.errors import ConfigError

AuthScheme = Literal["auto", "bearer", "api_key"]

CREDENTIAL_ENV = "UCMAGIC"
BASE_URL_ENV = "UCMAGIC_URL"
JUCY_URL_ENV = "UCMAGIC_JUCY_URL"
AUTH_SCHEME_ENV = "UCMAGIC_AUTH_SCHEME"
TIMEOUT_ENV = "UCMAGIC_TIMEOUT"
REFRESH_ENV = "UCMAGIC_REFRESH_TOKEN"
CONFIG_ENV = "UCMAGIC_CONFIG"

DEFAULT_BASE_URL = "https://api.unknowncyber.com"
DEFAULT_JUCY_URL = "https://jucy.unknowncyber.com"
DEFAULT_TIMEOUT = 60.0
LOCAL_CONFIG_NAME = ".ucmagic.toml"

_AUTH_SCHEMES: tuple[AuthScheme, ...] = ("auto", "bearer", "api_key")
_KNOWN_KEYS = frozenset(
    {"token", "refresh_token", "auth_scheme", "base_url", "jucy_url", "timeout"}
)


@dataclass(frozen=True, slots=True)
class Settings:
    """Connection settings for the MAGIC API."""

    token: str | None = None
    refresh_token: str | None = None
    auth_scheme: AuthScheme = "auto"
    base_url: str = DEFAULT_BASE_URL
    jucy_url: str = DEFAULT_JUCY_URL
    timeout: float = DEFAULT_TIMEOUT

    def auth_headers(self) -> dict[str, str]:
        """HTTP headers that authenticate a request, empty when anonymous."""
        if not self.token:
            return {}
        if self.resolved_scheme() == "bearer":
            return {"Authorization": f"Bearer {self.token}"}
        return {"X-API-KEY": self.token}

    def resolved_scheme(self) -> Literal["bearer", "api_key"]:
        """The scheme in use; ``auto`` picks bearer for JWT-shaped tokens."""
        if self.auth_scheme != "auto":
            return self.auth_scheme
        return "bearer" if _looks_like_jwt(self.token or "") else "api_key"


def _looks_like_jwt(token: str) -> bool:
    parts = token.split(".")
    return len(parts) == 3 and all(parts)


def default_config_paths(env: Mapping[str, str], cwd: Path, home: Path) -> list[Path]:
    """Candidate config files, in lookup order."""
    xdg = env.get("XDG_CONFIG_HOME")
    config_home = Path(xdg) if xdg else home / ".config"
    return [cwd / LOCAL_CONFIG_NAME, config_home / "ucmagic" / "config.toml"]


def read_config_file(path: Path) -> dict[str, object]:
    """Parse and validate a TOML config file."""
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError(f"cannot read config file {path}: {exc}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"invalid TOML in {path}: {exc}") from exc
    unknown = sorted(set(data) - _KNOWN_KEYS)
    if unknown:
        raise ConfigError(f"unknown keys in {path}: {', '.join(unknown)}")
    return data


def load_settings(
    env: Mapping[str, str],
    *,
    cwd: Path,
    home: Path,
    config_path: Path | None = None,
    overrides: Mapping[str, object | None] | None = None,
) -> Settings:
    """Build :class:`Settings` from overrides, environment and config file."""
    explicit = config_path or (Path(env[CONFIG_ENV]) if env.get(CONFIG_ENV) else None)
    if explicit is not None and not explicit.is_file():
        raise ConfigError(f"config file not found: {explicit}")
    candidates = [explicit] if explicit else default_config_paths(env, cwd, home)
    found = next((path for path in candidates if path.is_file()), None)
    merged: dict[str, object] = read_config_file(found) if found else {}
    environment = {
        "token": env.get(CREDENTIAL_ENV),
        "base_url": env.get(BASE_URL_ENV),
        "jucy_url": env.get(JUCY_URL_ENV),
        "auth_scheme": env.get(AUTH_SCHEME_ENV),
        "timeout": _env_timeout(env.get(TIMEOUT_ENV)),
        "refresh_token": env.get(REFRESH_ENV),
    }
    for layer in (environment, overrides or {}):
        merged.update(
            {key: value for key, value in layer.items() if value not in (None, "")}
        )
    return _build(merged)


def _env_timeout(raw: str | None) -> float | None:
    if not raw:
        return None
    try:
        return float(raw)
    except ValueError as exc:
        raise ConfigError(f"{TIMEOUT_ENV} must be a number of seconds") from exc


def _build(values: Mapping[str, object]) -> Settings:
    token = _optional_str(values, "token")
    refresh_token = _optional_str(values, "refresh_token")
    scheme = values.get("auth_scheme", "auto")
    if scheme not in _AUTH_SCHEMES:
        raise ConfigError(f"auth_scheme must be one of {', '.join(_AUTH_SCHEMES)}")
    timeout = values.get("timeout", DEFAULT_TIMEOUT)
    if isinstance(timeout, bool) or not isinstance(timeout, int | float):
        raise ConfigError("timeout must be a number")
    if timeout <= 0:
        raise ConfigError("timeout must be positive")
    return Settings(
        token=token,
        refresh_token=refresh_token,
        auth_scheme=scheme,
        base_url=_url(values, "base_url", DEFAULT_BASE_URL),
        jucy_url=_url(values, "jucy_url", DEFAULT_JUCY_URL),
        timeout=float(timeout),
    )


def _optional_str(values: Mapping[str, object], key: str) -> str | None:
    value = values.get(key)
    if value is not None and not isinstance(value, str):
        raise ConfigError(f"{key} must be a string")
    return value


def _url(values: Mapping[str, object], key: str, default: str) -> str:
    value = values.get(key, default)
    if not isinstance(value, str) or not value.startswith(("https://", "http://")):
        raise ConfigError(f"{key} must be an http(s) URL")
    return value.rstrip("/")
