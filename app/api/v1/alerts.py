"""
AI CFO - Alerts API Routes

Endpoints:
- GET /alerts
- POST /alerts/{id}/acknowledge
- POST /internal/webhook/notify (n8n stub)
"""
from uuid import UUID

from fastapi import APIRouter, HTTPException, status, Query

from app.api.deps import CurrentUserDep, CurrentCompanyDep, DbSession
from app.models import Alert
from app.schemas.alert import (
    AlertResponse,
    AlertListResponse,
    WebhookNotifyRequest,
    WebhookNotifyResponse,
)

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("", response_model=AlertListResponse)
async def list_alerts(
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
    acknowledged: bool | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    """
    List alerts for the company.
    """
    query = db.query(Alert).filter(Alert.company_id == company.id)
    
    if acknowledged is not None:
        query = query.filter(Alert.acknowledged == acknowledged)
    
    total = query.count()
    unack_count = db.query(Alert).filter(
        Alert.company_id == company.id,
        Alert.acknowledged == False,
    ).count()
    
    alerts = query.order_by(Alert.created_at.desc()).offset(skip).limit(limit).all()
    
    return AlertListResponse(
        items=[AlertResponse.model_validate(a) for a in alerts],
        total=total,
        unacknowledged_count=unack_count,
    )


@router.post("/{alert_id}/acknowledge", response_model=AlertResponse)
async def acknowledge_alert(
    alert_id: UUID,
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
):
    """
    Acknowledge an alert.
    """
    alert = db.query(Alert).filter(
        Alert.id == alert_id,
        Alert.company_id == company.id,
    ).first()
    
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found",
        )
    
    alert.acknowledged = True
    db.commit()
    db.refresh(alert)
    
    return AlertResponse.model_validate(alert)


# Internal webhook endpoint for n8n integration
internal_router = APIRouter(prefix="/internal", tags=["Internal"])


@internal_router.post("/webhook/notify", response_model=WebhookNotifyResponse)
async def webhook_notify(
    request: WebhookNotifyRequest,
):
    """
    Webhook endpoint for n8n integration.
    
    TODO: Implement actual notification logic when n8n is set up.
    This endpoint will receive notifications from n8n workflows and
    can trigger LINE messages, emails, or other notification channels.
    
    Current implementation: Stub that logs the request.
    """
    # TODO: Implement n8n integration
    # - Validate webhook source
    # - Process different event types
    # - Send notifications via appropriate channel
    
    import logging
    logging.info(f"Webhook notify received: {request.event_type}, payload: {request.payload}")
    
    return WebhookNotifyResponse(
        success=True,
        message=f"Received event: {request.event_type}. n8n integration pending implementation.",
    )
