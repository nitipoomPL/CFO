"""
AI CFO - Alert Schemas
"""
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel


class AlertResponse(BaseModel):
    """Alert response schema."""
    id: UUID
    company_id: UUID
    type: str
    severity: str
    title: str
    message: str
    acknowledged: bool
    ref_json: str | None = None
    created_at: datetime
    
    model_config = {"from_attributes": True}


class AlertListResponse(BaseModel):
    """List of alerts response."""
    items: list[AlertResponse]
    total: int
    unacknowledged_count: int


class WebhookNotifyRequest(BaseModel):
    """
    Webhook notify request for n8n integration.
    
    TODO: This will be called by n8n when integration is implemented.
    """
    alert_id: UUID | None = None
    event_type: str
    payload: dict


class WebhookNotifyResponse(BaseModel):
    """Webhook notify response."""
    success: bool
    message: str
