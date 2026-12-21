"""
MCP server for Context Studio.

Serves the same tools as the in-app chat, so an MCP client such as Claude Code
can do everything the chat can: the read-only tools, plus the proposal tools
(propose changes for a person to review, and follow them), which are served only
while the bearer token is enforced. Each taxonomy's vision statement is also
offered as a markdown resource, and each taxonomy as a JSON bundle resource
(too large for a tool result). The server runs over streamable HTTP, mounted at
/mcp on the running app, and only on a loopback host. Every request must carry
the configured bearer token.
"""

from __future__ import annotations

import hmac
import ipaddress
import json
import logging
import re
from contextlib import AsyncExitStack
from dataclasses import dataclass
from typing import Any, Iterable, Optional, Sequence
from urllib.parse import urlsplit

from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.lowlevel.helper_types import ReadResourceContents
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import AnyUrl
from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import Receive, Scope, Send

from adapters.chat.proposal_tools import SPLIT_REASONS_STEP
from adapters.interchange.sssom import SssomExporter
from adapters.mcp.links import EntityLinks
from config import ConfigurationManager
from domain.chat.ports import ChatTool
from domain.interchange.bundle import BundleError, BundleExporter
from domain.mapping.entities import Mapping
from domain.ontology.entities import Taxonomy
from domain.ontology.exceptions import EntityNotFoundError
from domain.ontology.services import OntologyService
from utils.async_executor import run_sync_in_executor

_logger = logging.getLogger(__name__)

SERVER_NAME = "context-studio"
VISION_URI = "contextstudio://taxonomies/{id}/vision"
BUNDLE_URI = "contextstudio://taxonomies/{id}/bundle"
# The same bundle over REST, on this server's host and port, for scripts.
BUNDLE_PATH = "/api/v1/interchange/bundles/{id}"
SSSOM_URI = "contextstudio://mappings/{id}/sssom"
# The same SSSOM file over REST.
SSSOM_PATH = "/api/v1/interchange/mappings/{id}/sssom"
_SSSOM_URI_PATTERN = re.compile(r"^contextstudio://mappings/(?P<id>[^/]+)/sssom$")
_TAXONOMY_URI_PATTERN = re.compile(
    r"^contextstudio://taxonomies/(?P<id>[^/]+)/(?P<kind>vision|bundle)$"
)

INSTRUCTIONS = (
    "Context Studio holds ontologies: taxonomies, their concept schemes, classes,"
    " relationship types (properties) and individuals, each with a curated"
    " definition. Start with list_taxonomies to see what exists, use"
    " search_entities to find anything by name or meaning, and get_entity for"
    " details. A taxonomy's description is its one-paragraph summary; its full"
    " vision statement (what it is for, what its classes and relationships model,"
    " how changes are judged) is in get_entity and in the taxonomy's vision"
    " resource. A taxonomy's full contents are its bundle resource (JSON), with the"
    " mappings it owns; scripts"
    f" can GET the same bundle over REST at {BUNDLE_PATH.format(id='{taxonomy_id}')}"
    " on this server's host and port. A mapping's term-level rules are its SSSOM"
    f" resource (TSV), at {SSSOM_PATH.format(id='{mapping_id}')} over REST."
    " A taxonomy may seat a panel of advocates, personas that each speak for one of"
    " its constituents (list_advocates); get_opinions shows what they think of a"
    " proposal's operations, stale ones marked. Opinions are advice to weigh when amending a proposal, not"
    " decisions: a person still decides each operation. Advocates and panels are"
    " set in the app."
    " Results include links to the pages in the app."
)
READ_ONLY_INSTRUCTIONS = " All tools are read-only."
PROPOSE_INSTRUCTIONS = (
    " You propose; a person reviews. Before proposing changes to a taxonomy, read"
    " its vision and judge every change against it, and look up each id you use."
    " propose_changes stores a proposal for review in Context Studio, where a"
    " person accepts or rejects each operation (the taxonomy's approval policy may"
    " apply some at once); nothing pending changes the workspace. If any operation"
    " is invalid nothing is stored: fix what the result lists and propose again."
    " Write a proposal's rationale in markdown; the review page renders it."
    " Follow proposals with get_proposal and list_proposals; share the review link."
    " get_proposal gives one line per operation on what the advocates think;"
    " ask_advocates asks them about a proposal (follow the run with get_run): weigh"
    " their opinions before amending it." + SPLIT_REASONS_STEP
)
CLAIM_INSTRUCTIONS = (
    " Record what people say about a taxonomy as claims, so it outlives the"
    " conversation. When a person states a problem or an intent about a taxonomy,"
    " call submit_claims with note_source reviewer, note_ref conversation:<client>:<date>"
    " (your client's name and today's date) and note_text the person's own words."
    " Your own observations are claims too: submit_claims with note_source agent and"
    " note_agent your client's name (they stay apart from people's)."
    " When a person judges a claim, including saying it works as designed, call"
    " judge_claim with their name as adjudicated_by. Call list_claims on the entity"
    " first (list_claims shows only the claims still needing attention; pass state"
    " all to see judged, resolved and superseded ones too), so a judgment lands on the"
    " existing claim and not a duplicate. A verdict"
    " is a judgment a person gave: never record your own observation as a person's"
    " verdict or as a reviewer's claim; judge_claim refuses without a name."
)


def build_mcp_server(
    tools: Sequence[ChatTool],
    ontology: OntologyService,
    links: EntityLinks,
    bundles: BundleExporter,
    write_tools: Sequence[ChatTool] = (),
    sssom: SssomExporter | None = None,
) -> Server:
    """
    Build the MCP server over the given tools.

    Args:
        tools: The chat's read-only tools; each is listed with its spec verbatim
        ontology: Ontology service, for the taxonomy vision resources
        links: Builds page links appended to tool results
        bundles: Exports the taxonomy bundle resources
        write_tools: Tools that propose changes, listed after the read-only
            ones; the instructions say the server is read-only without them
        sssom: Exports the mappings' SSSOM resources; without it there are none
    """
    tools = [*tools, *write_tools]
    instructions = INSTRUCTIONS + (PROPOSE_INSTRUCTIONS if write_tools else READ_ONLY_INSTRUCTIONS)
    if any(tool.spec.name == "judge_claim" for tool in write_tools):
        instructions += CLAIM_INSTRUCTIONS
    server: Server = Server(SERVER_NAME, instructions=instructions)
    by_name = {tool.spec.name: tool for tool in tools}

    @server.list_tools()
    async def list_tools() -> list[types.Tool]:
        return [
            types.Tool(
                name=tool.spec.name,
                description=tool.spec.description,
                inputSchema=dict(tool.spec.input_schema),
            )
            for tool in tools
        ]

    @server.call_tool()
    async def call_tool(name: str, arguments: dict[str, Any]) -> types.CallToolResult:
        tool = by_name.get(name)
        if tool is None:
            return _error_result(f"Unknown tool: {name}")
        unknown = _unknown_arguments(tool.spec.input_schema, arguments or {})
        if unknown:
            return _error_result(unknown)
        outcome = await tool.execute(arguments or {})
        text = outcome.content
        if not outcome.is_error:
            text += links.block(outcome.entities)
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=text)],
            isError=outcome.is_error,
        )

    @server.list_resources()
    async def list_resources() -> list[types.Resource]:
        taxonomies = await run_sync_in_executor(
            lambda: ontology.list_taxonomies(limit=None, sort_by="title")
        )
        mappings = await run_sync_in_executor(sssom.list_mappings) if sssom else []
        return (
            [_vision_resource(t) for t in taxonomies if t.vision]
            + [_bundle_resource(t) for t in taxonomies]
            + [_sssom_resource(m) for m in mappings]
        )

    @server.read_resource()
    async def read_resource(uri: AnyUrl) -> Iterable[ReadResourceContents]:
        sssom_match = _SSSOM_URI_PATTERN.match(str(uri))
        if sssom_match is not None:
            if sssom is None:
                raise ValueError(f"Unknown resource: {uri}")
            try:
                text = await run_sync_in_executor(sssom.export, sssom_match.group("id"))
            except BundleError as exc:
                raise ValueError(str(exc)) from None
            return [ReadResourceContents(content=text, mime_type="text/tab-separated-values")]
        taxonomy_id, kind = _parse_taxonomy_uri(str(uri))
        try:
            taxonomy = await run_sync_in_executor(ontology.get_taxonomy, taxonomy_id)
        except EntityNotFoundError:
            raise ValueError(f"No taxonomy with id {taxonomy_id!r}") from None
        if kind == "bundle":
            try:
                bundle = await run_sync_in_executor(bundles.export, taxonomy_id)
            except BundleError as exc:
                raise ValueError(str(exc)) from None
            text = json.dumps(bundle, indent=2, ensure_ascii=False) + "\n"
            return [ReadResourceContents(content=text, mime_type="application/json")]
        if not taxonomy.vision:
            raise ValueError(f"Taxonomy {taxonomy.title!r} has no vision statement")
        return [ReadResourceContents(content=taxonomy.vision, mime_type="text/markdown")]

    return server


def _unknown_arguments(schema: Any, arguments: dict[str, Any]) -> Optional[str]:
    """
    Name the arguments a tool doesn't take, or None when all are known.

    A misspelled argument would otherwise be dropped and its default used (for
    extract_source, `configuration_ref` for `configuration` runs the default
    model). A schema that allows extra properties accepts anything.
    """
    properties = schema.get("properties") if isinstance(schema, dict) else None
    if not isinstance(properties, dict) or schema.get("additionalProperties"):
        return None
    unknown = sorted(set(arguments) - set(properties))
    if not unknown:
        return None
    known = ", ".join(sorted(properties)) or "none"
    return f"Unknown argument(s): {', '.join(unknown)}. This tool takes: {known}"


def _error_result(message: str) -> types.CallToolResult:
    return types.CallToolResult(
        content=[types.TextContent(type="text", text=message)], isError=True
    )


def _vision_resource(taxonomy: Taxonomy) -> types.Resource:
    return types.Resource(
        uri=AnyUrl(VISION_URI.format(id=taxonomy.id)),
        name=f"{taxonomy.title} vision",
        description=taxonomy.description,
        mimeType="text/markdown",
    )


def _bundle_resource(taxonomy: Taxonomy) -> types.Resource:
    return types.Resource(
        uri=AnyUrl(BUNDLE_URI.format(id=taxonomy.id)),
        name=f"{taxonomy.title} bundle",
        description=(
            f"The {taxonomy.title} taxonomy as a Context Studio bundle; scripts can GET it"
            f" at {BUNDLE_PATH.format(id=taxonomy.id)}"
        ),
        mimeType="application/json",
    )


def _sssom_resource(mapping: Mapping) -> types.Resource:
    return types.Resource(
        uri=AnyUrl(SSSOM_URI.format(id=mapping.id)),
        name=f"{mapping.title} SSSOM",
        description=(
            f"The term-level rules of the {mapping.title} mapping as SSSOM TSV; scripts can GET"
            f" it at {SSSOM_PATH.format(id=mapping.id)}"
        ),
        mimeType="text/tab-separated-values",
    )


def _parse_taxonomy_uri(uri: str) -> tuple[str, str]:
    """Split a taxonomy resource URI into the taxonomy id and the resource kind."""
    match = _TAXONOMY_URI_PATTERN.match(uri)
    if match is None:
        raise ValueError(f"Unknown resource: {uri}")
    return match.group("id"), match.group("kind")


def is_loopback_host(host: str) -> bool:
    """Whether the server's bind address only accepts local connections."""
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


@dataclass(frozen=True)
class McpConnection:
    """
    What an MCP client needs to connect: the endpoint URL and the bearer token.

    ui_origins are the browser origins allowed to read it (the app's own UI);
    they are not part of the connection details handed out.
    """

    url: str
    auth_token: str
    ui_origins: frozenset[str] = frozenset()


def mcp_url(host: str, port: int) -> str:
    """The /mcp URL for a server bound to host and port."""
    if ":" in host:  # IPv6 literal
        host = f"[{host}]"
    return f"http://{host}:{port}/mcp"


def ui_base_url_on_port(
    ui_base_url: Optional[str], configured_port: int, bound_port: int
) -> Optional[str]:
    """
    ui_base_url with the bound port in place of server.port, when it names this
    server (a loopback host on server.port): the server was given another port
    because server.port was taken, and serves the UI itself. Any other URL
    (a dev UI on another port, a remote host) is returned as it is.
    """
    if not ui_base_url or bound_port == configured_port:
        return ui_base_url
    parts = urlsplit(ui_base_url)
    try:
        port = parts.port
    except ValueError:
        return ui_base_url
    if port != configured_port or not parts.hostname or not is_loopback_host(parts.hostname):
        return ui_base_url
    host = f"[{parts.hostname}]" if ":" in parts.hostname else parts.hostname
    return parts._replace(netloc=f"{host}:{bound_port}").geturl()


def loopback_security(ui_origins: Sequence[str] = ()) -> TransportSecuritySettings:
    """
    DNS-rebinding protection: accept only loopback Host headers, and Origin
    headers from loopback pages (plus any listed UI origins).
    """
    loopback = ("127.0.0.1", "localhost", "[::1]")
    return TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=[h for host in loopback for h in (host, f"{host}:*")],
        allowed_origins=[
            *(o for host in loopback for o in (f"http://{host}", f"http://{host}:*")),
            *ui_origins,
        ],
    )


def build_session_manager(server: Server, security: TransportSecuritySettings):
    """A stateless, JSON-response streamable HTTP session manager for the server."""
    return StreamableHTTPSessionManager(
        app=server, stateless=True, json_response=True, security_settings=security
    )


# The paths the endpoint answers at, each served directly, never with a redirect: /mcp, and
# /mcp/ with anything after it (the connectors gateway always forwards to <origin>/mcp/ and
# follows no redirect, #2248). The URL the server announces stays /mcp (mcp_url).
MCP_PATHS = ("/mcp", "/mcp/{rest:path}")


class McpEndpoint:
    """
    ASGI app for /mcp and /mcp/ (MCP_PATHS).

    It is mounted when the app module loads, but the session manager and the
    auth token only exist inside the lifespan, so requests are refused until
    they are attached. Every request, reads included, needs
    ``Authorization: Bearer <auth_token>``.
    """

    def __init__(self) -> None:
        self.session_manager: Optional[StreamableHTTPSessionManager] = None
        self.auth_token: Optional[str] = None

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if self.session_manager is None or not self.auth_token:
            response = JSONResponse(
                {"detail": "The MCP server is not running on this host."}, status_code=503
            )
            await response(scope, receive, send)
            return
        if not self._is_authorized(Headers(scope=scope)):
            response = JSONResponse(
                {"detail": "Missing or invalid MCP bearer token."},
                status_code=401,
                headers={"WWW-Authenticate": 'Bearer realm="context-studio"'},
            )
            await response(scope, receive, send)
            return
        await self.session_manager.handle_request(scope, receive, send)

    def _is_authorized(self, headers: Headers) -> bool:
        scheme, _, token = headers.get("authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not token:
            return False
        return hmac.compare_digest(token.strip().encode(), (self.auth_token or "").encode())


async def start_mcp_server(
    stack: AsyncExitStack,
    endpoint: McpEndpoint,
    state: Any,
    config_manager: ConfigurationManager,
    tools: Sequence[ChatTool],
    ontology: OntologyService,
    bundles: BundleExporter,
    write_tools: Sequence[ChatTool] = (),
    sssom: SssomExporter | None = None,
) -> McpConnection:
    """
    Start the MCP server for the app lifespan and attach it to /mcp.

    Makes sure an auth token exists (generating and saving one if config.json
    has none), builds the server, runs its session manager inside `stack`,
    arms the endpoint with the token, and stores the connection details on
    `state` (app.state) for the settings endpoint.

    The write tools are served only when there is a token to enforce; the
    endpoint refuses every request without one in any case.
    """
    settings = config_manager.get_settings()
    # The desktop entry binds another port when server.port is taken, and says so on state
    port = getattr(state, "bound_port", settings.server.port)
    auth_token = config_manager.ensure_mcp_auth_token()
    server = build_mcp_server(
        tools,
        ontology,
        EntityLinks(ui_base_url_on_port(settings.server.ui_base_url, settings.server.port, port)),
        bundles,
        write_tools=write_tools if auth_token else (),
        sssom=sssom,
    )
    session_manager = build_session_manager(server, loopback_security())
    await stack.enter_async_context(session_manager.run())
    endpoint.auth_token = auth_token
    endpoint.session_manager = session_manager
    connection = McpConnection(
        url=mcp_url(settings.server.host, port),
        auth_token=auth_token,
        ui_origins=settings.server.ui_origins(),
    )
    state.mcp_connection = connection
    return connection
