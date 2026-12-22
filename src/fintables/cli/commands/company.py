import typer

from fintables.api.endpoints.companies import get_company
from fintables.cli.completion import complete_ticker
from fintables.cli.runtime import OutputFormat, emit, output_option, run
from fintables.i18n import t
from fintables.output.formatter import print_company_table


def company_command(
    ticker: str = typer.Argument(..., help=t("cli.common.ticker_help"), autocompletion=complete_ticker),
    output: OutputFormat = output_option(),
) -> None:
    """Fetches company general profile and ratio types."""

    async def action(client) -> None:
        comp = await get_company(client, ticker)
        emit(output, comp, lambda: print_company_table(comp))

    run(action)
