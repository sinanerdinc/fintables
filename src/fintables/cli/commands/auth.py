import typer

from fintables.api.client import FintablesClient
from fintables.cli.runtime import console, run
from fintables.config import settings
from fintables.i18n import t
from fintables.session import SessionStore

auth_app = typer.Typer(help=t("cli.cmd.auth"))


@auth_app.command("login", help=t("cli.auth.login_help"))
def auth_login(
    email: str = typer.Option(None, "--email", "-e", "--username", "-u", help=t("cli.auth.email_help")),
    password: str = typer.Option(None, "--password", "-p", help=t("cli.auth.password_help")),
) -> None:
    """Logs in and stores access/refresh tokens. Prompts for anything not configured."""
    login_id = email or settings.email_or_username or typer.prompt(t("cli.auth.email_prompt"))
    secret = password or settings.password or typer.prompt(t("cli.auth.password_prompt"), hide_input=True)

    async def action(client: FintablesClient) -> None:
        await client.login(login_id, secret)
        console.print(f"[bold green]{t('cli.auth.login_success')}[/bold green]")
        if settings.session_cache:
            console.print(t("cli.auth.session_file", path=settings.session_file), soft_wrap=True)

    run(action)


@auth_app.command("logout", help=t("cli.auth.logout_help"))
def auth_logout() -> None:
    """Removes every stored session token."""
    SessionStore(settings.session_file).clear()
    console.print(t("cli.auth.logged_out"))


@auth_app.command("status", help=t("cli.auth.status_help"))
def auth_status() -> None:
    """Shows which account has a stored session and the mobile identity sent to the API."""
    store = SessionStore(settings.session_file)
    active = store.active_login()
    if active and store.load(active):
        console.print(t("cli.auth.status_logged_in", login=active))
    else:
        console.print(t("cli.auth.status_logged_out"))
    console.print(t("cli.auth.session_file", path=settings.session_file), soft_wrap=True)
    console.print(t("cli.auth.client_identity", ua=settings.user_agent, impersonate=settings.impersonate), soft_wrap=True)
