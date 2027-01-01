"""Endpoints about users: your account, preferences, groups and usage.

Only ``me``, ``deactivate_account`` and the ``*_my_group*`` methods come from
the OpenAPI spec; the others were inferred from the web app.
"""

from collections.abc import Iterator, Mapping, Sequence
from typing import Any, Literal, Unpack
from urllib.parse import quote

from ucmagic.params import QueryOptions
from ucmagic.resources.base import Resource, iter_pages
from ucmagic.transport import FormValue

type Theme = Literal["dark", "light", "system"]
type NotificationChannel = Literal["app", "email", "sms"]


def _user_path(user_id: str) -> str:
    return f"/users/{quote(user_id, safe='')}/"


def _group_path(group_id: str) -> str:
    return f"/users/me/groups/{quote(group_id, safe='')}/"


def _flag(value: bool | None) -> str | None:
    return None if value is None else ("true" if value else "false")


def _form(
    fields: Mapping[str, str] | None, **known: str | None
) -> dict[str, FormValue]:
    form: dict[str, FormValue] = dict(fields or {})
    form.update({key: value for key, value in known.items() if value is not None})
    return form


class UsersResource(Resource):
    """``/users/`` endpoints."""

    def _patch(
        self, path: str, form: Mapping[str, FormValue], options: QueryOptions
    ) -> Any:
        if form:
            options.setdefault("update_mask", list(form))
        return self._requester.request("PATCH", path, query=options, form=form)

    def me(self, **options: Unpack[QueryOptions]) -> Any:
        """Retrieve your account information."""
        return self._requester.request("GET", "/users/me/", query=options)

    def update_account(
        self,
        *,
        name: str | None = None,
        public: bool | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Update your display name and/or profile visibility.

        The server names the visibility field ``is_public`` (verified live).
        """
        form = _form(None, name=name, is_public=_flag(public))
        return self._patch("/users/me/", form, options)

    def update_preferences(
        self,
        *,
        theme: Theme | None = None,
        twenty_four_hour_clock: bool | None = None,
        fields: Mapping[str, str] | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Update your preferences; ``fields`` carries any other preference key."""
        form = _form(
            fields,
            theme=theme,
            twenty_four_hour_clock=_flag(twenty_four_hour_clock),
        )
        return self._patch("/users/me/preferences/", form, options)

    def update_notification_preferences(
        self,
        notification_type: NotificationChannel,
        *,
        fields: Mapping[str, str],
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Update the notification flags of one channel.

        ``fields`` holds the flags (e.g. ``matches_found``); only they go in the
        default ``update_mask``, as the server rejects ``notification_type``
        there (verified live).
        """
        form = _form(fields)
        if form:
            options.setdefault("update_mask", list(form))
        form["notification_type"] = notification_type
        return self._requester.request(
            "PATCH", "/users/me/preferences/notifications/", query=options, form=form
        )

    def update_user_notifications(
        self,
        user_id: str,
        notifications: Sequence[str],
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Update a user's notifications; body shape inferred.

        Live, the server answers 400 "update_mask missing" even with a mask;
        prefer :meth:`update_notification` for your own notifications.
        """
        form: dict[str, FormValue] = {"notifications": list(notifications)}
        return self._patch(f"{_user_path(user_id)}notifications/", form, options)

    def list_notifications(self, **options: Unpack[QueryOptions]) -> Any:
        """List your notifications (checked live)."""
        return self._requester.request("GET", "/users/me/notifications/", query=options)

    def iter_notifications(self, **options: Unpack[QueryOptions]) -> Iterator[Any]:
        """Iterate over every notification, page by page."""
        return iter_pages(
            lambda page: self.list_notifications(**(options | {"page_count": page}))
        )

    def update_notification(
        self,
        notification_id: str,
        *,
        is_read: bool | None = None,
        toastify: bool | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Mark one of your notifications read/unread or toast/untoast it."""
        form: dict[str, FormValue] = {
            key: "true" if value else "false"
            for key, value in (("is_read", is_read), ("toastify", toastify))
            if value is not None
        }
        if not form:
            raise ValueError("nothing to update")
        path = f"/users/me/notifications/{quote(notification_id, safe='')}/"
        return self._patch(path, form, options)

    def get_user(self, user_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Retrieve a user (other users than yourself are likely admin-only)."""
        return self._requester.request("GET", _user_path(user_id), query=options)

    def get_user_usage(self, user_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Retrieve a user's usage statistics."""
        return self._requester.request(
            "GET", f"{_user_path(user_id)}usage/", query=options
        )

    def deactivate_account(self, **options: Unpack[QueryOptions]) -> Any:
        """Deactivate your account (requires ``force=True``)."""
        return self._requester.request("DELETE", "/users/me/", query=options)

    def list_my_groups(self, **options: Unpack[QueryOptions]) -> Any:
        """List the groups you belong to."""
        return self._requester.request("GET", "/users/me/groups/", query=options)

    def get_my_group(self, group_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Retrieve one of your groups."""
        return self._requester.request("GET", _group_path(group_id), query=options)

    def leave_my_group(self, group_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Leave a group (requires ``force=True``)."""
        return self._requester.request("DELETE", _group_path(group_id), query=options)
