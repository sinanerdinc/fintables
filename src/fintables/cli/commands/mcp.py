import typer

from fintables.cli.runtime import fail
from fintables.i18n import t

_TRANSPORTS = ("stdio", "sse", "http")


def mcp_command(
    transport: str = typer.Option("stdio", "--transport", "-t", help=t("cli.mcp.transport_help")),
    allow_write: bool = typer.Option(
        False, "--allow-write", envvar="FINTABLES_MCP_ALLOW_WRITE", help=t("cli.mcp.allow_write_help")
    ),
) -> None:
    """Starts the Model Context Protocol (MCP) server for AI assistants (Claude, Cursor, Antigravity)."""
    transport = transport.lower()
    if transport not in _TRANSPORTS:
        fail(t("error.unsupported_transport", transport=transport))

    from fintables.mcp.server import build_server

    build_server(allow_write=allow_write).run(transport=transport, show_banner=False)
