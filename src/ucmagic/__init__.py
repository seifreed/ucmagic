"""Python library and CLI for the Unknown Cyber MAGIC REST API."""

from ucmagic._version import __version__
from ucmagic.client import UCMagic
from ucmagic.config import Settings, load_settings
from ucmagic.errors import ApiError, ConfigError, UCMagicError

__all__ = [
    "ApiError",
    "ConfigError",
    "Settings",
    "UCMagic",
    "UCMagicError",
    "__version__",
    "load_settings",
]
