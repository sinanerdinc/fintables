import typer

from fintables.api.endpoints.memo import create_memo, delete_memo, list_memos, update_memo
from fintables.cli.runtime import OutputFormat, emit, output_option, run
from fintables.exceptions import NotFoundError
from fintables.i18n import t
from fintables.output.formatter import print_memo_action, print_memos_table

memo_app = typer.Typer(help=t("cli.cmd.memo"))


@memo_app.command("list", help=t("cli.memo.list_help"))
def memo_list(
    ticker: str = typer.Option(None, "--ticker", "-t", help=t("cli.common.ticker_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Lists all saved memos."""

    async def action(client) -> None:
        memos = await list_memos(client)
        if ticker and output == OutputFormat.json:
            memos = [m for m in memos if m.code.upper() == ticker.upper()]
        emit(output, memos, lambda: print_memos_table(memos, ticker_filter=ticker))

    run(action)


@memo_app.command("add", help=t("cli.memo.add_help"))
def memo_add(
    ticker: str = typer.Argument(..., help=t("cli.common.ticker_help")),
    content: str = typer.Argument(..., help=t("cli.memo.content_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Adds a new memo to a stock."""

    async def action(client) -> None:
        memo = await create_memo(client, ticker, content)
        emit(output, memo, lambda: print_memo_action("add", memo.id, code=memo.code, content=memo.content))

    run(action)


@memo_app.command("update", help=t("cli.memo.update_help"))
def memo_update(
    memo_id: int = typer.Argument(..., help=t("cli.memo.id_help")),
    content: str = typer.Argument(..., help=t("cli.memo.content_help")),
    ticker: str = typer.Option("", "--code", "-c", help=t("cli.memo.code_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Updates an existing memo."""

    async def action(client) -> None:
        code = ticker
        if not code:
            # The API requires the symbol; keep the memo's current one.
            target = next((m for m in await list_memos(client) if m.id == memo_id), None)
            if target is None:
                raise NotFoundError(f"memo {memo_id}")
            code = target.code
        memo = await update_memo(client, memo_id, code, content)
        emit(output, memo, lambda: print_memo_action("update", memo.id, code=memo.code, content=memo.content))

    run(action)


@memo_app.command("delete", help=t("cli.memo.delete_help"))
def memo_delete(
    memo_id: int = typer.Argument(..., help=t("cli.memo.id_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Deletes a memo."""

    async def action(client) -> None:
        await delete_memo(client, memo_id)
        emit(output, {"deleted": True, "id": memo_id}, lambda: print_memo_action("delete", memo_id))

    run(action)
