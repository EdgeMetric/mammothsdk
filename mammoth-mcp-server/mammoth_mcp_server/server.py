"""The MCP server object every tool registers itself on, and who may call it.

The MCP SDK builds the whole HTTP side from what is given here: the MCP
endpoint, the metadata that names where to sign in, and the check that turns a
caller without a token away with a pointer to that metadata. This server is a
resource server alone: it has no sign-in of its own.
"""

from typing import Any

from mcp.server import MCPServer
from mcp.server.auth.settings import AuthSettings
from mcp_types import Tool
from pydantic import BaseModel, model_validator
from starlette.requests import Request
from starlette.responses import PlainTextResponse, Response

# Importing them binds their tools to `chat_apps` before the server takes it.
from . import connect_app, dataset_app, upload_app  # noqa: F401
from .call_limit import CallLimit
from .chat_apps import chat_apps
from .config import MCP_OAUTH_URL, MCP_RESOURCE_URL, MCP_UPLOAD_PATH, OPENAI_APPS_CHALLENGE
from .consts import MCP_INSTRUCTIONS, MCP_SERVER_NAME, OPENAI_CHALLENGE_PATH
from .pending_tools import is_pending
from .read_only import ReadOnly
from .server_card import SERVER_CARD_MCP_PATH, SERVER_CARD_PATH, serve_server_card
from .telemetry import Telemetry
from .tokens import token_verifier
from .upload_routes import upload


class _ServedTools(MCPServer):
    """An MCP server that does not offer a tool whose commands wait on a server release."""

    async def list_tools(self) -> list[Tool]:
        """The registered tools, less those the production server cannot serve yet."""
        return [tool for tool in await super().list_tools() if not is_pending(tool.name)]


mcp_server = _ServedTools(
    MCP_SERVER_NAME,
    instructions=MCP_INSTRUCTIONS,
    extensions=[chat_apps],
    # One JSON line per call, so the launch can be measured. It records which
    # tool ran and never what it ran on.
    # The limit runs before the record, so a refused write is recorded as one.
    middleware=[CallLimit(), Telemetry(), ReadOnly()],
    token_verifier=token_verifier,
    # The two URLs are validated from their text, which keeps a URL as it was
    # written. A client compares an issuer letter for letter.
    auth=AuthSettings.model_validate(
        {
            "issuer_url": MCP_OAUTH_URL,
            "resource_server_url": MCP_RESOURCE_URL,
            "required_scopes": [],
            # A token is taken only when Mammoth issued it for this server, so
            # one issued for another resource, or for none, is turned away.
            "validate_token_resource": True,
        }
    ),
)
# The page a browser opens with no token of its own, guarded by its single-use
# ticket.
mcp_server.custom_route(MCP_UPLOAD_PATH, methods=["GET", "POST"])(upload)
# What a client or a crawler reads before it connects: public, no token.
for card_path in (SERVER_CARD_PATH, SERVER_CARD_MCP_PATH):
    mcp_server.custom_route(card_path, methods=["GET", "OPTIONS"])(serve_server_card)


async def serve_openai_challenge(_: Request) -> Response:
    """Answer OpenAI's domain check with the bare token, or 404 while none is set.

    Returns:
        The token as plain text: OpenAI refuses JSON or anything around it.
    """
    if not OPENAI_APPS_CHALLENGE:
        return Response(status_code=404)
    return PlainTextResponse(OPENAI_APPS_CHALLENGE)


mcp_server.custom_route(OPENAI_CHALLENGE_PATH, methods=["GET"])(serve_openai_challenge)


class _OnlyNamedArguments(BaseModel):
    """Refuses an argument the tool does not name, and names the ones it does.

    The MCP SDK drops an unknown argument, so a model that guesses a parameter
    name would see its call succeed with the argument ignored.
    """

    @model_validator(mode="before")
    @classmethod
    def _refuse_unknown(cls, data: Any) -> Any:
        if isinstance(data, dict):
            accepted = [field.alias or name for name, field in cls.model_fields.items()]
            unknown = [name for name in data if name not in accepted]
            if unknown:
                raise ValueError(
                    f"unknown argument {', '.join(unknown)}; accepted: {', '.join(accepted)}"
                )
        return data


def _refuse_unknown_arguments() -> None:
    # The SDK has no option for this, so each registered tool's argument model
    # is given the check, and its schema says so to the client.
    for tool in mcp_server._tool_manager.list_tools():
        model = tool.fn_metadata.arg_model
        if not issubclass(model, _OnlyNamedArguments):
            tool.fn_metadata.arg_model = type(model.__name__, (_OnlyNamedArguments, model), {})
        tool.parameters["additionalProperties"] = False


def register_tools() -> None:
    """Import every tool module, which registers its tools on `mcp_server`.

    Imported here rather than at module scope: a tool module imports
    `mcp_server` from this module, so the server must exist first.
    """
    from . import tools  # noqa: F401

    _refuse_unknown_arguments()
