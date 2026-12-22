from typing import Any
from pydantic import BaseModel, Field


class Sector(BaseModel):
    id: int
    slug: str
    title: str
    description: str | None = None
    og: str | None = None
    cover: str | None = None


class ValueFormat(BaseModel):
    decimals: int = 2
    abbreviation: bool = False
    null_to_na: bool = Field(False, alias="nullToNa")


class DataItem(BaseModel):
    title: str
    value: Any = None
    type: str = "string"
    format: ValueFormat = Field(default_factory=ValueFormat)


class DataGroup(BaseModel):
    title: str
    data: list[DataItem] = []


class Period(BaseModel):
    year: int
    month: int


class ChartSeries(BaseModel):
    title: str
    periods: list[Period] = []
    values: list[Any] = []
    format: ValueFormat = Field(default_factory=ValueFormat)


class FinancialStatement(BaseModel):
    title: str
    period: Period
    data: list[DataItem] = []


class YieldWindow(BaseModel):
    first: float | None = None
    low: float | None = None
    high: float | None = None


class YieldAnalysis(BaseModel):
    title: str
    data: dict[str, YieldWindow] = {}


class SymbolSummaryData(BaseModel):
    ipo_stats: bool = False
    sectors: list[Sector] = []
    inflation_affected: bool = False
    # Optional on purpose: this is an unofficial API, a missing block must not break the whole summary.
    multipliers: DataGroup | None = None
    company_details: DataGroup | None = None
    bars: list[ChartSeries] = []
    lines: list[ChartSeries] = []
    income_statement: FinancialStatement | None = None
    balance_statement: FinancialStatement | None = None
    yield_: YieldAnalysis | None = Field(default=None, alias="yield")


class SymbolSummary(BaseModel):
    data: SymbolSummaryData
