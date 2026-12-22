"""Shared plumbing for CLI commands: client lifecycle, error reporting and output format."""

import asyncio
from collections.abc import Awaitable, Callable
from enum import Enum
from typing import Any

import typer
from rich.console import Console
from rich.markup import escape

from fintables.api.client import FintablesClient
from fintables.exceptions import FintablesError
from fintables.i18n import t

console = Console()


class OutputFormat(str, Enum):
    table = "table"
    json = "json"


def output_option() -> Any:
    return typer.Option(
        OutputFormat.table, "--output", "-o", help=t("cli.common.output_help"), case_sensitive=False
    )


def fail(message: str) -> None:
    """Prints an error and exits with code 1."""
    console.print(f"{t('error.prefix')} {escape(message)}")
    raise typer.Exit(code=1)


def run(action: Callable[[FintablesClient], Awaitable[None]]) -> None:
    """Runs ``action(client)`` in a fresh event loop and turns FintablesError into a clean CLI error."""

    async def _main() -> None:
        async with FintablesClient() as client:
            await action(client)

    try:
        asyncio.run(_main())
    except FintablesError as e:
        fail(str(e))


def emit(output: OutputFormat, data: Any, render: Callable[[], None]) -> None:
    """Prints ``data`` as JSON or calls the table renderer."""
    if output == OutputFormat.json:
        from fintables.output.formatter import print_json

        print_json(data)
    else:
        render()
