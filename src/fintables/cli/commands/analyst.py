import typer

from fintables.api.endpoints.analyst_ratings import get_analyst_ratings
from fintables.cli.completion import complete_ticker
from fintables.cli.runtime import OutputFormat, emit, output_option, run
from fintables.i18n import t
from fintables.output.formatter import print_analyst_ratings_table


def analyst_command(
    ticker: str = typer.Argument(..., help=t("cli.common.ticker_help"), autocompletion=complete_ticker),
    brokerage: str = typer.Option(None, "--brokerage", "-b", help=t("cli.analyst.brokerage_help")),
    model_portfolio: bool = typer.Option(False, "--model-portfolio", "-m", help=t("cli.analyst.model_portfolio_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Fetches analyst forecasts and target prices from brokerages."""

    async def action(client) -> None:
        ratings = await get_analyst_ratings(
            client,
            ticker,
            brokerage_id=brokerage,
            in_model_portfolio=True if model_portfolio else None,
        )
        emit(
            output,
            ratings,
            lambda: print_analyst_ratings_table(
                ratings,
                ticker=ticker.upper(),
                brokerage_filter=brokerage,
                model_portfolio_only=model_portfolio,
            ),
        )

    run(action)
