"""
AI CFO - Dashboard Service

Aggregation layer for financial metrics:
- Daily revenue/expense/profit
- Rolling 7/30-day trends
- Cashflow calculation
"""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, case
from sqlalchemy.orm import Session

from app.models import Transaction, TransactionType


class DashboardService:
    """Service for computing dashboard metrics."""
    
    def __init__(self, db: Session, company_id: UUID):
        self.db = db
        self.company_id = company_id
    
    def get_kpi(
        self,
        start_date: date,
        end_date: date
    ) -> dict:
        """
        Get KPI summary for date range.
        """
        # Query daily aggregates
        daily_data = self._get_daily_aggregates(start_date, end_date)
        
        # Calculate totals
        total_income = sum(d['income'] for d in daily_data)
        total_expense = sum(d['expense'] for d in daily_data)
        total_profit = total_income - total_expense
        
        # Count transactions
        tx_count = self.db.query(func.count(Transaction.id)).filter(
            Transaction.company_id == self.company_id,
            func.date(Transaction.occurred_at) >= start_date,
            func.date(Transaction.occurred_at) <= end_date,
        ).scalar() or 0
        
        return {
            "period_start": start_date,
            "period_end": end_date,
            "total_income": total_income,
            "total_expense": total_expense,
            "total_profit": total_profit,
            "transaction_count": tx_count,
            "daily_breakdown": [
                {
                    "date": d['date'],
                    "income": d['income'],
                    "expense": d['expense'],
                    "profit": d['income'] - d['expense'],
                }
                for d in daily_data
            ],
        }
    
    def get_trend(
        self,
        start_date: date,
        end_date: date
    ) -> dict:
        """
        Get trend data with rolling averages.
        """
        # Need 30 days before start for rolling averages
        extended_start = start_date - timedelta(days=30)
        daily_data = self._get_daily_aggregates(extended_start, end_date)
        
        # Convert to dict for easy lookup
        data_by_date = {d['date']: d for d in daily_data}
        
        # Calculate rolling averages
        result = []
        current = start_date
        while current <= end_date:
            day_data = data_by_date.get(current, {
                'date': current,
                'income': Decimal('0'),
                'expense': Decimal('0'),
            })
            
            # 7-day rolling average
            income_7d = []
            expense_7d = []
            for i in range(7):
                d = current - timedelta(days=i)
                if d in data_by_date:
                    income_7d.append(data_by_date[d]['income'])
                    expense_7d.append(data_by_date[d]['expense'])
            
            # 30-day rolling average
            income_30d = []
            expense_30d = []
            for i in range(30):
                d = current - timedelta(days=i)
                if d in data_by_date:
                    income_30d.append(data_by_date[d]['income'])
                    expense_30d.append(data_by_date[d]['expense'])
            
            result.append({
                "date": current,
                "income": day_data['income'],
                "expense": day_data['expense'],
                "profit": day_data['income'] - day_data['expense'],
                "income_7d_avg": sum(income_7d) / len(income_7d) if income_7d else None,
                "expense_7d_avg": sum(expense_7d) / len(expense_7d) if expense_7d else None,
                "income_30d_avg": sum(income_30d) / len(income_30d) if income_30d else None,
                "expense_30d_avg": sum(expense_30d) / len(expense_30d) if expense_30d else None,
            })
            
            current += timedelta(days=1)
        
        return {
            "period_start": start_date,
            "period_end": end_date,
            "data": result,
        }
    
    def get_cashflow(
        self,
        start_date: date,
        end_date: date,
        starting_balance: Decimal = Decimal('0')
    ) -> dict:
        """
        Get cashflow projection.
        """
        daily_data = self._get_daily_aggregates(start_date, end_date)
        
        result = []
        current_balance = starting_balance
        
        current = start_date
        data_by_date = {d['date']: d for d in daily_data}
        
        while current <= end_date:
            day_data = data_by_date.get(current, {
                'date': current,
                'income': Decimal('0'),
                'expense': Decimal('0'),
            })
            
            opening = current_balance
            income = day_data['income']
            expense = day_data['expense']
            closing = opening + income - expense
            
            result.append({
                "date": current,
                "opening_balance": opening,
                "income": income,
                "expense": expense,
                "closing_balance": closing,
            })
            
            current_balance = closing
            current += timedelta(days=1)
        
        return {
            "period_start": start_date,
            "period_end": end_date,
            "starting_balance": starting_balance,
            "ending_balance": current_balance,
            "net_cashflow": current_balance - starting_balance,
            "data": result,
        }
    
    def _get_daily_aggregates(
        self,
        start_date: date,
        end_date: date
    ) -> list[dict]:
        """
        Get daily income/expense aggregates.
        """
        results = self.db.query(
            func.date(Transaction.occurred_at).label('date'),
            func.sum(
                case(
                    (Transaction.type == TransactionType.INCOME, Transaction.amount),
                    else_=0
                )
            ).label('income'),
            func.sum(
                case(
                    (Transaction.type == TransactionType.EXPENSE, Transaction.amount),
                    else_=0
                )
            ).label('expense'),
        ).filter(
            Transaction.company_id == self.company_id,
            func.date(Transaction.occurred_at) >= start_date,
            func.date(Transaction.occurred_at) <= end_date,
        ).group_by(
            func.date(Transaction.occurred_at)
        ).order_by(
            func.date(Transaction.occurred_at)
        ).all()
        
        return [
            {
                'date': r.date,
                'income': Decimal(str(r.income or 0)),
                'expense': Decimal(str(r.expense or 0)),
            }
            for r in results
        ]
