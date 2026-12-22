import typer

from fintables.api.endpoints.feed import get_feed, get_topic_feed
from fintables.cli.completion import complete_ticker
from fintables.cli.runtime import OutputFormat, emit, output_option, run
from fintables.i18n import t
from fintables.output.formatter import print_feed_table


def feed_command(
    ticker: str = typer.Argument(None, help=t("cli.feed.ticker_help"), autocompletion=complete_ticker),
    type: str = typer.Option(None, "--type", "-t", help=t("cli.feed.type_help")),
    importance: str = typer.Option(None, "--importance", "-i", help=t("cli.feed.importance_help")),
    page_size: int = typer.Option(30, "--page-size", help=t("cli.feed.page_size_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Fetches news feed (KAP disclosures, newsletters, analyses) for a stock or global feed."""

    async def action(client) -> None:
        if ticker:
            page = await get_feed(client, ticker, page_size=page_size)
        else:
            page = await get_topic_feed(client, page_size=page_size)
        emit(
            output,
            page,
            lambda: print_feed_table(
                page,
                ticker=ticker.upper() if ticker else None,
                type_filter=type,
                importance_filter=importance,
            ),
        )

    run(action)
