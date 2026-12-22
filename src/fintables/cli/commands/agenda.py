from typing import Optional

import typer

from fintables.api.endpoints.agenda import get_agenda
from fintables.cli.runtime import OutputFormat, emit, fail, output_option, run
from fintables.i18n import t
from fintables.output.formatter import print_agenda_table

_TIME_CHOICES = ["today", "thisWeek", "nextWeek"]


def agenda_command(
    time: str = typer.Argument("today", help=t("cli.agenda.time_help")),
    type_filter: Optional[str] = typer.Option(None, "--type", "-t", help=t("cli.agenda.type_help")),
    output: OutputFormat = output_option(),
) -> None:
    """Fetches economic calendar and dividend agenda."""
    if time not in _TIME_CHOICES:
        fail(t("cli.agenda.invalid_time", time=time, options=", ".join(_TIME_CHOICES)))

    async def action(client) -> None:
        items = await get_agenda(client, time)  # type: ignore[arg-type]
        if type_filter:
            items = [i for i in items if (i.type or "").lower() == type_filter.lower()]
        emit(output, items, lambda: print_agenda_table(items, time))

    run(action)
