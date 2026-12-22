from typing import Optional

import typer

from fintables.api.endpoints.video import get_video, list_videos
from fintables.cli.runtime import OutputFormat, emit, output_option, run
from fintables.i18n import t
from fintables.output.formatter import print_video_detail, print_video_list

video_app = typer.Typer(help=t("cli.cmd.video"))


@video_app.command("list", help=t("cli.video.list_help"))
def video_list(
    main_category: str = typer.Option("bist", "--category", "-c", help=t("cli.newsletter.category_help")),
    type_: str = typer.Option("video", "--type", "-t", help=t("cli.video.type_help")),
    series: Optional[str] = typer.Option(None, "--series", "-s", help=t("cli.video.series_help")),
    filter_text: Optional[str] = typer.Option(None, "--filter", "-f", help=t("cli.video.filter_help")),
    page: Optional[int] = typer.Option(None, "--page", help=t("cli.video.page_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Lists videos."""

    async def action(client) -> None:
        result = await list_videos(client, type_=type_, main_category=main_category, page=page)
        emit(output, result, lambda: print_video_list(result, filter_query=filter_text, series_filter=series))

    run(action)


@video_app.command("show", help=t("cli.video.show_help"))
def video_show(
    slug: str = typer.Argument(..., help=t("cli.video.slug_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Shows video details, description, and YouTube link."""

    async def action(client) -> None:
        detail = await get_video(client, slug)
        emit(output, detail, lambda: print_video_detail(detail))

    run(action)
