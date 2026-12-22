import os
import pytest
from fintables import FintablesClient
from fintables.config import settings
from fintables.exceptions import APIError, EntitlementError

HAS_CREDENTIALS = bool(
    (os.getenv("FINTABLES_EMAIL") or os.getenv("FINTABLES_USERNAME") or settings.email_or_username)
    and (os.getenv("FINTABLES_PASSWORD") or settings.password)
)

pytestmark = pytest.mark.e2e

skip_if_no_credentials = pytest.mark.skipif(
    not HAS_CREDENTIALS,
    reason="FINTABLES_PASSWORD/EMAIL/USERNAME ortam değişkenleri tanımlı olmadığı için E2E testi atlandı.",
)
from fintables.api.auth import login, refresh_token
from fintables.api.endpoints import (
    # Agenda
    get_agenda,
    # Analyst Ratings
    get_analyst_ratings,
    # Company & Symbols
    get_company,
    get_sheets,
    get_symbol_summary,
    # Feed
    get_feed,
    get_topic_feed,
    # Funds
    get_fund,
    get_fund_info,
    # Newsletters
    get_newsletter,
    list_newsletters,
    # Notifications
    get_unread_status,
    list_notifications,
    # Memos
    create_memo,
    delete_memo,
    list_memos,
    update_memo,
    # Portfolios
    add_transaction,
    create_portfolio,
    delete_portfolio,
    get_positions,
    list_portfolios,
    resolve_portfolio,
    update_portfolio,
    # Posts
    get_post,
    list_posts,
    # Search
    search,
    # Videos
    get_video,
    list_videos,
    # Favorites
    add_favorite,
    remove_favorite,
)


@skip_if_no_credentials
@pytest.mark.asyncio
async def test_e2e_auth_flow():
    """Login + refresh against the real API."""
    async with FintablesClient() as client:
        access, refresh = await login(
            client._client,
            email=client.settings.email_or_username,
            password=client.settings.password,
        )
        assert access and refresh
        assert await refresh_token(client._client, refresh)


@skip_if_no_credentials
@pytest.mark.asyncio
async def test_e2e_public_and_read_endpoints():
    """Every read endpoint still parses the live API response (detects API drift)."""
    async with FintablesClient() as client:
        company = await get_company(client, "ASELS")
        assert company.code == "ASELS"

        summary = await get_symbol_summary(client, "ASELS")
        assert summary.data.multipliers is not None

        # Analyst ratings are a Pro/Evo feature; a plain account gets a clean EntitlementError.
        try:
            await get_analyst_ratings(client, "ASELS")
        except EntitlementError:
            pass

        assert (await search(client, "Aselsan")).results

        sheets = await get_sheets(client, "ASELS")
        assert sheets.balance.rows

        assert (await get_fund(client, "TLY")).code == "TLY"
        assert await get_fund_info(client, "TLY") is not None

        assert await get_feed(client, ticker="ASELS", page_size=5) is not None
        assert await get_topic_feed(client, page_size=5) is not None

        assert await get_agenda(client, "today") is not None
        assert await get_agenda(client, "thisWeek") is not None

        newsletters = await list_newsletters(client, main_category="bist", page_size=5)
        if newsletters.results:
            assert await get_newsletter(client, newsletters.results[0].slug) is not None

        posts = await list_posts(client, main_category="bist")
        if posts.results:
            assert await get_post(client, posts.results[0].slug) is not None

        videos = await list_videos(client, main_category="bist")
        if videos.results:
            assert await get_video(client, videos.results[0].slug) is not None

        assert await list_notifications(client, page_size=5) is not None
        assert await get_unread_status(client) is not None
        assert await list_memos(client) is not None
        assert await list_portfolios(client) is not None


@skip_if_no_credentials
@pytest.mark.asyncio
async def test_e2e_watchlist_lifecycle():
    """Add + remove a favorite.

    There is no "list favorites" endpoint, so the ticker can't be restored if it was already a
    favorite. Use a ticker you don't follow (FINTABLES_E2E_TICKER, default AVTUR).
    """
    ticker = os.getenv("FINTABLES_E2E_TICKER", "AVTUR")
    async with FintablesClient() as client:
        added = await add_favorite(client, ticker)
        assert ticker in added.watchlist.items
        removed = await remove_favorite(client, ticker)
        assert ticker not in removed.watchlist.items


@skip_if_no_credentials
@pytest.mark.asyncio
async def test_e2e_memo_lifecycle():
    """Create, update and delete a throw-away memo."""
    async with FintablesClient() as client:
        memo = await create_memo(client, "ASELS", "Pytest E2E Test Notu")
        try:
            updated = await update_memo(client, memo.id, "ASELS", "Pytest E2E Test Notu Güncellendi")
            assert updated.content.endswith("Güncellendi")
        finally:
            await delete_memo(client, memo.id)


@skip_if_no_credentials
@pytest.mark.asyncio
async def test_e2e_portfolio_lifecycle():
    """Works only on a portfolio it creates itself; never touches the user's existing portfolios."""
    async with FintablesClient() as client:
        try:
            created = await create_portfolio(client, "Pytest E2E Portföy")
        except APIError as e:
            pytest.skip(f"Cannot create a portfolio on this account (plan limit?): {e}")

        try:
            renamed = await update_portfolio(client, created.id, "Pytest E2E Portföy 2")
            assert renamed.title == "Pytest E2E Portföy 2"
            assert (await resolve_portfolio(client, "pytest e2e portföy 2")).id == created.id

            tx = await add_transaction(
                client=client,
                portfolio_id=created.id,
                code="ASELS",
                side="BUY",
                amount=100.0,
                price=65.5,
                date="2026-09-28",
            )
            assert tx.code == "ASELS"
            assert await get_positions(client, created.id) is not None
        finally:
            await delete_portfolio(client, created.id)
