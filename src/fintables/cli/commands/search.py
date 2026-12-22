import typer

from fintables.api.endpoints.search import search
from fintables.cli.runtime import OutputFormat, emit, output_option, run
from fintables.i18n import t
from fintables.output.formatter import print_search_results


def search_command(
    query: str = typer.Argument(..., help=t("cli.search.query_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Searches stocks, futures, and warrants."""

    async def action(client) -> None:
        res = await search(client, query)
        emit(output, res, lambda: print_search_results(res, query))

    run(action)
