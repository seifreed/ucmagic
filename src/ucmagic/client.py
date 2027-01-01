"""High level entry point grouping every resource of the API."""

import os
from pathlib import Path
from types import TracebackType
from typing import Self

import httpx

from ucmagic.config import Settings, load_settings
from ucmagic.resources.ai import AiResource
from ucmagic.resources.auth import AuthResource
from ucmagic.resources.chat import ChatResource
from ucmagic.resources.files import FilesResource
from ucmagic.resources.genomics import GenomicsResource
from ucmagic.resources.groups import GroupsResource
from ucmagic.resources.info import InfoResource
from ucmagic.resources.jobs import JobsResource
from ucmagic.resources.jucy import JucyResource
from ucmagic.resources.procedures import ProceduresResource
from ucmagic.resources.projects import ProjectsResource
from ucmagic.resources.reports import ReportsResource
from ucmagic.resources.search import SearchResource
from ucmagic.resources.software import SoftwareResource
from ucmagic.resources.support import SupportResource
from ucmagic.resources.tags import TagsResource
from ucmagic.resources.users import UsersResource
from ucmagic.resources.v0 import V0Resource
from ucmagic.transport import HttpTransport


class UCMagic:
    """Client for the Unknown Cyber MAGIC API.

    >>> with UCMagic.from_env() as magic:  # doctest: +SKIP
    ...     magic.users.me()
    """

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.settings = settings or Settings()
        self._transport = HttpTransport(self.settings, http_client)
        self.ai = AiResource(self._transport)
        self.auth = AuthResource(self._transport)
        self.chat = ChatResource(self._transport)
        self.files = FilesResource(self._transport)
        self.genomics = GenomicsResource(self._transport)
        self.groups = GroupsResource(self._transport)
        self.info = InfoResource(self._transport)
        self.jobs = JobsResource(self._transport)
        self.jucy = JucyResource(self._transport)
        self.procedures = ProceduresResource(self._transport)
        self.projects = ProjectsResource(self._transport)
        self.reports = ReportsResource(self._transport)
        self.search = SearchResource(self._transport)
        self.software = SoftwareResource(self._transport)
        self.support = SupportResource(self._transport)
        self.tags = TagsResource(self._transport)
        self.users = UsersResource(self._transport)
        self.v0 = V0Resource(self._transport)

    @classmethod
    def from_env(cls, config_path: Path | None = None) -> Self:
        """Build a client from ``UCMAGIC`` and the config file."""
        settings = load_settings(
            os.environ, cwd=Path.cwd(), home=Path.home(), config_path=config_path
        )
        return cls(settings)

    def close(self) -> None:
        """Release network resources."""
        self._transport.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()
