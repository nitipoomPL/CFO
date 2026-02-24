"""
AI CFO - AI-Ready Models (Placeholders)

These models store results from AI/ML services.
The actual AI implementation is deferred.
"""
from sqlalchemy import Column, String, Integer, Numeric, Text, DateTime
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base, TimestampMixin, TenantMixin, generate_uuid


class Anomaly(Base, TimestampMixin, TenantMixin):
    """
    Detected anomaly record.
    
    TODO: Integrate with LLM/ML model for automated detection.
    Currently populated by placeholder service.
    """
    __tablename__ = "anomalies"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    occurred_at = Column(DateTime(timezone=True), nullable=False)
    severity = Column(String(20), nullable=False)  # low, medium, high
    message = Column(Text, nullable=False)
    ref_json = Column(Text, nullable=True)  # Related transaction IDs, etc.


class Forecast(Base, TimestampMixin, TenantMixin):
    """
    Financial forecast record.
    
    TODO: Integrate with time-series forecasting model.
    Currently populated by placeholder service.
    """
    __tablename__ = "forecasts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    horizon_days = Column(Integer, nullable=False)  # e.g., 7, 30, 90
    result_json = Column(Text, nullable=False)  # Forecast data as JSON


class RiskScore(Base, TimestampMixin, TenantMixin):
    """
    Risk assessment score.
    
    TODO: Integrate with risk scoring model.
    Currently populated by placeholder service.
    """
    __tablename__ = "risk_scores"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    date = Column(DateTime(timezone=True), nullable=False)
    score = Column(Numeric(precision=5, scale=2), nullable=False)  # 0-100
    breakdown_json = Column(Text, nullable=True)  # Component scores
