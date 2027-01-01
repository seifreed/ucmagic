"""Exceptions raised by ucmagic."""

from collections.abc import Mapping, Sequence
from typing import Any


class UCMagicError(Exception):
    """Base class for every error raised by this package."""


class ConfigError(UCMagicError):
    """The configuration (environment or config file) is missing or invalid."""


class ApiError(UCMagicError):
    """The API answered with an HTTP error status."""

    def __init__(
        self,
        status: int,
        message: str,
        errors: Sequence[Mapping[str, Any]] = (),
        request_id: str | None = None,
    ) -> None:
        self.status = status
        self.message = message
        self.errors = list(errors)
        self.request_id = request_id
        super().__init__(self._describe())

    def _describe(self) -> str:
        details = "; ".join(
            f"{error.get('code', 'ERROR')}: {error.get('message', '')}"
            for error in self.errors
        )
        text = f"HTTP {self.status}: {self.message}"
        return f"{text} ({details})" if details else text
