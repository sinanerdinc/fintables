import typer

from fintables.api.endpoints.sheets import get_sheets
from fintables.api.endpoints.symbols import get_symbol_summary
from fintables.cli.completion import complete_ticker
from fintables.cli.runtime import OutputFormat, emit, fail, output_option, run
from fintables.i18n import t
from fintables.output.formatter import print_sheets_table, print_symbol_summary_table


def symbol_command(
    ticker: str = typer.Argument(..., help=t("cli.common.ticker_help"), autocompletion=complete_ticker),
    subcommand: str = typer.Argument("summary", help=t("cli.symbol.subcommand_help")),
    sheet: str = typer.Option("all", "--sheet", "-s", help=t("cli.symbol.sheet_help")),
    periods: int = typer.Option(5, "--periods", "-p", help=t("cli.symbol.periods_help")),
    quarterly: bool = typer.Option(False, "--quarterly", "-q", help=t("cli.symbol.quarterly_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Fetches symbol summary or complete financial statements (sheets)."""
    sub = subcommand.lower().strip()
    if sub not in ("summary", "sheets"):
        fail(t("error.unknown_subcommand", subcommand=subcommand, supported="summary, sheets"))

    async def action(client) -> None:
        if sub == "summary":
            res = await get_symbol_summary(client, ticker)
            emit(output, res, lambda: print_symbol_summary_table(res))
        else:
            sheets = await get_sheets(client, ticker)
            emit(
                output,
                sheets,
                lambda: print_sheets_table(
                    sheets, ticker=ticker.upper(), sheet_name=sheet, periods=periods, quarterly=quarterly
                ),
            )

    run(action)
