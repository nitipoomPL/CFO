"""
AI CFO - AI Placeholder Services

These services provide structure for future AI/ML integration.
Currently return placeholder data.

TODO: Integrate with actual ML models or LLM APIs.
"""
import json
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.models import Anomaly, Forecast, RiskScore, Transaction


class AnomalyDetectionService:
    """
    Anomaly detection service.
    
    TODO: Integrate with ML model for automated anomaly detection.
    Options:
    - Isolation Forest
    - DBSCAN clustering
    - LLM-based pattern recognition
    """
    
    def __init__(self, db: Session, company_id: UUID):
        self.db = db
        self.company_id = company_id
    
    async def detect_anomalies(self, days: int = 30) -> list[dict]:
        """
        Detect anomalies in recent transactions.
        
        TODO: Implement actual anomaly detection algorithm.
        Current implementation: Placeholder that detects simple outliers.
        """
        # Placeholder: Would integrate with ML model
        return []
    
    async def save_anomaly(
        self,
        occurred_at: datetime,
        severity: str,
        message: str,
        ref_data: dict = None
    ) -> Anomaly:
        """Save detected anomaly to database."""
        anomaly = Anomaly(
            company_id=self.company_id,
            occurred_at=occurred_at,
            severity=severity,
            message=message,
            ref_json=json.dumps(ref_data) if ref_data else None,
        )
        self.db.add(anomaly)
        self.db.commit()
        self.db.refresh(anomaly)
        return anomaly


class ForecastService:
    """
    Financial forecasting service.
    
    TODO: Integrate with time-series forecasting model.
    Options:
    - Prophet (Facebook)
    - ARIMA
    - LSTM neural network
    - LLM-based analysis
    """
    
    def __init__(self, db: Session, company_id: UUID):
        self.db = db
        self.company_id = company_id
    
    async def generate_forecast(
        self,
        horizon_days: int = 30
    ) -> dict:
        """
        Generate financial forecast.
        
        TODO: Implement actual forecasting algorithm.
        Current implementation: Returns placeholder forecast.
        """
        # Placeholder forecast structure
        forecast_data = {
            "horizon_days": horizon_days,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "predictions": [
                # Would contain daily predictions:
                # {"date": "2024-01-15", "income": 1000, "expense": 800, "confidence": 0.85}
            ],
            "summary": {
                "expected_total_income": "0",
                "expected_total_expense": "0",
                "confidence_level": 0.5,
            },
            "notes": "Forecast generation pending ML integration.",
        }
        
        return forecast_data
    
    async def save_forecast(
        self,
        horizon_days: int,
        result: dict
    ) -> Forecast:
        """Save forecast to database."""
        forecast = Forecast(
            company_id=self.company_id,
            horizon_days=horizon_days,
            result_json=json.dumps(result),
        )
        self.db.add(forecast)
        self.db.commit()
        self.db.refresh(forecast)
        return forecast


class RiskScoreService:
    """
    Financial risk assessment service.
    
    TODO: Integrate with risk scoring model.
    Components to consider:
    - Cash runway
    - Revenue concentration
    - Expense volatility
    - Seasonal patterns
    - Industry benchmarks
    """
    
    def __init__(self, db: Session, company_id: UUID):
        self.db = db
        self.company_id = company_id
    
    async def calculate_risk_score(self) -> dict:
        """
        Calculate current risk score.
        
        TODO: Implement actual risk scoring algorithm.
        Current implementation: Returns placeholder score.
        """
        # Placeholder risk score structure
        risk_data = {
            "score": 50.0,  # 0-100 scale
            "rating": "Medium",  # Low, Medium, High, Critical
            "calculated_at": datetime.now(timezone.utc).isoformat(),
            "breakdown": {
                "cash_runway": {
                    "score": 50,
                    "weight": 0.3,
                    "description": "Cash runway assessment pending",
                },
                "revenue_stability": {
                    "score": 50,
                    "weight": 0.25,
                    "description": "Revenue analysis pending",
                },
                "expense_control": {
                    "score": 50,
                    "weight": 0.25,
                    "description": "Expense analysis pending",
                },
                "growth_trend": {
                    "score": 50,
                    "weight": 0.2,
                    "description": "Growth trend analysis pending",
                },
            },
            "recommendations": [
                "Complete risk assessment pending ML integration.",
            ],
        }
        
        return risk_data
    
    async def save_risk_score(
        self,
        score: Decimal,
        breakdown: dict
    ) -> RiskScore:
        """Save risk score to database."""
        risk_score = RiskScore(
            company_id=self.company_id,
            date=datetime.now(timezone.utc),
            score=score,
            breakdown_json=json.dumps(breakdown),
        )
        self.db.add(risk_score)
        self.db.commit()
        self.db.refresh(risk_score)
        return risk_score
