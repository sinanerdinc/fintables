"""MCP server exposing Fintables data to AI assistants.

Design rules:
- Outputs are compact (no logos/cover images, EditorJS turned into text, statements trimmed
  to the requested periods) so they don't flood the model's context.
- Read-only by default. Tools that modify the account are only registered with
  ``build_server(allow_write=True)`` (``fintables mcp --allow-write``) and carry MCP annotations
  (readOnlyHint / destructiveHint) so clients can ask for confirmation.
- One FintablesClient is shared by all tool calls (one login, shared HTTP cache).
- Fintables errors are returned to the model as ToolError with a human-readable message.
"""

import functools
from collections.abc import Awaitable, Callable
from typing import Any, Literal

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from pydantic import BaseModel

from fintables.api.client import FintablesClient
from fintables.api.endpoints import (
    add_favorite,
    add_transaction,
    create_memo,
    create_portfolio,
    delete_memo,
    delete_portfolio,
    get_agenda,
    get_analyst_ratings,
    get_company,
    get_feed,
    get_fund,
    get_fund_info,
    get_newsletter,
    get_positions,
    get_post,
    get_sheets,
    get_symbol_summary,
    get_topic_feed,
    get_unread_status,
    get_video,
    list_memos,
    list_newsletters,
    list_notifications,
    list_portfolios,
    list_posts,
    list_videos,
    mark_notifications_as_read,
    remove_favorite,
    resolve_portfolio,
    search,
    update_memo,
    update_portfolio,
)
from fintables.exceptions import FintablesError
from fintables.models.feed import ArticleItem, NewsItem, NewsletterItem, PostItem
from fintables.models.sheets import Sheet
from fintables.models.symbol import DataGroup, FinancialStatement
from fintables.output.text import editor_to_text, strip_html

INSTRUCTIONS = """\
Unofficial access to Fintables (Borsa Istanbul / BIST data, Turkish mutual funds, KAP disclosures,
research notes, newsletters). Tickers are BIST codes such as ASELS, THYAO, FROTO; fund codes are
TEFAS codes such as TLY, MAC. Use search_market when unsure about a code. Some data (analyst ratings,
some research) requires a paid Fintables membership; such tools return a clear error otherwise.
Content is mostly in Turkish. This is not investment advice.
"""

READ_ONLY = {"readOnlyHint": True, "openWorldHint": True}
WRITE = {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True}
IDEMPOTENT_WRITE = {**WRITE, "idempotentHint": True}
DESTRUCTIVE = {"readOnlyHint": False, "destructiveHint": True, "idempotentHint": True, "openWorldHint": True}

_DROP_KEYS = {"logo", "cover", "og", "avatar", "banner", "image", "image_url", "image_fallback_text", "embed_url"}

_client: FintablesClient | None = None


async def _get_client() -> FintablesClient:
    global _client
    if _client is None:
        _client = FintablesClient()
    return _client


def _clean(obj: Any) -> Any:
    """JSON-ready, without None values and image URLs."""
    if isinstance(obj, BaseModel):
        obj = obj.model_dump(mode="json", by_alias=True, exclude_none=True)
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items() if k not in _DROP_KEYS and v is not None}
    if isinstance(obj, list):
        return [_clean(v) for v in obj]
    return obj


def _tool(fn: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
    """Converts FintablesError into ToolError so the model sees a readable message."""

    @functools.wraps(fn)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return await fn(*args, **kwargs)
        except FintablesError as e:
            raise ToolError(str(e)) from e

    return wrapper


def _group(group: DataGroup | None) -> dict[str, Any] | None:
    return {item.title: item.value for item in group.data} if group else None


def _statement(stmt: FinancialStatement | None) -> dict[str, Any] | None:
    if stmt is None:
        return None
    return {"period": f"{stmt.period.year}/{stmt.period.month:02d}", "items": {i.title: i.value for i in stmt.data}}


def _sheet(sheet: Sheet, periods: int, quarterly: bool) -> dict[str, Any]:
    return {
        "periods": [f"{p.year}/{p.month:02d}" for p in sheet.periods[:periods]],
        "rows": [
            {"label": row.label, "level": row.level, "values": (row.quarter_values if quarterly else row.values)[:periods]}
            for row in sheet.rows
        ],
    }


def _feed_item(item: Any) -> dict[str, Any]:
    out: dict[str, Any] = {"type": item.type, "title": item.title, "date": item.date.isoformat(), "slug": item.slug}
    if isinstance(item, NewsItem):
        out.update(
            importance=item.importance,
            summary=strip_html(item.news.summary) or None,
            symbols=[s.code for s in item.news.symbols],
            kap_id=item.news.kap_id,
        )
    elif isinstance(item, PostItem):
        body = strip_html(item.post.body)
        out.update(importance=item.importance, body=body[:600] + ("…" if len(body) > 600 else ""), link=item.post.link)
    elif isinstance(item, ArticleItem):
        out.update(excerpt=strip_html(item.article.excerpt) or None)
    elif isinstance(item, NewsletterItem):
        out.update(category=item.newsletter.category.title if item.newsletter.category else None)
    return {k: v for k, v in out.items() if v not in (None, "", [])}


# ── read-only tools ───────────────────────────────────────────────────────────


@_tool
async def search_market(query: str) -> dict[str, Any]:
    """Searches stocks, futures, warrants and funds by code or name (e.g. "ASELS", "Ereğli", "altın fonu")."""
    res = await search(await _get_client(), query)
    return {
        "results": [
            {
                "group": g.title,
                "items": [{"code": h.document.code, "title": h.document.title, "type": h.document.type} for h in g.hits],
            }
            for g in res.results
            if g.hits
        ]
    }


@_tool
async def get_company_profile(ticker: str) -> dict[str, Any]:
    """Company profile: title, price, description, inflation accounting and participation-index status, next statement date.

    Args:
        ticker: BIST stock code (e.g. "ASELS", "THYAO").
    """
    c = await get_company(await _get_client(), ticker)
    return _clean(c.model_dump(exclude={"ratio_types", "sectors"}))


@_tool
async def get_stock_summary(ticker: str) -> dict[str, Any]:
    """Stock snapshot: valuation multiples (P/E, P/B, EV/EBITDA...), company details, latest income/balance highlights and price performance.

    Args:
        ticker: BIST stock code (e.g. "ASELS", "EREGL").
    """
    d = (await get_symbol_summary(await _get_client(), ticker)).data
    return _clean(
        {
            "sectors": [s.title for s in d.sectors],
            "inflation_affected": d.inflation_affected,
            "multipliers": _group(d.multipliers),
            "company_details": _group(d.company_details),
            "income_statement": _statement(d.income_statement),
            "balance_statement": _statement(d.balance_statement),
            "price_performance": d.yield_.data if d.yield_ else None,
        }
    )


@_tool
async def get_financial_statements(
    ticker: str,
    sheet: Literal["all", "balance", "income", "cashflow"] = "all",
    periods: int = 4,
    quarterly: bool = False,
) -> dict[str, Any]:
    """Financial statements (balance sheet, income statement, cash flow) for the most recent periods. Values are in TRY.

    Args:
        ticker: BIST stock code (e.g. "FROTO").
        sheet: Which statement to return; "all" returns the three of them.
        periods: Number of most recent periods (1-20, default 4).
        quarterly: True for stand-alone quarter values, False for cumulative (year-to-date) values.
    """
    periods = max(1, min(periods, 20))
    s = await get_sheets(await _get_client(), ticker)
    names = ["balance", "income", "cashflow"] if sheet == "all" else [sheet]
    return {
        "ticker": ticker.upper(),
        "mode": "quarterly" if quarterly else "cumulative",
        "statements": {name: _sheet(getattr(s, name), periods, quarterly) for name in names},
    }


@_tool
async def get_analyst_forecasts(ticker: str, model_portfolio_only: bool = False, limit: int = 20) -> dict[str, Any]:
    """Brokerage analyst ratings and price targets for a stock (requires a Fintables Pro/Evo membership).

    Args:
        ticker: BIST stock code (e.g. "TTRAK").
        model_portfolio_only: Only brokerages that hold the stock in their model portfolio.
        limit: Maximum number of most recent ratings (default 20).
    """
    res = await get_analyst_ratings(
        await _get_client(), ticker, in_model_portfolio=True if model_portfolio_only else None
    )
    ratings = sorted(res.results, key=lambda r: r.published_at, reverse=True)[: max(1, limit)]
    targets = [r.price_target for r in ratings if r.price_target]
    return {
        "ticker": ticker.upper(),
        "average_price_target": round(sum(targets) / len(targets), 2) if targets else None,
        "ratings": [
            _clean(
                {
                    "date": r.published_at.date().isoformat(),
                    "brokerage": r.brokerage.title,
                    "rating": r.type.value if hasattr(r.type, "value") else r.type,
                    "price_target": r.price_target,
                    "in_model_portfolio": r.in_model_portfolio,
                }
            )
            for r in ratings
        ],
    }


@_tool
async def get_news_feed(ticker: str | None = None, page_size: int = 10, cursor: str | None = None) -> dict[str, Any]:
    """Latest KAP disclosures, news, research notes and newsletters for a stock, or the general market feed.

    Args:
        ticker: BIST stock code; omit for the general (pro) market feed.
        page_size: Items to return (1-50, default 10).
        cursor: Value of "next_cursor" from a previous call to get older items.
    """
    client = await _get_client()
    page_size = max(1, min(page_size, 50))
    if ticker:
        page = await get_feed(client, ticker=ticker, page_size=page_size, cursor=cursor)
    else:
        page = await get_topic_feed(client, page_size=page_size, cursor=cursor)
    next_cursor = None
    if page.next and "cursor=" in page.next:
        from urllib.parse import parse_qs, urlparse

        next_cursor = parse_qs(urlparse(page.next).query).get("cursor", [None])[0]
    return {"items": [_feed_item(i) for i in page.results], "next_cursor": next_cursor}


@_tool
async def get_fund_details(fund_code: str) -> dict[str, Any]:
    """Mutual fund details: returns, risk score, fees, investor count, asset allocation and top holdings.

    Args:
        fund_code: TEFAS fund code (e.g. "TLY", "MAC", "ADE"). Note: the parameter is 'fund_code', not 'ticker'.
    """
    client = await _get_client()
    fund = await get_fund(client, fund_code)
    info = await get_fund_info(client, fund_code)
    holdings = None
    if info.latest_portfolio:
        top = sorted(info.latest_portfolio.items, key=lambda i: i.weight, reverse=True)[:15]
        holdings = {"date": info.latest_portfolio.date, "top": [{"code": i.code, "weight": i.weight} for i in top]}
    return _clean(
        {
            "fund": fund.model_dump(exclude={"feed_companies"}),
            "info": info.model_dump(by_alias=True, exclude={"bars", "latest_portfolio", "prev_portfolio"}),
            "top_holdings": holdings,
        }
    )


@_tool
async def get_economic_agenda(
    time_range: Literal["today", "thisWeek", "nextWeek"] = "today",
    event_type: Literal["dividend", "macro"] | None = None,
) -> list[dict[str, Any]]:
    """Economic calendar: macro data releases and dividend payments.

    Args:
        time_range: 'today', 'thisWeek' or 'nextWeek'.
        event_type: Optional filter, 'dividend' or 'macro'.
    """
    items = await get_agenda(await _get_client(), time=time_range)
    if event_type:
        items = [i for i in items if (i.type or "").lower() == event_type]
    return [
        _clean(
            {
                "day": i.day.isoformat(),
                "time": i.time,
                "type": i.type,
                "title": i.title,
                "country": i.image_fallback_text,
                "data": {d.label: d.value for d in i.data},
            }
        )
        for i in items
    ]


@_tool
async def get_user_memos(ticker: str | None = None) -> list[dict[str, Any]]:
    """The user's personal notes attached to stocks (requires login).

    Args:
        ticker: Optional BIST code to filter by.
    """
    memos = await list_memos(await _get_client())
    if ticker:
        memos = [m for m in memos if m.code.upper() == ticker.strip().upper()]
    return [_clean(m) for m in memos]


@_tool
async def get_user_portfolios() -> list[dict[str, Any]]:
    """The user's virtual portfolios (id and title) (requires login)."""
    page = await list_portfolios(await _get_client())
    return [_clean(p) for p in page.results]


@_tool
async def get_portfolio_positions(portfolio: str) -> dict[str, Any]:
    """Positions of a virtual portfolio with quantity, average cost, current price and gain/loss (requires login).

    Args:
        portfolio: Portfolio title (case-insensitive) or UUID.
    """
    client = await _get_client()
    target = await resolve_portfolio(client, portfolio)
    page = await get_positions(client, target.id)
    return {"portfolio": {"id": target.id, "title": target.title}, "positions": [_clean(p) for p in page.results]}


@_tool
async def get_newsletters(main_category: str = "bist", page: int = 1) -> dict[str, Any]:
    """Lists Fintables newsletters (title, slug, category, date). Read one with read_newsletter.

    Args:
        main_category: Category code (default 'bist').
        page: Page number (default 1).
    """
    res = await list_newsletters(await _get_client(), main_category=main_category, page_size=20, page=page)
    return {
        "count": res.count,
        "items": [
            _clean(
                {
                    "slug": n.slug,
                    "title": n.title,
                    "category": n.category.title if n.category else None,
                    "published_at": n.published_at.isoformat() if n.published_at else None,
                }
            )
            for n in res.results
        ],
    }


@_tool
async def read_newsletter(slug: str) -> dict[str, Any]:
    """Full text of a newsletter.

    Args:
        slug: Newsletter slug from get_newsletters (e.g. "haftalik-bist-bulteni-35").
    """
    d = await get_newsletter(await _get_client(), slug=slug)
    return _clean(
        {
            "title": d.title,
            "author": d.author.name if d.author else None,
            "published_at": d.published_at.isoformat() if d.published_at else None,
            "category": d.category.title if d.category else None,
            "text": editor_to_text(d.content),
        }
    )


@_tool
async def get_research_posts(main_category: str = "bist", page: int = 1) -> dict[str, Any]:
    """Lists research articles and company notes (title, slug, excerpt). Read one with read_research_post.

    Args:
        main_category: Category code (default 'bist').
        page: Page number (default 1).
    """
    res = await list_posts(await _get_client(), main_category=main_category, page=page)
    return {
        "count": res.count,
        "items": [
            _clean(
                {
                    "slug": p.slug,
                    "title": p.title,
                    "category": p.category.title if p.category else None,
                    "excerpt": strip_html(p.excerpt) or None,
                    "created_at": p.created_at.isoformat() if p.created_at else None,
                }
            )
            for p in res.results
        ],
    }


@_tool
async def read_research_post(slug: str) -> dict[str, Any]:
    """Full text of a research article / company note, plus related articles.

    Args:
        slug: Post slug from get_research_posts (e.g. "asels-3c24-degerlendirmesi").
    """
    d = await get_post(await _get_client(), slug=slug)
    return _clean(
        {
            "title": d.title,
            "author": d.author.name if d.author else None,
            "category": d.category.title if d.category else None,
            "created_at": d.created_at.isoformat() if d.created_at else None,
            "pdf": d.pdf_attachment,
            "text": editor_to_text(d.content),
            "similar": [{"slug": s.slug, "title": s.title} for s in d.similars],
        }
    )


@_tool
async def get_videos(main_category: str = "bist", page: int = 1) -> dict[str, Any]:
    """Lists Fintables videos (weekly shows, IPO analyses...) with YouTube links.

    Args:
        main_category: Category code (default 'bist').
        page: Page number (default 1).
    """
    res = await list_videos(await _get_client(), main_category=main_category, page=page)
    return {
        "count": res.count,
        "items": [
            _clean(
                {
                    "slug": v.slug,
                    "title": v.title,
                    "series": v.series.title if v.series else None,
                    "published_at": v.published_at.isoformat() if v.published_at else None,
                    "youtube_url": v.youtube_url,
                }
            )
            for v in res.results
        ],
    }


@_tool
async def get_video_details(slug: str) -> dict[str, Any]:
    """Description and YouTube link of a video.

    Args:
        slug: Video slug from get_videos.
    """
    v = await get_video(await _get_client(), slug=slug)
    return _clean({**v.model_dump(mode="json"), "description": strip_html(v.description)})


@_tool
async def get_user_notifications(page_size: int = 20) -> dict[str, Any]:
    """The user's notifications and whether there are unread ones (requires login).

    Args:
        page_size: Number of notifications (1-100, default 20).
    """
    client = await _get_client()
    res = await list_notifications(client, page_size=max(1, min(page_size, 100)))
    unread = await get_unread_status(client)
    return {
        "has_unread": unread.has_unread,
        "last_read_at": unread.read_at.isoformat() if unread.read_at else None,
        "notifications": [
            {"date": n.created_at.isoformat(), "message": strip_html(n.message), "url": n.web_url} for n in res.results
        ],
    }


# ── write tools (registered only with allow_write) ────────────────────────────


@_tool
async def add_stock_to_favorites(ticker: str) -> dict[str, Any]:
    """Adds a stock to the user's favorites watchlist.

    Args:
        ticker: BIST stock code.
    """
    return _clean(await add_favorite(await _get_client(), ticker))


@_tool
async def remove_stock_from_favorites(ticker: str) -> dict[str, Any]:
    """Removes a stock from the user's favorites watchlist.

    Args:
        ticker: BIST stock code.
    """
    return _clean(await remove_favorite(await _get_client(), ticker))


@_tool
async def save_user_memo(ticker: str, content: str) -> dict[str, Any]:
    """Creates a personal note attached to a stock.

    Args:
        ticker: BIST stock code the note belongs to.
        content: Note text.
    """
    return _clean(await create_memo(await _get_client(), code=ticker, content=content))


@_tool
async def update_user_memo(memo_id: int, ticker: str, content: str) -> dict[str, Any]:
    """Replaces the text of an existing note.

    Args:
        memo_id: Note id from get_user_memos.
        ticker: BIST stock code the note belongs to.
        content: New note text.
    """
    return _clean(await update_memo(await _get_client(), memo_id=memo_id, code=ticker, content=content))


@_tool
async def delete_user_memo(memo_id: int) -> dict[str, Any]:
    """Permanently deletes a note.

    Args:
        memo_id: Note id from get_user_memos.
    """
    await delete_memo(await _get_client(), memo_id=memo_id)
    return {"deleted": True, "memo_id": memo_id}


@_tool
async def create_new_portfolio(title: str) -> dict[str, Any]:
    """Creates a new, empty virtual portfolio.

    Args:
        title: Portfolio title (e.g. "Uzun Vade").
    """
    return _clean(await create_portfolio(await _get_client(), title=title))


@_tool
async def update_portfolio_name(portfolio: str, new_title: str) -> dict[str, Any]:
    """Renames a virtual portfolio.

    Args:
        portfolio: Current title (case-insensitive) or UUID.
        new_title: New title.
    """
    client = await _get_client()
    target = await resolve_portfolio(client, portfolio)
    return _clean(await update_portfolio(client, portfolio_id=target.id, new_title=new_title))


@_tool
async def delete_user_portfolio(portfolio: str) -> dict[str, Any]:
    """Permanently deletes a virtual portfolio and all of its transactions.

    Args:
        portfolio: Title (case-insensitive) or UUID.
    """
    client = await _get_client()
    target = await resolve_portfolio(client, portfolio)
    await delete_portfolio(client, portfolio_id=target.id)
    return {"deleted": True, "portfolio": {"id": target.id, "title": target.title}}


@_tool
async def add_portfolio_transaction(
    portfolio: str,
    ticker: str,
    side: Literal["BUY", "SELL"],
    amount: float,
    price: float,
    date: str,
) -> dict[str, Any]:
    """Records a buy or sell transaction in a virtual portfolio.

    Args:
        portfolio: Portfolio title (case-insensitive) or UUID.
        ticker: BIST stock code.
        side: 'BUY' or 'SELL'.
        amount: Number of shares.
        price: Price per share in TRY.
        date: Execution date, YYYY-MM-DD.
    """
    client = await _get_client()
    target = await resolve_portfolio(client, portfolio)
    tx = await add_transaction(
        client=client, portfolio_id=target.id, code=ticker, side=side, amount=amount, price=price, date=date
    )
    return _clean(tx)


@_tool
async def mark_all_notifications_read() -> dict[str, Any]:
    """Marks all of the user's notifications as read."""
    return _clean(await mark_notifications_as_read(await _get_client()))


READ_TOOLS = [
    search_market,
    get_company_profile,
    get_stock_summary,
    get_financial_statements,
    get_analyst_forecasts,
    get_news_feed,
    get_fund_details,
    get_economic_agenda,
    get_user_memos,
    get_user_portfolios,
    get_portfolio_positions,
    get_newsletters,
    read_newsletter,
    get_research_posts,
    read_research_post,
    get_videos,
    get_video_details,
    get_user_notifications,
]

WRITE_TOOLS: list[tuple[Callable[..., Any], dict[str, Any]]] = [
    (add_stock_to_favorites, IDEMPOTENT_WRITE),
    (remove_stock_from_favorites, {**DESTRUCTIVE, "destructiveHint": False}),
    (save_user_memo, WRITE),
    (update_user_memo, IDEMPOTENT_WRITE),
    (delete_user_memo, DESTRUCTIVE),
    (create_new_portfolio, WRITE),
    (update_portfolio_name, IDEMPOTENT_WRITE),
    (delete_user_portfolio, DESTRUCTIVE),
    (add_portfolio_transaction, WRITE),
    (mark_all_notifications_read, IDEMPOTENT_WRITE),
]


def build_server(allow_write: bool = False) -> FastMCP:
    """Creates the MCP server. Write tools are only exposed when allow_write is True."""
    server = FastMCP("Fintables", instructions=INSTRUCTIONS)
    for fn in READ_TOOLS:
        server.tool(fn, annotations=READ_ONLY)
    if allow_write:
        for fn, annotations in WRITE_TOOLS:
            server.tool(fn, annotations=annotations)
    return server


# Default (read-only) server, kept for `from fintables.mcp.server import mcp`.
mcp = build_server(allow_write=False)
