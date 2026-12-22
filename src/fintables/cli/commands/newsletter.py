from typing import Optional

import typer

from fintables.api.endpoints.newsletter import get_newsletter, list_newsletters
from fintables.cli.runtime import OutputFormat, emit, output_option, run
from fintables.i18n import t
from fintables.output.formatter import print_newsletter_detail, print_newsletter_list

newsletter_app = typer.Typer(help=t("cli.cmd.newsletter"))


@newsletter_app.command("list", help=t("cli.newsletter.list_help"))
def newsletter_list(
    main_category: str = typer.Option("bist", "--category", "-c", help=t("cli.newsletter.category_help")),
    filter_title: Optional[str] = typer.Option(None, "--filter", "-f", help=t("cli.video.filter_help")),
    page_size: int = typer.Option(100, "--page-size", help=t("cli.feed.page_size_help")),
    page: Optional[int] = typer.Option(None, "--page", help=t("cli.newsletter.page_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Lists newsletters."""

    async def action(client) -> None:
        result = await list_newsletters(client, main_category=main_category, page_size=page_size, page=page)
        emit(output, result, lambda: print_newsletter_list(result, category_filter=filter_title))

    run(action)


@newsletter_app.command("read", help=t("cli.newsletter.read_help"))
def newsletter_read(
    slug: str = typer.Argument(..., help=t("cli.newsletter.slug_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Reads newsletter content."""

    async def action(client) -> None:
        detail = await get_newsletter(client, slug)
        emit(output, detail, lambda: print_newsletter_detail(detail))

    run(action)
