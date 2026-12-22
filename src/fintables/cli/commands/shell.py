import shlex

from rich.prompt import Prompt

from fintables import __version__
from fintables.cli.runtime import console
from fintables.i18n import t


def shell_command() -> None:
    """Starts an interactive Fintables REPL shell session."""
    # Imported lazily to avoid a circular import with cli.main
    from fintables.cli.main import app

    console.print(
        "[bold cyan]============================================================[/bold cyan]\n"
        f"🚀 [bold green]Fintables Interactive Shell[/bold green] [dim](v{__version__})[/dim]\n"
        f"{t('cli.shell.banner')}\n"
        "[bold cyan]============================================================[/bold cyan]\n"
    )

    while True:
        try:
            user_input = Prompt.ask("[bold green]fintables[/bold green]").strip()
        except (KeyboardInterrupt, EOFError):
            console.print(f"\n[dim]{t('cli.shell.bye')}[/dim]")
            break

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit", "q", ":q"):
            console.print(f"[bold cyan]{t('cli.shell.closed')}[/bold cyan]")
            break

        if user_input.lower() in ("clear", "cls"):
            console.clear()
            continue

        try:
            app(args=shlex.split(user_input), standalone_mode=False)
        except SystemExit:
            # Typer calls sys.exit after each command; keep the shell alive.
            pass
        except Exception as e:
            console.print(f"{t('error.prefix')} {e}")
