"""
AI CFO - Alert Service

Rule-based alert system:
- Expense threshold breach
- Cashflow projected negative
- Abnormal spike detection (IQR method)
"""
import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Alert, AlertType, AlertSeverity, Transaction, TransactionType


class AlertService:
    """Service for managing alerts."""
    
    def __init__(self, db: Session, company_id: UUID):
        self.db = db
        self.company_id = company_id
    
    def check_expense_threshold(
        self,
        threshold: Decimal,
        period_days: int = 30
    ) -> Alert | None:
        """
        Check if total expenses exceed threshold for period.
        """
        start_date = date.today() - timedelta(days=period_days)
        
        total_expense = self.db.query(func.sum(Transaction.amount)).filter(
            Transaction.company_id == self.company_id,
            Transaction.type == TransactionType.EXPENSE,
            func.date(Transaction.occurred_at) >= start_date,
        ).scalar() or Decimal('0')
        
        if total_expense > threshold:
            # Check if alert already exists for this
            existing = self.db.query(Alert).filter(
                Alert.company_id == self.company_id,
                Alert.type == AlertType.EXPENSE_THRESHOLD,
                Alert.acknowledged == False,
            ).first()
            
            if not existing:
                alert = Alert(
                    company_id=self.company_id,
                    type=AlertType.EXPENSE_THRESHOLD,
                    severity=AlertSeverity.WARNING,
                    title="Expense Threshold Exceeded",
                    message=f"Total expenses ({total_expense:,.2f}) exceeded threshold ({threshold:,.2f}) in the last {period_days} days.",
                    ref_json=json.dumps({
                        "threshold": str(threshold),
                        "actual": str(total_expense),
                        "period_days": period_days,
                    }),
                )
                self.db.add(alert)
                self.db.commit()
                return alert
        
        return None
    
    def check_cashflow_negative(
        self,
        starting_balance: Decimal,
        forecast_days: int = 30
    ) -> Alert | None:
        """
        Check if cashflow is projected to go negative.
        """
        # Get average daily income/expense
        period_start = date.today() - timedelta(days=30)
        
        avg_income = self.db.query(func.avg(Transaction.amount)).filter(
            Transaction.company_id == self.company_id,
            Transaction.type == TransactionType.INCOME,
            func.date(Transaction.occurred_at) >= period_start,
        ).scalar() or Decimal('0')
        
        avg_expense = self.db.query(func.avg(Transaction.amount)).filter(
            Transaction.company_id == self.company_id,
            Transaction.type == TransactionType.EXPENSE,
            func.date(Transaction.occurred_at) >= period_start,
        ).scalar() or Decimal('0')
        
        daily_net = avg_income - avg_expense
        projected_balance = starting_balance + (daily_net * forecast_days)
        
        if projected_balance < 0:
            existing = self.db.query(Alert).filter(
                Alert.company_id == self.company_id,
                Alert.type == AlertType.CASHFLOW_NEGATIVE,
                Alert.acknowledged == False,
            ).first()
            
            if not existing:
                days_until_negative = int(starting_balance / abs(daily_net)) if daily_net < 0 else forecast_days
                
                alert = Alert(
                    company_id=self.company_id,
                    type=AlertType.CASHFLOW_NEGATIVE,
                    severity=AlertSeverity.CRITICAL,
                    title="Negative Cashflow Projected",
                    message=f"At current rate, cashflow will go negative in approximately {days_until_negative} days.",
                    ref_json=json.dumps({
                        "starting_balance": str(starting_balance),
                        "daily_net": str(daily_net),
                        "projected_balance": str(projected_balance),
                        "days_until_negative": days_until_negative,
                    }),
                )
                self.db.add(alert)
                self.db.commit()
                return alert
        
        return None
    
    def check_abnormal_spike(
        self,
        iqr_multiplier: float = 1.5
    ) -> Alert | None:
        """
        Detect abnormal expense spike using IQR method.
        """
        # Get last 30 days of daily expenses
        period_start = date.today() - timedelta(days=30)
        
        daily_expenses = self.db.query(
            func.date(Transaction.occurred_at).label('date'),
            func.sum(Transaction.amount).label('total')
        ).filter(
            Transaction.company_id == self.company_id,
            Transaction.type == TransactionType.EXPENSE,
            func.date(Transaction.occurred_at) >= period_start,
        ).group_by(
            func.date(Transaction.occurred_at)
        ).all()
        
        if len(daily_expenses) < 7:
            return None  # Not enough data
        
        expenses = sorted([float(d.total) for d in daily_expenses])
        
        # Calculate IQR
        n = len(expenses)
        q1 = expenses[n // 4]
        q3 = expenses[3 * n // 4]
        iqr = q3 - q1
        upper_bound = q3 + (iqr * iqr_multiplier)
        
        # Check today's expense
        today_expense = self.db.query(func.sum(Transaction.amount)).filter(
            Transaction.company_id == self.company_id,
            Transaction.type == TransactionType.EXPENSE,
            func.date(Transaction.occurred_at) == date.today(),
        ).scalar() or Decimal('0')
        
        if float(today_expense) > upper_bound:
            existing = self.db.query(Alert).filter(
                Alert.company_id == self.company_id,
                Alert.type == AlertType.ABNORMAL_SPIKE,
                Alert.acknowledged == False,
                func.date(Alert.created_at) == date.today(),
            ).first()
            
            if not existing:
                alert = Alert(
                    company_id=self.company_id,
                    type=AlertType.ABNORMAL_SPIKE,
                    severity=AlertSeverity.WARNING,
                    title="Abnormal Expense Spike Detected",
                    message=f"Today's expenses ({today_expense:,.2f}) are significantly higher than normal (expected max: {upper_bound:,.2f}).",
                    ref_json=json.dumps({
                        "today_expense": str(today_expense),
                        "upper_bound": str(upper_bound),
                        "q1": str(q1),
                        "q3": str(q3),
                        "iqr": str(iqr),
                    }),
                )
                self.db.add(alert)
                self.db.commit()
                return alert
        
        return None
    
    def run_all_checks(
        self,
        expense_threshold: Decimal = Decimal('100000'),
        starting_balance: Decimal = Decimal('0')
    ) -> list[Alert]:
        """
        Run all alert checks and return new alerts.
        """
        alerts = []
        
        alert = self.check_expense_threshold(expense_threshold)
        if alert:
            alerts.append(alert)
        
        alert = self.check_cashflow_negative(starting_balance)
        if alert:
            alerts.append(alert)
        
        alert = self.check_abnormal_spike()
        if alert:
            alerts.append(alert)
        
        return alerts
