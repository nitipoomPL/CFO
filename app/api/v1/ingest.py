"""
AI CFO - Ingest API Routes (CSV/Excel Import)

Endpoints:
- POST /ingest/csv/upload
- POST /ingest/csv/validate
- POST /ingest/csv/import
- GET /ingest/template
- GET /ingest/logs
- GET /ingest/logs/{id}
"""
import io
import json
import uuid
from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import CurrentUserDep, CurrentCompanyDep, DbSession
from app.models import ImportLog, ImportError, ImportStatus
from app.services.import_service import ImportService
from app.services.storage_service import get_storage_service, LocalStorage
from app.schemas.import_schemas import (
    ColumnMapping,
    ImportValidateRequest,
    ImportValidateResponse,
    ImportExecuteRequest,
    ImportExecuteResponse,
    ImportLogResponse,
    ImportLogListResponse,
    ImportDetailResponse,
    ImportErrorResponse,
)

router = APIRouter(prefix="/ingest", tags=["Import"])

# Temp storage for uploaded files awaiting import
_temp_files: dict[str, Path] = {}


@router.post("/csv/upload")
async def upload_file(
    file: UploadFile = File(...),
    current_user: CurrentUserDep = None,
    company: CurrentCompanyDep = None,
):
    """
    Upload CSV/Excel file for import.
    Returns file_id, columns, preview_data, and suggested_mapping.
    Always provides suggested_mapping for any file format.
    """
    from app.services.import_service import detect_pos_template, get_pos_suggested_mapping
    
    # Validate file type
    ext = Path(file.filename).suffix.lower()
    if ext not in ImportService.SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Allowed: {ImportService.SUPPORTED_EXTENSIONS}",
        )
    
    # Save to temp location
    storage = get_storage_service()
    file_content = await file.read()
    
    # Generate temp file ID
    file_id = str(uuid.uuid4())
    
    if isinstance(storage, LocalStorage):
        temp_path = storage.base_dir / "temp" / f"{file_id}{ext}"
        temp_path.parent.mkdir(parents=True, exist_ok=True)
        with open(temp_path, "wb") as f:
            f.write(file_content)
        _temp_files[file_id] = temp_path
    
    # Get columns and preview data from server-side parsing
    columns, preview_data = _get_columns_and_preview(ext, file_content)
    is_pos_template = detect_pos_template(columns)
    # Always provide suggested mapping (works for any file, not just POS)
    suggested_mapping = get_pos_suggested_mapping(columns)
    
    return {
        "file_id": file_id,
        "filename": file.filename,
        "size": len(file_content),
        "columns": columns,
        "preview_data": preview_data,
        "is_pos_template": is_pos_template,
        "suggested_mapping": suggested_mapping,
    }


def _get_columns_and_preview(ext: str, content: bytes, max_rows: int = 5) -> tuple[list[str], list[dict]]:
    """Get column names and preview rows from file (server-side parsing)."""
    import pandas as pd
    
    if ext == '.csv':
        df = pd.read_csv(io.BytesIO(content), nrows=max_rows)
    else:
        df = pd.read_excel(io.BytesIO(content), nrows=max_rows)
    
    columns = list(df.columns)
    preview_data = []
    for _, row in df.iterrows():
        preview_data.append({str(col): str(val) if pd.notna(val) else "" for col, val in row.items()})
    
    return columns, preview_data


@router.post("/csv/validate", response_model=ImportValidateResponse)
async def validate_import(
    request: ImportValidateRequest,
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
):
    """
    Validate import file with column mapping.
    Returns preview and validation errors.
    """
    if request.file_id not in _temp_files:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found. Please upload again.",
        )
    
    file_path = _temp_files[request.file_id]
    
    service = ImportService(db, company.id, current_user.id)
    df = service.read_file(file_path)
    
    results = service.validate_file(df, request.column_mapping)
    
    return ImportValidateResponse(
        file_id=request.file_id,
        total_rows=results["total_rows"],
        valid_rows=results["valid_rows"],
        error_rows=results["error_rows"],
        duplicate_rows=results["duplicate_rows"],
        preview=results["preview"],
        errors=results["errors"][:50],  # Limit errors in response
    )


@router.post("/csv/import", response_model=ImportExecuteResponse)
async def execute_import(
    request: ImportExecuteRequest,
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
):
    """
    Execute the import after validation.
    Automatically detects POS templates and handles them appropriately.
    
    NOTE: For MVP, this runs synchronously.
    TODO: Move to background job with RQ for large files.
    """
    from app.services.import_service import detect_pos_template
    
    if request.file_id not in _temp_files:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found. Please upload again.",
        )
    
    file_path = _temp_files[request.file_id]
    
    # Read file to detect if it's a POS import
    service = ImportService(db, company.id, current_user.id)
    df = service.read_file(file_path)
    is_pos_import = detect_pos_template(df.columns.tolist())
    
    # Create import log
    import_log = ImportLog(
        company_id=company.id,
        filename=file_path.name,
        status=ImportStatus.PROCESSING,
        column_mapping=json.dumps(request.column_mapping.model_dump()),
        created_by=current_user.id,
    )
    db.add(import_log)
    db.commit()
    db.refresh(import_log)
    
    try:
        import_log.total_rows = len(df)
        
        stats = service.import_data(df, request.column_mapping, import_log.id, is_pos_import=is_pos_import)
        
        import_log.success_rows = stats["success"]
        import_log.error_rows = stats["error"]
        import_log.duplicate_rows = stats["duplicate"]
        import_log.status = ImportStatus.COMPLETED if stats["error"] == 0 else ImportStatus.PARTIAL
        
        db.commit()
        
        # Clean up temp file
        if request.file_id in _temp_files:
            file_path.unlink(missing_ok=True)
            del _temp_files[request.file_id]
        
        # Build message
        new_products_count = stats.get("new_products_count", 0)
        message = f"Imported {stats['success']} transactions. {stats['error']} errors, {stats['duplicate']} duplicates."
        if new_products_count > 0:
            message += f" {new_products_count} new products detected."
        
        return ImportExecuteResponse(
            import_id=import_log.id,
            status=import_log.status.value,
            message=message,
        )
        
    except Exception as e:
        import_log.status = ImportStatus.FAILED
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("/template")
async def download_template(
    format: str = Query("csv", pattern="^(csv|xlsx)$"),
):
    """
    Download import template (CSV or Excel).
    """
    import pandas as pd
    
    template_data = {
        "occurred_at": ["2024-01-15", "2024-01-16"],
        "type": ["income", "expense"],
        "amount": [1000.00, 500.50],
        "category": ["Sales", "Office Supplies"],
        "channel": ["Bank Transfer", "Credit Card"],
        "note": ["Monthly revenue", "Printer paper"],
    }
    
    df = pd.DataFrame(template_data)
    
    if format == "csv":
        output = io.StringIO()
        df.to_csv(output, index=False)
        content = output.getvalue().encode()
        media_type = "text/csv"
        filename = "import_template.csv"
    else:
        output = io.BytesIO()
        df.to_excel(output, index=False)
        content = output.getvalue()
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        filename = "import_template.xlsx"
    
    return StreamingResponse(
        io.BytesIO(content),
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get("/history", response_model=ImportLogListResponse)
async def get_import_history(
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    """
    Get import history for the company.
    Alias for /logs but semantically clearer for UI.
    """
    # Reuse list_import_logs logic or calls simpler service
    service = ImportService(db, company.id, current_user.id)
    history = service.get_history(limit=limit)
    # Convert to schema
    return ImportLogListResponse(
        items=[ImportLogResponse.model_validate(h) for h in history],
        total=len(history) # Approx for now
    )


@router.delete("/{import_id}/rollback")
async def rollback_import(
    import_id: uuid.UUID,
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
):
    """
    Rollback an import: Delete all transactions from this import.
    """
    service = ImportService(db, company.id, current_user.id)
    success = service.rollback_import(import_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Import not found or cannot rollback",
        )
        
    return {"message": "Import rolled back successfully"}


@router.get("/logs", response_model=ImportLogListResponse)
async def list_import_logs(
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    """
    List import logs for the company.
    """
    query = db.query(ImportLog).filter(ImportLog.company_id == company.id)
    
    total = query.count()
    logs = query.order_by(ImportLog.created_at.desc()).offset(skip).limit(limit).all()
    
    return ImportLogListResponse(
        items=[ImportLogResponse.model_validate(log) for log in logs],
        total=total,
    )


@router.get("/logs/{import_id}", response_model=ImportDetailResponse)
async def get_import_log(
    import_id: uuid.UUID,
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
):
    """
    Get import log details with errors.
    """
    import_log = db.query(ImportLog).filter(
        ImportLog.id == import_id,
        ImportLog.company_id == company.id,
    ).first()
    
    if not import_log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Import log not found",
        )
    
    errors = db.query(ImportError).filter(
        ImportError.import_id == import_id
    ).order_by(ImportError.row_number).limit(100).all()
    
    return ImportDetailResponse(
        import_log=ImportLogResponse.model_validate(import_log),
        errors=[ImportErrorResponse.model_validate(e) for e in errors],
    )
