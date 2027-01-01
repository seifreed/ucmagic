"""`ucmagic chat` commands."""

import argparse
import json
from typing import TYPE_CHECKING, Any

from ucmagic.cli.common import Subparsers, add_command, add_group
from ucmagic.errors import UCMagicError

if TYPE_CHECKING:
    from ucmagic.client import UCMagic


def _json_object(text: str | None, flag: str) -> dict[str, Any] | None:
    if text is None:
        return None
    try:
        value = json.loads(text)
    except ValueError as exc:
        raise UCMagicError(f"{flag} is not valid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise UCMagicError(f"{flag} must be a JSON object")
    return value


def _agents(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.chat.list_agents()


def _interfaces(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.chat.list_interfaces()


def _prompts(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.chat.list_prompts(agent=args.agent)


def _conversations(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.chat.list_conversations()


def _get(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.chat.get_conversation(args.conversation_id)


def _send(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.chat.send_message(
        args.message,
        conversation_id=args.conversation,
        llm=args.llm,
        model=args.model,
        agent=args.agent,
        prompt_name=args.prompt_name,
        prompt_args=_json_object(args.prompt_args, "--prompt-args"),
        session_id=args.session_id,
        elicitation_response=_json_object(
            args.elicitation_response, "--elicitation-response"
        ),
    )


def _rename(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.chat.rename_conversation(args.conversation_id, args.name)


def _close(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.chat.close_conversation(args.conversation_id, force=args.force)


def _register_send(commands: Subparsers) -> None:
    parser = add_command(commands, "send", _send, "send a chat message")
    parser.add_argument("message", help="message text")
    parser.add_argument(
        "--conversation", help="conversation id (default: start a new one)"
    )
    parser.add_argument("--llm", help="LLM interface (see `chat interfaces`)")
    parser.add_argument("--model", help="model name (see `chat interfaces`)")
    parser.add_argument("--agent", help="agent name (see `chat agents`)")
    parser.add_argument("--prompt-name", help="predefined prompt to use")
    parser.add_argument("--prompt-args", help="prompt arguments as a JSON object")
    parser.add_argument("--session-id", help="session id of an elicitation")
    parser.add_argument(
        "--elicitation-response", help="elicitation answer as a JSON object"
    )


def register(subparsers: Subparsers) -> None:
    """Register the `chat` command group."""
    group = add_group(subparsers, "chat", "AI chat agents and conversations")

    add_command(group, "agents", _agents, "list chat agents")
    add_command(group, "interfaces", _interfaces, "list LLM interfaces and models")

    parser = add_command(group, "prompts", _prompts, "list predefined prompts")
    parser.add_argument("--agent", help="only prompts of this agent")

    add_command(group, "conversations", _conversations, "list your conversations")

    parser = add_command(group, "get", _get, "get a conversation and its messages")
    parser.add_argument("conversation_id", help="conversation id")

    _register_send(group)

    parser = add_command(group, "rename", _rename, "rename a conversation")
    parser.add_argument("conversation_id", help="conversation id")
    parser.add_argument("name", help="new name")

    parser = add_command(group, "close", _close, "close a conversation")
    parser.add_argument("conversation_id", help="conversation id")
    parser.add_argument("--force", action="store_true", help="confirm the close")
