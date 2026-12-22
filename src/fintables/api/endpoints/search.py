from fintables.api.client import FintablesClient
from fintables.models.search import (
    SearchDocument,
    SearchGroup,
    SearchHit,
    SearchResponse,
)

SEARCH_PAYLOAD = {
    "searches": [
        {
            "collection": "symbols",
            "filter_by": "type:equity",
            "per_page": 5,
            "query_by": "code,title,tags",
            "query_by_weights": "2,1,1",
            "text_match_type": "max_weight",
        },
        {
            "collection": "symbols",
            "filter_by": "type:future",
            "per_page": 5,
            "query_by": "code,title,tags",
            "query_by_weights": "2,1,1",
            "text_match_type": "max_weight",
        },
        {
            "collection": "symbols",
            "filter_by": "type:warrant",
            "per_page": 5,
            "query_by": "code,title,tags",
            "query_by_weights": "2,1,1",
            "sort_by": "_text_match:desc,priority:desc",
            "text_match_type": "max_weight",
        },
        {
            "collection": "symbols",
            "filter_by": "type:!=equity && type:!=future && type:!=warrant",
            "per_page": 5,
            "query_by": "code,title,tags",
            "query_by_weights": "2,1,1",
            "text_match_type": "max_weight",
        },
    ]
}


async def search(client: FintablesClient, query: str) -> SearchResponse:
    """Searches symbols.

    Uses the Typesense gate when FINTABLES_TYPESENSE_API_KEY is configured, otherwise the
    public mobile search endpoint. Errors are raised, never silently swallowed.
    """
    if client.settings.typesense_api_key:
        response = await client.post(
            "/search/multi_search",
            params={"q": query},
            json=SEARCH_PAYLOAD,
            is_gate=True,
        )
        return SearchResponse.model_validate(response.json())

    response = await client.get("/mobile/search/", params={"q": query}, cache_ttl=300)
    groups = []
    for item in response.json().get("results", []):
        symbols = item.get("symbols", [])
        hits = [
            SearchHit(
                document=SearchDocument(
                    code=s.get("code", ""),
                    id=s.get("code", ""),
                    title=s.get("title", ""),
                    type=s.get("type", "equity"),
                    flags=s.get("flags") or [],
                ),
                text_match=100,
            )
            for s in symbols
        ]
        groups.append(
            SearchGroup(
                title=item.get("title", "Sonuçlar"),
                found=len(symbols),
                hits=hits,
                out_of=len(symbols),
                page=1,
            )
        )
    return SearchResponse(results=groups)
