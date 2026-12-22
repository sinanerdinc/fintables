from typing import Optional

import typer

from fintables.api.endpoints.post import get_post, list_posts
from fintables.cli.runtime import OutputFormat, emit, output_option, run
from fintables.i18n import t
from fintables.output.formatter import print_post_detail, print_post_list

post_app = typer.Typer(help=t("cli.cmd.post"))


@post_app.command("list", help=t("cli.post.list_help"))
def post_list(
    main_category: str = typer.Option("bist", "--category", "-c", help=t("cli.post.category_help")),
    filter_title: Optional[str] = typer.Option(None, "--filter", "-f", help=t("cli.video.filter_help")),
    page: Optional[int] = typer.Option(None, "--page", help=t("cli.post.page_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Lists research articles and company notes."""

    async def action(client) -> None:
        result = await list_posts(client, main_category=main_category, page=page)
        emit(output, result, lambda: print_post_list(result, category_filter=filter_title))

    run(action)


@post_app.command("read", help=t("cli.post.read_help"))
def post_read(
    slug: str = typer.Argument(..., help=t("cli.post.slug_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Reads article content (content + similar articles)."""

    async def action(client) -> None:
        detail = await get_post(client, slug)
        emit(output, detail, lambda: print_post_detail(detail))

    run(action)
