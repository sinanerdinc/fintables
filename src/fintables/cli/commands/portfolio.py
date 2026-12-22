import typer
from rich.box import ROUNDED
from rich.table import Table

from fintables.api.endpoints.portfolio import (
    add_transaction,
    create_portfolio,
    delete_portfolio,
    get_positions,
    list_portfolios,
    resolve_portfolio,
    update_portfolio,
)
from fintables.cli.runtime import OutputFormat, console, emit, output_option, run
from fintables.i18n import t

portfolio_app = typer.Typer(help=t("cli.cmd.portfolio"))


@portfolio_app.command("list", help=t("cli.portfolio.list_help"))
def portfolio_list(output: OutputFormat = output_option()) -> None:
    """Lists virtual portfolios."""

    async def action(client) -> None:
        page = await list_portfolios(client)
        emit(output, page, lambda: _print_portfolio_list(page))

    run(action)


@portfolio_app.command("create", help=t("cli.portfolio.create_help"))
def portfolio_create(
    title: str = typer.Argument(..., help=t("cli.portfolio.create_title_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Creates a new virtual portfolio."""

    async def action(client) -> None:
        portfolio = await create_portfolio(client, title)
        emit(output, portfolio, lambda: console.print(t("cli.portfolio.created", title=portfolio.title, id=portfolio.id)))

    run(action)


@portfolio_app.command("delete", help=t("cli.portfolio.delete_help"))
def portfolio_delete(
    portfolio: str = typer.Argument(..., help=t("cli.portfolio.name_or_uuid_help")),
    yes: bool = typer.Option(False, "--yes", "-y", help=t("cli.common.yes_help")),
) -> None:
    """Deletes a virtual portfolio."""

    async def action(client) -> None:
        target = await resolve_portfolio(client, portfolio)
        label = f"{target.title} ({target.id})"
        if not yes and not typer.confirm(t("cli.portfolio.delete_confirm", identifier=label), default=False):
            raise typer.Abort()
        await delete_portfolio(client, target.id)
        console.print(t("cli.portfolio.deleted", identifier=label))

    run(action)


@portfolio_app.command("rename", help=t("cli.portfolio.rename_help"))
def portfolio_rename(
    portfolio: str = typer.Argument(..., help=t("cli.portfolio.name_or_uuid_help")),
    new_title: str = typer.Argument(..., help=t("cli.portfolio.rename_title_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Renames a portfolio."""

    async def action(client) -> None:
        target = await resolve_portfolio(client, portfolio)
        updated = await update_portfolio(client, target.id, new_title)
        emit(
            output,
            updated,
            lambda: console.print(
                t("cli.portfolio.renamed", old_title=target.title, new_title=updated.title) + f" [dim]({target.id})[/dim]"
            ),
        )

    run(action)


@portfolio_app.command("show", help=t("cli.portfolio.show_help"))
def portfolio_show(
    portfolio: str = typer.Argument(..., help=t("cli.portfolio.name_or_uuid_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Shows positions in a portfolio."""

    async def action(client) -> None:
        target = await resolve_portfolio(client, portfolio)
        page = await get_positions(client, target.id)
        emit(output, page, lambda: _print_positions(page, target.title))

    run(action)


def _trade(side: str, portfolio: str, ticker: str, amount: float, price: float, date: str, output: OutputFormat) -> None:
    async def action(client) -> None:
        target = await resolve_portfolio(client, portfolio)
        tx = await add_transaction(client, target.id, ticker, side, amount, price, date)
        key = "cli.portfolio.buy_success" if side == "BUY" else "cli.portfolio.sell_success"
        emit(
            output,
            tx,
            lambda: console.print(
                t(key, portfolio=target.title, ticker=ticker.upper(), amount=f"{amount:,.0f}", price=price)
                + f" [dim]({date})[/dim]"
            ),
        )

    run(action)


@portfolio_app.command("buy", help=t("cli.portfolio.buy_help"))
def portfolio_buy(
    portfolio: str = typer.Argument(..., help=t("cli.portfolio.name_or_uuid_help")),
    ticker: str = typer.Argument(..., help=t("cli.portfolio.ticker_help")),
    amount: float = typer.Argument(..., help=t("cli.portfolio.amount_help")),
    price: float = typer.Argument(..., help=t("cli.portfolio.price_help")),
    date: str = typer.Option(..., "--date", "-d", help=t("cli.portfolio.date_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Adds a buy transaction to a portfolio."""
    _trade("BUY", portfolio, ticker, amount, price, date, output)


@portfolio_app.command("sell", help=t("cli.portfolio.sell_help"))
def portfolio_sell(
    portfolio: str = typer.Argument(..., help=t("cli.portfolio.name_or_uuid_help")),
    ticker: str = typer.Argument(..., help=t("cli.portfolio.ticker_help")),
    amount: float = typer.Argument(..., help=t("cli.portfolio.amount_help")),
    price: float = typer.Argument(..., help=t("cli.portfolio.sell_price_help")),
    date: str = typer.Option(..., "--date", "-d", help=t("cli.portfolio.date_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Adds a sell transaction to a portfolio."""
    _trade("SELL", portfolio, ticker, amount, price, date, output)


# ── internal printers ─────────────────────────────────────────────────────────

def _print_portfolio_list(page) -> None:
    if not page.results:
        console.print(f"[dim]{t('cli.portfolio.empty')}[/dim]")
        return
    table = Table(title=t("cli.portfolio.table_title"), box=ROUNDED)
    table.add_column(t("cli.portfolio.col_title"), style="bold cyan")
    table.add_column(t("cli.portfolio.col_id"), style="dim", no_wrap=True)
    for p in page.results:
        table.add_row(p.title, p.id)
    console.print(table)


def _print_positions(page, title: str) -> None:
    if not page.results:
        console.print(f"[dim]{t('cli.portfolio.positions_empty', title=title)}[/dim]")
        return

    table = Table(title=f"{t('cli.portfolio.pos_title', title=title)}", box=ROUNDED)
    table.add_column(t("cli.portfolio.col_stock"), style="bold cyan", no_wrap=True)
    table.add_column(t("cli.portfolio.col_quantity"), justify="right")
    table.add_column(t("cli.portfolio.col_avg_cost"), justify="right", style="dim")
    table.add_column(t("cli.portfolio.col_current_price"), justify="right", style="yellow")
    table.add_column(t("cli.portfolio.col_total_cost"), justify="right")
    table.add_column(t("cli.portfolio.col_total_value"), justify="right", style="bold yellow")
    table.add_column(t("cli.portfolio.col_gain_loss"), justify="right")
    table.add_column(t("cli.portfolio.col_gain_loss_pct"), justify="right")

    for pos in page.results:
        gain = pos.gain
        gain_pct = pos.gain_pct

        if gain is not None:
            color = "green" if gain >= 0 else "red"
            sign = "+" if gain >= 0 else ""
            gain_str = f"[{color}]{sign}{gain:,.2f}[/{color}]"
        else:
            gain_str = "[dim]--[/dim]"

        if gain_pct is not None:
            color = "green" if gain_pct >= 0 else "red"
            sign = "+" if gain_pct >= 0 else ""
            pct_str = f"[{color}]{sign}{gain_pct:.2f}%[/{color}]"
        else:
            pct_str = "[dim]--[/dim]"

        table.add_row(
            pos.code,
            f"{pos.amount:,.0f}" if pos.amount is not None else "--",
            f"{pos.avg_cost:,.4f}" if pos.avg_cost is not None else "--",
            f"{pos.current_price:,.4f}" if pos.current_price is not None else "--",
            f"{pos.total_cost:,.2f}" if pos.total_cost is not None else "--",
            f"{pos.total_value:,.2f}" if pos.total_value is not None else "--",
            gain_str,
            pct_str,
        )

    console.print(table)
