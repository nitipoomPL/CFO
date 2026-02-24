"""
AI CFO - Dashboard Schemas
"""
from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel


class DailyKPI(BaseModel):
    """Daily KPI data."""
    date: date
    income: Decimal
    expense: Decimal
    profit: Decimal


class KPIResponse(BaseModel):
    """KPI response with summary and daily breakdown."""
    period_start: date
    period_end: date
    total_income: Decimal
    total_expense: Decimal
    total_profit: Decimal
    transaction_count: int
    daily_breakdown: list[DailyKPI]


class TrendData(BaseModel):
    """Trend data point."""
    date: date
    income: Decimal
    expense: Decimal
    profit: Decimal
    income_7d_avg: Decimal | None = None
    expense_7d_avg: Decimal | None = None
    income_30d_avg: Decimal | None = None
    expense_30d_avg: Decimal | None = None


class TrendResponse(BaseModel):
    """Trend response with rolling averages."""
    period_start: date
    period_end: date
    data: list[TrendData]


class CashflowData(BaseModel):
    """Cashflow data point."""
    date: date
    opening_balance: Decimal
    income: Decimal
    expense: Decimal
    closing_balance: Decimal


class CashflowResponse(BaseModel):
    """Cashflow response."""
    period_start: date
    period_end: date
    starting_balance: Decimal
    ending_balance: Decimal
    net_cashflow: Decimal
    data: list[CashflowData]
