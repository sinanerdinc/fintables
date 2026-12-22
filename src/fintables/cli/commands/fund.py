import typer

from fintables.api.endpoints.funds import get_fund, get_fund_info
from fintables.cli.runtime import OutputFormat, emit, output_option, run
from fintables.i18n import t
from fintables.output.formatter import print_fund_summary


def fund_command(
    ticker: str = typer.Argument(..., help=t("cli.fund.ticker_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Fetches fund summary, asset allocation, and portfolio."""

    async def action(client) -> None:
        fund = await get_fund(client, ticker)
        fund_info = await get_fund_info(client, ticker)
        emit(output, {"fund": fund, "info": fund_info}, lambda: print_fund_summary(fund, fund_info))

    run(action)
