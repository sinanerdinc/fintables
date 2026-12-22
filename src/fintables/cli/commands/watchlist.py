import typer

from fintables.api.endpoints.watchlist import add_favorite, remove_favorite
from fintables.cli.completion import complete_ticker
from fintables.cli.runtime import OutputFormat, emit, output_option, run
from fintables.i18n import t
from fintables.output.formatter import print_watchlist

watchlist_app = typer.Typer(help=t("cli.cmd.watchlist"))


@watchlist_app.command("add", help=t("cli.watchlist.add_help"))
def watchlist_add(
    ticker: str = typer.Argument(..., help=t("cli.common.ticker_help"), autocompletion=complete_ticker),
    output: OutputFormat = output_option(),
) -> None:
    """Adds a stock to favorites."""

    async def action(client) -> None:
        res = await add_favorite(client, ticker)
        emit(output, res, lambda: print_watchlist(res, action="add", ticker=ticker.upper()))

    run(action)


@watchlist_app.command("remove", help=t("cli.watchlist.remove_help"))
def watchlist_remove(
    ticker: str = typer.Argument(..., help=t("cli.common.ticker_help"), autocompletion=complete_ticker),
    output: OutputFormat = output_option(),
) -> None:
    """Removes a stock from favorites."""

    async def action(client) -> None:
        res = await remove_favorite(client, ticker)
        emit(output, res, lambda: print_watchlist(res, action="remove", ticker=ticker.upper()))

    run(action)
