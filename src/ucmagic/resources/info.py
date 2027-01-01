"""Account information and reference data (reverse-engineered endpoints)."""

from typing import Any, Unpack

from ucmagic.params import QueryOptions
from ucmagic.resources.base import Resource


class InfoResource(Resource):
    """Account info, counts, labels, YARA presets and public subscriptions."""

    def account(self, **options: Unpack[QueryOptions]) -> Any:
        """Get the current account: username, permissions, api_key, jucy_ip."""
        return self._requester.request("GET", "/info/account/", query=options)

    def counts(self, *, user_id: str | None = None) -> Any:
        """Get resource counts of a user (or group ``alt_id``)."""
        return self._requester.request("GET", "/info/counts/", query={"id": user_id})

    def labels(self, **options: Unpack[QueryOptions]) -> Any:
        """List the labels known to the platform."""
        return self._requester.request("GET", "/labels/", query=options)

    def yara_configs(self, **options: Unpack[QueryOptions]) -> Any:
        """List the named presets for YARA generation ``config``."""
        return self._requester.request("GET", "/yara/configs", query=options)

    def public_subscriptions(self) -> Any:
        """List the publicly offered subscription products."""
        return self._requester.request(
            "GET", "/products/subscriptions/public/", service="root"
        )
