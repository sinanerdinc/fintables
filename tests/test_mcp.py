import json

import httpx
import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from fintables.mcp import server as mcp_server
from fintables.mcp.server import READ_TOOLS, WRITE_TOOLS, build_server, mcp
from tests.conftest import load_fixture

READ_NAMES = {fn.__name__ for fn in READ_TOOLS}


def _hints(tool) -> dict:
    return tool.annotations.model_dump(by_alias=True, exclude_none=True)
WRITE_NAMES = {fn.__name__ for fn, _ in WRITE_TOOLS}


@pytest.mark.asyncio
async def test_default_server_is_read_only():
    tools = await mcp.list_tools()
    names = {tool.name for tool in tools}
    assert names == READ_NAMES
    assert not names & WRITE_NAMES
    for tool in tools:
        assert _hints(tool)["readOnlyHint"] is True


@pytest.mark.asyncio
async def test_allow_write_exposes_annotated_write_tools():
    server = build_server(allow_write=True)
    tools = {tool.name: tool for tool in await server.list_tools()}
    assert set(tools) == READ_NAMES | WRITE_NAMES
    assert _hints(tools["delete_user_portfolio"])["destructiveHint"] is True
    assert _hints(tools["delete_user_memo"])["destructiveHint"] is True
    assert _hints(tools["save_user_memo"])["readOnlyHint"] is False


@pytest.fixture
def mcp_client(monkeypatch, create_mock_client):
    """Points the MCP tools at a mocked FintablesClient."""

    def _install(handler):
        client = create_mock_client(handler)

        async def _get():
            return client

        monkeypatch.setattr(mcp_server, "_get_client", _get)
        return client

    return _install


async def _call(server, name, args):
    async with Client(server) as c:
        res = await c.call_tool(name, args)
        return res.data if res.data is not None else json.loads(res.content[0].text)


@pytest.mark.asyncio
async def test_financial_statements_are_trimmed(mcp_client):
    data = load_fixture("sheets_froto.json")

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=data)

    mcp_client(handler)
    out = await _call(mcp, "get_financial_statements", {"ticker": "froto", "sheet": "balance", "periods": 1})
    assert out["ticker"] == "FROTO"
    assert list(out["statements"]) == ["balance"]
    balance = out["statements"]["balance"]
    assert len(balance["periods"]) == 1
    assert all(len(row["values"]) <= 1 for row in balance["rows"])


@pytest.mark.asyncio
async def test_entitlement_error_becomes_tool_error(mcp_client):
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"detail": "Analist tavsiyeleri Pro ve Evo üyelerine açıktır."})

    mcp_client(handler)
    with pytest.raises(ToolError, match="Pro ve Evo"):
        await _call(mcp, "get_analyst_forecasts", {"ticker": "ASELS"})


@pytest.mark.asyncio
async def test_portfolio_positions_accept_title(mcp_client):
    pid = "ad857c49-d902-4f58-a57a-6429e7b40460"

    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/portfolios/":
            return httpx.Response(200, json={"results": [{"id": pid, "title": "Uzun Vade"}]})
        assert request.url.path == f"/portfolios/{pid}/positions/"
        return httpx.Response(200, json=[{"code": "SASA", "amount": 100, "avg_cost": 2.5}])

    mcp_client(handler)
    out = await _call(mcp, "get_portfolio_positions", {"portfolio": "uzun vade"})
    assert out["portfolio"] == {"id": pid, "title": "Uzun Vade"}
    assert out["positions"][0]["code"] == "SASA"


@pytest.mark.asyncio
async def test_feed_items_are_compact(mcp_client):
    data = load_fixture("feed_froto.json")

    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["page_size"] == "5"
        return httpx.Response(200, json=data)

    mcp_client(handler)
    out = await _call(mcp, "get_news_feed", {"ticker": "FROTO", "page_size": 5})
    assert out["items"]
    for item in out["items"]:
        assert {"type", "title", "date"} <= set(item)
        assert "topics" not in item
