"""
AI CFO - Dashboard API Routes

Endpoints:
- GET /dashboard/kpi
- GET /dashboard/trend
- GET /dashboard/cashflow
- GET /dashboard/top-products
- GET /dashboard/expense-breakdown
"""
from datetime import date, timedelta
from decimal import Decimal
from typing import Optional, Dict, Any, List
from pydantic import BaseModel

from fastapi import APIRouter, Query
from sqlalchemy import func

from app.api.deps import CurrentUserDep, CurrentCompanyDep, DbSession
from app.services.dashboard_service import DashboardService
from app.schemas.dashboard import (
    KPIResponse,
    TrendResponse,
    CashflowResponse,
)
from app.models import Transaction, TransactionType

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


class TopProductItem(BaseModel):
    """Single top product item."""
    product_name: str
    total_revenue: float
    transaction_count: int
    percentage: float


class TopProductsResponse(BaseModel):
    """Top products response."""
    items: List[TopProductItem]
    has_data: bool


class ExpenseBreakdownItem(BaseModel):
    """Single expense breakdown item."""
    category: str
    amount: float
    percentage: float


class ExpenseBreakdownResponse(BaseModel):
    """Expense breakdown response."""
    items: List[ExpenseBreakdownItem]
    total: float


@router.get("/kpi", response_model=KPIResponse)
async def get_kpi(
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
    start_date: date = Query(default_factory=lambda: date.today() - timedelta(days=30)),
    end_date: date = Query(default_factory=date.today),
):
    """
    Get KPI metrics for date range.
    Default: last 30 days.
    """
    service = DashboardService(db, company.id)
    return service.get_kpi(start_date, end_date)


@router.get("/trend", response_model=TrendResponse)
async def get_trend(
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
    start_date: date = Query(default_factory=lambda: date.today() - timedelta(days=30)),
    end_date: date = Query(default_factory=date.today),
):
    """
    Get trend data with rolling 7/30-day averages.
    """
    service = DashboardService(db, company.id)
    return service.get_trend(start_date, end_date)


@router.get("/cashflow", response_model=CashflowResponse)
async def get_cashflow(
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
    start_date: date = Query(default_factory=lambda: date.today() - timedelta(days=30)),
    end_date: date = Query(default_factory=date.today),
    starting_balance: Decimal = Query(default=Decimal('0')),
):
    """
    Get cashflow projection.
    """
    service = DashboardService(db, company.id)
    return service.get_cashflow(start_date, end_date, starting_balance)


@router.get("/top-products", response_model=TopProductsResponse)
def get_top_products(
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    metric: str = Query(default="revenue", pattern="^(revenue|qty)$"),
    limit: int = Query(default=10, ge=1, le=50),
):
    """
    Get top products by revenue or quantity from income transactions.
    
    Args:
        metric: 'revenue' for revenue-based ranking, 'qty' for quantity-based ranking
    """
    # Build base query
    query = db.query(
        func.lower(func.trim(Transaction.product_name)).label('normalized_name'),
        func.sum(Transaction.amount).label('total_revenue'),
        func.count(Transaction.id).label('transaction_count'),
        func.sum(Transaction.qty).label('total_qty'),
    ).filter(
        Transaction.company_id == company.id,
        Transaction.type == TransactionType.INCOME,
        Transaction.product_name.isnot(None),
        Transaction.product_name != '',
    )
    
    # Apply date filter only if provided
    if start_date:
        query = query.filter(Transaction.occurred_at >= start_date)
    if end_date:
        end_datetime = date(end_date.year, end_date.month, end_date.day) + timedelta(days=1)
        query = query.filter(Transaction.occurred_at < end_datetime)
    
    # Order by metric
    if metric == "qty":
        order_by = func.sum(Transaction.qty).desc()
    else:
        order_by = func.sum(Transaction.amount).desc()
    
    results = query.group_by(
        func.lower(func.trim(Transaction.product_name))
    ).order_by(order_by).limit(limit).all()
    
    if not results:
        return TopProductsResponse(items=[], has_data=False)
    
    # Calculate total for percentage
    total_revenue = sum(float(r.total_revenue or 0) for r in results)
    
    items = []
    for r in results:
        items.append(TopProductItem(
            product_name=r.normalized_name or "Unknown",
            total_revenue=float(r.total_revenue or 0),
            transaction_count=r.transaction_count,
            percentage=round(float(r.total_revenue or 0) / total_revenue * 100, 1) if total_revenue > 0 else 0
        ))
    
    return TopProductsResponse(items=items, has_data=True)


@router.get("/expense-breakdown", response_model=ExpenseBreakdownResponse)
def get_expense_breakdown(
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
):

    """
    Get expense breakdown by expense_type.
    If no date range provided, returns all-time data.
    """
    # Build base query
    query = db.query(
        Transaction.expense_type,
        func.sum(Transaction.amount).label('total_amount')
    ).filter(
        Transaction.company_id == company.id,
        Transaction.type == TransactionType.EXPENSE,
    )
    
    # Apply date filter only if provided
    if start_date:
        query = query.filter(Transaction.occurred_at >= start_date)
    if end_date:
        end_datetime = date(end_date.year, end_date.month, end_date.day) + timedelta(days=1)
        query = query.filter(Transaction.occurred_at < end_datetime)
    
    results = query.group_by(
        Transaction.expense_type
    ).all()
    
    total = sum(float(r.total_amount) for r in results)
    
    items = []
    for r in results:
        category_name = r.expense_type.value if r.expense_type else "other"
        items.append(ExpenseBreakdownItem(
            category=category_name,
            amount=float(r.total_amount),
            percentage=round(float(r.total_amount) / total * 100, 1) if total > 0 else 0
        ))
    
    return ExpenseBreakdownResponse(items=items, total=total)


class CustomFieldBreakdownItem(BaseModel):
    """Single custom field breakdown item."""
    value: str | None
    total_amount: float
    transaction_count: int
    percentage: float


class CustomFieldBreakdownResponse(BaseModel):
    """Custom field breakdown response."""
    field_key: str
    items: List[CustomFieldBreakdownItem]
    total_amount: float
    has_data: bool


@router.get("/breakdown/{field_key}", response_model=CustomFieldBreakdownResponse)
async def get_custom_field_breakdown(
    field_key: str,
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
    start_date: date | None = None,
    end_date: date | None = None,
    transaction_type: str | None = Query(None, description="Filter by transaction type: income or expense"),
    limit: int = Query(10, ge=1, le=50),
):
    """
    Get breakdown by custom field value.
    Groups transactions by the value of the specified custom field key.
    Useful for analytics like "breakdown by branch" or "breakdown by sales_rep".
    """
    from sqlalchemy import literal, cast
    from sqlalchemy.dialects.postgresql import JSONB
    
    # Build query - we need to extract value from JSONB and group by it
    query = db.query(
        func.json_extract_path_text(Transaction.custom_data, field_key).label('field_value'),
        func.sum(Transaction.amount).label('total_amount'),
        func.count(Transaction.id).label('count'),
    ).filter(
        Transaction.company_id == company.id,
        Transaction.custom_data.isnot(None),
    )
    
    # Filter by transaction type
    if transaction_type:
        query = query.filter(Transaction.type == TransactionType(transaction_type))
    
    # Filter by date
    if start_date:
        query = query.filter(Transaction.occurred_at >= start_date)
    if end_date:
        end_datetime = date(end_date.year, end_date.month, end_date.day) + timedelta(days=1)
        query = query.filter(Transaction.occurred_at < end_datetime)
    
    results = query.group_by(
        func.json_extract_path_text(Transaction.custom_data, field_key)
    ).order_by(func.sum(Transaction.amount).desc()).limit(limit).all()
    
    if not results or all(r.field_value is None for r in results):
        return CustomFieldBreakdownResponse(
            field_key=field_key,
            items=[],
            total_amount=0,
            has_data=False,
        )
    
    total = sum(float(r.total_amount) for r in results if r.total_amount)
    
    items = [
        CustomFieldBreakdownItem(
            value=r.field_value,
            total_amount=float(r.total_amount) if r.total_amount else 0,
            transaction_count=r.count,
            percentage=round(float(r.total_amount) / total * 100, 1) if total > 0 and r.total_amount else 0,
        )
        for r in results
        if r.field_value is not None
    ]
    
    return CustomFieldBreakdownResponse(
        field_key=field_key,
        items=items,
        total_amount=total,
        has_data=len(items) > 0,
    )


# ===== NEW POS DASHBOARD ENDPOINTS =====

class TopCashierItem(BaseModel):
    """Single top cashier item."""
    cashier: str
    total_revenue: float
    transaction_count: int
    percentage: float


class TopCashiersResponse(BaseModel):
    """Top cashiers response."""
    items: List[TopCashierItem]
    has_data: bool


@router.get("/top-cashiers", response_model=TopCashiersResponse)
def get_top_cashiers(
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    limit: int = Query(default=10, ge=1, le=50),
):
    """
    Get top cashiers by revenue from income transactions.
    """
    query = db.query(
        Transaction.cashier,
        func.sum(Transaction.amount).label('total_revenue'),
        func.count(Transaction.id).label('transaction_count'),
    ).filter(
        Transaction.company_id == company.id,
        Transaction.type == TransactionType.INCOME,
        Transaction.cashier.isnot(None),
        Transaction.cashier != '',
    )
    
    if start_date:
        query = query.filter(Transaction.occurred_at >= start_date)
    if end_date:
        end_datetime = date(end_date.year, end_date.month, end_date.day) + timedelta(days=1)
        query = query.filter(Transaction.occurred_at < end_datetime)
    
    results = query.group_by(Transaction.cashier).order_by(
        func.sum(Transaction.amount).desc()
    ).limit(limit).all()
    
    if not results:
        return TopCashiersResponse(items=[], has_data=False)
    
    total_revenue = sum(float(r.total_revenue or 0) for r in results)
    
    items = [
        TopCashierItem(
            cashier=r.cashier or "Unknown",
            total_revenue=float(r.total_revenue or 0),
            transaction_count=r.transaction_count,
            percentage=round(float(r.total_revenue or 0) / total_revenue * 100, 1) if total_revenue > 0 else 0
        )
        for r in results
    ]
    
    return TopCashiersResponse(items=items, has_data=True)


class BreakdownItem(BaseModel):
    """Single breakdown item for POS dimensions."""
    name: str
    value: float
    count: int
    percentage: float


class BreakdownResponse(BaseModel):
    """Breakdown response."""
    dimension: str
    items: List[BreakdownItem]
    total: float
    has_data: bool


@router.get("/pos-breakdown")
def get_pos_breakdown(
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
    dim: str = Query(..., pattern="^(payment_method|order_type|category)$"),
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    limit: int = Query(default=10, ge=1, le=50),
):
    """
    Get breakdown by POS dimension: payment_method, order_type, or category.
    """
    # Map dimension to column
    dim_column_map = {
        "payment_method": Transaction.payment_method,
        "order_type": Transaction.order_type,
        "category": Transaction.category_name,
    }
    column = dim_column_map[dim]
    
    query = db.query(
        column.label('name'),
        func.sum(Transaction.amount).label('total_value'),
        func.count(Transaction.id).label('count'),
    ).filter(
        Transaction.company_id == company.id,
        Transaction.type == TransactionType.INCOME,
        column.isnot(None),
        column != '',
    )
    
    if start_date:
        query = query.filter(Transaction.occurred_at >= start_date)
    if end_date:
        end_datetime = date(end_date.year, end_date.month, end_date.day) + timedelta(days=1)
        query = query.filter(Transaction.occurred_at < end_datetime)
    
    results = query.group_by(column).order_by(
        func.sum(Transaction.amount).desc()
    ).limit(limit).all()
    
    if not results:
        return BreakdownResponse(dimension=dim, items=[], total=0, has_data=False)
    
    total = sum(float(r.total_value or 0) for r in results)
    
    items = [
        BreakdownItem(
            name=r.name or "Unknown",
            value=float(r.total_value or 0),
            count=r.count,
            percentage=round(float(r.total_value or 0) / total * 100, 1) if total > 0 else 0
        )
        for r in results
    ]
    
    return BreakdownResponse(dimension=dim, items=items, total=total, has_data=True)


class ProfitMetrics(BaseModel):
    """Profit metrics with coverage information."""
    total_revenue: float
    total_cogs: float
    gross_profit: float
    gross_margin_percent: float
    cost_coverage_percent: float  # What % of revenue has known cost
    transactions_with_cost: int
    transactions_total: int


@router.get("/profit-metrics", response_model=ProfitMetrics)
def get_profit_metrics(
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
):
    """
    Get profit metrics with cost coverage information.
    Shows what percentage of revenue has known COGS.
    """
    # Base filter
    base_filter = [
        Transaction.company_id == company.id,
        Transaction.type == TransactionType.INCOME,
    ]
    
    if start_date:
        base_filter.append(Transaction.occurred_at >= start_date)
    if end_date:
        end_datetime = date(end_date.year, end_date.month, end_date.day) + timedelta(days=1)
        base_filter.append(Transaction.occurred_at < end_datetime)
    
    # Get aggregate metrics
    result = db.query(
        func.sum(Transaction.amount).label('total_revenue'),
        func.sum(Transaction.cogs).label('total_cogs'),
        func.sum(Transaction.gross_profit).label('total_gross_profit'),
        func.count(Transaction.id).label('total_count'),
        func.count(Transaction.cogs).label('count_with_cogs'),
    ).filter(*base_filter).first()
    
    total_revenue = float(result.total_revenue or 0)
    total_cogs = float(result.total_cogs or 0)
    total_gross_profit = float(result.total_gross_profit or 0)
    total_count = result.total_count or 0
    count_with_cogs = result.count_with_cogs or 0
    
    # Calculate coverage
    coverage_percent = round(count_with_cogs / total_count * 100, 1) if total_count > 0 else 0
    gross_margin = round((total_revenue - total_cogs) / total_revenue * 100, 1) if total_revenue > 0 else 0
    
    return ProfitMetrics(
        total_revenue=total_revenue,
        total_cogs=total_cogs,
        gross_profit=total_gross_profit if total_gross_profit else total_revenue - total_cogs,
        gross_margin_percent=gross_margin,
        cost_coverage_percent=coverage_percent,
        transactions_with_cost=count_with_cogs,
        transactions_total=total_count,
    )
