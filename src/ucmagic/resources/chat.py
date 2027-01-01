"""Chat endpoints: AI agents and their conversations (host root, ``/chat``).

Reverse-engineered from the web app; these paths are not in the OpenAPI spec.
"""

import json
from collections.abc import Mapping
from typing import Any
from urllib.parse import quote

from ucmagic.errors import UCMagicError
from ucmagic.resources.base import Resource


class ChatError(UCMagicError):
    """The streamed answer carried an ``error`` event (the HTTP status was 200)."""


def _conversation_path(conversation_id: str) -> str:
    return f"/chat/conversations/{quote(conversation_id, safe='')}"


def _stream_error(answer: bytes) -> str | None:
    """Return the message of the first ``data: {"type": "error"}`` event."""
    for line in answer.decode("utf-8", errors="replace").splitlines():
        if not line.startswith("data: "):
            continue
        try:
            event = json.loads(line[len("data: ") :])
        except ValueError:
            continue
        if isinstance(event, dict) and event.get("type") == "error":
            return str(event.get("message", "chat request failed"))
    return None


class ChatResource(Resource):
    """Chat endpoints."""

    def list_agents(self) -> Any:
        """List the chat agents and whether they are available."""
        return self._requester.request("GET", "/chat/agents", service="root")

    def list_interfaces(self) -> Any:
        """List the LLM interfaces and models a message can use."""
        return self._requester.request("GET", "/chat/interfaces", service="root")

    def list_prompts(self, *, agent: str | None = None) -> Any:
        """List the predefined prompts, optionally those of one agent."""
        return self._requester.request(
            "GET", "/chat/prompts", query={"agent": agent}, service="root"
        )

    def list_conversations(self) -> Any:
        """List your conversations."""
        return self._requester.request("GET", "/chat/conversations", service="root")

    def get_conversation(self, conversation_id: str) -> Any:
        """Get a conversation with its messages."""
        return self._requester.request(
            "GET", _conversation_path(conversation_id), service="root"
        )

    def send_message(
        self,
        msg: str,
        *,
        conversation_id: str | None = None,
        llm: str | None = None,
        model: str | None = None,
        agent: str | None = None,
        prompt_name: str | None = None,
        prompt_args: Mapping[str, Any] | None = None,
        session_id: str | None = None,
        elicitation_response: Mapping[str, Any] | None = None,
    ) -> Any:
        """Send a message; without ``conversation_id`` a new conversation starts.

        The API streams the answer, which is returned whole once it ends
        (bytes unless it is JSON). An ``error`` event in the stream raises
        :class:`ChatError`. The id of a new conversation travels in the
        ``X-Request-Id`` response header, which is not exposed: use
        :meth:`list_conversations` to find it.
        """
        optional = {
            "llm": llm,
            "model": model,
            "agent": agent,
            "prompt_name": prompt_name,
            "prompt_args": prompt_args,
            "session_id": session_id,
            "elicitation_response": elicitation_response,
        }
        body = {
            "msg": msg,
            "conversation_id": conversation_id,
            **{key: value for key, value in optional.items() if value is not None},
        }
        answer = self._requester.request(
            "POST", "/chat/conversations/", json=body, service="root"
        )
        if isinstance(answer, bytes):
            error = _stream_error(answer)
            if error is not None:
                raise ChatError(f"chat: {error}")
        return answer

    def rename_conversation(self, conversation_id: str, name: str) -> Any:
        """Rename a conversation."""
        return self._requester.request(
            "PATCH",
            _conversation_path(conversation_id),
            query={"update_mask": "name"},
            form={"name": name},
            service="root",
        )

    def close_conversation(self, conversation_id: str, *, force: bool = False) -> Any:
        """Close a conversation; it stays viewable (the API requires ``force``)."""
        return self._requester.request(
            "DELETE",
            _conversation_path(conversation_id),
            query={"force": force or None},
            service="root",
        )
