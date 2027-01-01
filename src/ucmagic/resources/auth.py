"""Authentication API endpoints (tokens, groups, account and password)."""

from typing import Any, Unpack

from ucmagic.params import QueryOptions
from ucmagic.resources.base import Resource


def _body(**values: str | bool | None) -> dict[str, str | bool]:
    return {key: value for key, value in values.items() if value is not None}


class AuthResource(Resource):
    """Endpoints of the auth service (``/auth``)."""

    def _post(
        self, path: str, body: dict[str, str | bool] | None, options: QueryOptions
    ) -> Any:
        return self._requester.request(
            "POST", path, query=options, json=body, service="auth"
        )

    def issue_jwt(
        self, username: str, password: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Create a JWT access/refresh token pair from user credentials."""
        body = _body(username=username, password=password)
        return self._post("/tokens/jwt/issue/", body, options)

    def refresh_jwt(self, refresh: str, **options: Unpack[QueryOptions]) -> Any:
        """Exchange a refresh token for a new access token."""
        return self._post("/tokens/jwt/refresh/", _body(refresh=refresh), options)

    def group_login(self, group_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Create a JWT token that acts on behalf of a group."""
        return self._post("/groups/login/", _body(id=group_id), options)

    def group_logout(self, **options: Unpack[QueryOptions]) -> Any:
        """Convert a group JWT token back into a user token."""
        return self._post("/groups/logout/", None, options)

    def register_account(
        self,
        email: str,
        password: str,
        password2: str,
        *,
        first_name: str | None = None,
        last_name: str | None = None,
        name: str | None = None,
        is_public: bool | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Create a new Unknown Cyber user account."""
        body = _body(
            email=email,
            password=password,
            password2=password2,
            first_name=first_name,
            last_name=last_name,
            name=name,
            is_public=is_public,
        )
        return self._post("/account/register/", body, options)

    def resend_activation_email(
        self, email: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Send a new account activation email."""
        return self._post("/account/activate/", _body(email=email), options)

    def reset_password(self, email: str, **options: Unpack[QueryOptions]) -> Any:
        """Request a password reset link."""
        return self._post("/password/reset/", _body(email=email), options)

    def change_password(
        self,
        current_password: str,
        new_password: str,
        re_new_password: str,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Change your password."""
        body = _body(
            current_password=current_password,
            new_password=new_password,
            re_new_password=re_new_password,
        )
        return self._post("/password/change/", body, options)

    def deactivate_account(self, **options: Unpack[QueryOptions]) -> Any:
        """Deactivate your account through the auth API (requires ``force=True``)."""
        return self._requester.request(
            "DELETE", "/account/deactivate/", query=options, service="auth"
        )
