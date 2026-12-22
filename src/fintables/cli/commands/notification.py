import typer

from fintables.api.endpoints.notifications import (
    get_unread_status,
    list_notifications,
    mark_notifications_as_read,
)
from fintables.cli.runtime import OutputFormat, emit, output_option, run
from fintables.i18n import t
from fintables.output.formatter import (
    print_notification_action,
    print_notification_status,
    print_notifications_table,
)

notification_app = typer.Typer(help=t("cli.cmd.notification"))


@notification_app.command("list", help=t("cli.notification.list_help"))
def notification_list(
    page_size: int = typer.Option(100, "--page-size", "-p", help=t("cli.notification.page_size_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Lists notifications."""

    async def action(client) -> None:
        page = await list_notifications(client, page_size=page_size)
        emit(output, page, lambda: print_notifications_table(page))

    run(action)


@notification_app.command("unread", help=t("cli.notification.unread_help"))
def notification_unread(output: OutputFormat = output_option()) -> None:
    """Displays unread notification status and last read timestamp."""

    async def action(client) -> None:
        status = await get_unread_status(client)
        emit(output, status, lambda: print_notification_status(status))

    run(action)


@notification_app.command("status", help=t("cli.notification.status_help"))
def notification_status(output: OutputFormat = output_option()) -> None:
    """Alias for unread."""
    notification_unread(output=output)


@notification_app.command("mark-read", help=t("cli.notification.mark_read_help"))
def notification_mark_read(output: OutputFormat = output_option()) -> None:
    """Marks all notifications as read."""

    async def action(client) -> None:
        resp = await mark_notifications_as_read(client)
        emit(output, resp, lambda: print_notification_action(action="mark_read", status=resp.status))

    run(action)
