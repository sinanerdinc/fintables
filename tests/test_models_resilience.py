from fintables.models.feed import FeedPage
from fintables.models.sheets import Sheets
from fintables.models.symbol import SymbolSummary
from fintables.output.text import editor_to_text
from fintables.models.newsletter import EditorContent


def test_unknown_feed_item_type_is_skipped():
    page = FeedPage.model_validate(
        {
            "results": [
                {"type": "poll", "id": "1"},
                {
                    "type": "post",
                    "id": "2",
                    "title": "Merhaba",
                    "date": "2026-01-01T10:00:00Z",
                    "post": {"body": "x"},
                },
            ]
        }
    )
    assert [i.id for i in page.results] == ["2"]


def test_summary_survives_missing_blocks():
    summary = SymbolSummary.model_validate({"data": {"multipliers": {"title": "Çarpanlar", "data": []}}})
    assert summary.data.income_statement is None
    assert summary.data.yield_ is None


def test_sheets_survive_missing_statement():
    sheets = Sheets.model_validate({"balance": {"periods": [], "rows": []}})
    assert sheets.cashflow.rows == []


def test_editor_to_text():
    content = EditorContent.model_validate(
        {
            "blocks": [
                {"type": "header", "data": {"text": "Başlık", "level": 2}},
                {"type": "paragraph", "data": {"text": "<b>Kalın</b> &amp; normal"}},
                {"type": "list", "data": {"style": "ordered", "items": ["bir", "iki"]}},
            ]
        }
    )
    assert editor_to_text(content) == "## Başlık\nKalın & normal\n1. bir\n2. iki"
