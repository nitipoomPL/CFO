"""
AI CFO - Import Service (Flexible)

Handles CSV/Excel file import with:
- Flexible column mapping (only Date + Amount required)
- Type defaults to 'income' when not mapped
- POS template auto-detection (lenient)
- Data validation
- Deduplication
"""
import json
import uuid
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, BinaryIO

import pandas as pd

from app.models import (
    Transaction,
    TransactionType,
    TransactionSource,
    Category,
    ImportLog,
    ImportError,
    ImportStatus,
)
from app.schemas.import_schemas import ColumnMapping


# POS Template Detection - columns that indicate a POS export
POS_TEMPLATE_COLUMNS = {
    'transactionid', 'receiptno', 'datetime', 'menuname', 
    'qty', 'unitprice', 'netsales', 'paymentmethod', 'category'
}

# Auto-mapping for POS templates (case-insensitive key matching)
POS_COLUMN_MAP_LOWER = {
    'datetime': 'occurred_at',
    'date/time': 'occurred_at',
    'date': 'occurred_at',
    'netsales': 'amount',
    'net_sales': 'amount',
    'amount': 'amount',
    'total': 'amount',
    'sales': 'amount',
    'menuname': 'product_name',
    'menu_name': 'product_name',
    'productname': 'product_name',
    'product_name': 'product_name',
    'item': 'product_name',
    'itemname': 'product_name',
    'qty': 'qty',
    'quantity': 'qty',
    'unitprice': 'unit_price',
    'unit_price': 'unit_price',
    'price': 'unit_price',
    'discount': 'discount',
    'cogs': 'cogs',
    'cost': 'cogs',
    'grossprofit': 'gross_profit',
    'gross_profit': 'gross_profit',
    'profit': 'gross_profit',
    'receiptno': 'receipt_no',
    'receipt_no': 'receipt_no',
    'receipt': 'receipt_no',
    'transactionid': 'external_txn_id',
    'transaction_id': 'external_txn_id',
    'txn_id': 'external_txn_id',
    'category': 'category',
    'paymentmethod': 'payment_method',
    'payment_method': 'payment_method',
    'payment': 'payment_method',
    'ordertype': 'order_type',
    'order_type': 'order_type',
    'cashier': 'cashier',
    'staff': 'cashier',
    'tableno': 'table_no',
    'table_no': 'table_no',
    'table': 'table_no',
    'type': 'type',
    'note': 'note',
    'notes': 'note',
    'description': 'note',
    'remark': 'note',
    'remarks': 'note',
    'channel': 'channel',
}


def detect_pos_template(columns: list[str]) -> bool:
    """Check if the file appears to be a POS export based on column names."""
    columns_lower = {c.lower().replace(' ', '').replace('_', '') for c in columns}
    match_count = len(POS_TEMPLATE_COLUMNS & columns_lower)
    return match_count >= 4  # More lenient: 4 instead of 6


def get_pos_suggested_mapping(columns: list[str]) -> dict[str, str]:
    """
    Generate suggested column mapping for any file.
    Uses case-insensitive matching against known column name patterns.
    Returns: {schema_field_name: source_column_name}
    """
    mapping = {}
    used_cols = set()
    
    for file_col in columns:
        # Try exact lowercase match (no spaces/underscores)
        normalized = file_col.lower().replace(' ', '').replace('_', '')
        if normalized in POS_COLUMN_MAP_LOWER and POS_COLUMN_MAP_LOWER[normalized] not in mapping:
            mapping[POS_COLUMN_MAP_LOWER[normalized]] = file_col
            used_cols.add(file_col)
        else:
            # Try partial match with lowercase
            col_lower = file_col.lower()
            for key, field in POS_COLUMN_MAP_LOWER.items():
                if field not in mapping and key in col_lower.replace(' ', '').replace('_', ''):
                    mapping[field] = file_col
                    used_cols.add(file_col)
                    break
    
    return mapping


class ImportService:
    """Service for handling CSV/Excel imports."""
    
    SUPPORTED_EXTENSIONS = {'.csv', '.xlsx', '.xls'}
    MAX_PREVIEW_ROWS = 10
    
    def __init__(self, db, company_id: uuid.UUID, user_id: uuid.UUID = None):
        self.db = db
        self.company_id = company_id
        self.user_id = user_id
        self._category_cache: dict[str, uuid.UUID] = {}
    
    def read_file(self, file_path: Path) -> pd.DataFrame:
        """Read CSV or Excel file into DataFrame."""
        ext = file_path.suffix.lower()
        
        if ext == '.csv':
            return pd.read_csv(file_path)
        elif ext in {'.xlsx', '.xls'}:
            return pd.read_excel(file_path)
        else:
            raise ValueError(f"Unsupported file type: {ext}")
    
    def validate_file(
        self,
        df: pd.DataFrame,
        mapping: ColumnMapping
    ) -> dict[str, Any]:
        """
        Validate file data and return validation results.
        Only occurred_at and amount are strictly required.
        """
        results = {
            "total_rows": len(df),
            "valid_rows": 0,
            "error_rows": 0,
            "duplicate_rows": 0,
            "preview": [],
            "errors": [],
        }
        
        # Check required columns exist (only date + amount)
        required_cols = [mapping.occurred_at, mapping.amount]
        missing_cols = [col for col in required_cols if col and col not in df.columns]
        if missing_cols:
            results["errors"].append({
                "row": 0,
                "message": f"Missing required columns: {missing_cols}"
            })
            return results
        
        # Check type column if mapped
        has_type_col = mapping.type and mapping.type in df.columns
        
        # Load existing dedup hashes for company
        existing_hashes = set(
            h[0] for h in self.db.query(Transaction.dedup_hash).filter(
                Transaction.company_id == self.company_id
            ).all()
        )
        
        # Process each row
        for idx, row in df.iterrows():
            row_num = idx + 2  # Excel row number (1-indexed + header)
            row_errors = []
            
            # Parse and validate date
            try:
                occurred_at = pd.to_datetime(row[mapping.occurred_at])
                if pd.isna(occurred_at):
                    row_errors.append("Invalid date")
            except Exception:
                row_errors.append("Invalid date format")
                occurred_at = None
            
            # Parse and validate amount
            try:
                raw_amount = Decimal(str(row[mapping.amount]))
                if raw_amount == 0:
                    row_errors.append("Amount cannot be zero")
                amount = abs(raw_amount) if raw_amount else None
            except (InvalidOperation, ValueError):
                row_errors.append("Invalid amount")
                amount = None
                raw_amount = None
            
            # Validate type (optional — default to income)
            if has_type_col:
                raw_type = str(row[mapping.type]).lower().strip()
                if raw_type in ['income', 'expense']:
                    tx_type = raw_type
                elif raw_type in ['รายรับ', 'รายได้', 'ขาย', 'sales']:
                    tx_type = 'income'
                elif raw_type in ['รายจ่าย', 'ค่าใช้จ่าย', 'ซื้อ', 'cost']:
                    tx_type = 'expense'
                else:
                    tx_type = 'expense' if raw_amount and raw_amount < 0 else 'income'
            elif raw_amount and raw_amount < 0:
                tx_type = 'expense'
            else:
                tx_type = "income"
            
            # Check for duplicate
            if occurred_at and amount:
                channel = str(row.get(mapping.channel, "")) if mapping.channel and mapping.channel in df.columns else None
                dedup_hash = Transaction.compute_dedup_hash(
                    company_id=str(self.company_id),
                    occurred_at=str(occurred_at),
                    amount=str(amount),
                    type=tx_type,
                    channel=channel,
                )
                if dedup_hash in existing_hashes:
                    results["duplicate_rows"] += 1
                    row_errors.append("Duplicate transaction")
            
            if row_errors:
                results["error_rows"] += 1
                results["errors"].append({
                    "row": row_num,
                    "message": "; ".join(row_errors),
                    "data": {k: str(v) for k, v in row.to_dict().items()},
                })
            else:
                results["valid_rows"] += 1
            
            # Build preview
            if len(results["preview"]) < self.MAX_PREVIEW_ROWS:
                results["preview"].append({
                    "row": row_num,
                    "occurred_at": str(occurred_at) if occurred_at else None,
                    "type": tx_type,
                    "amount": str(amount) if amount else None,
                    "category": str(row.get(mapping.category)) if mapping.category and mapping.category in df.columns else None,
                    "channel": str(row.get(mapping.channel)) if mapping.channel and mapping.channel in df.columns else None,
                    "note": str(row.get(mapping.note)) if mapping.note and mapping.note in df.columns else None,
                    "valid": len(row_errors) == 0,
                    "errors": row_errors,
                })
        
        return results
    
    def _get_or_create_category(self, name: str) -> uuid.UUID | None:
        """Get or create category by name."""
        if not name or pd.isna(name):
            return None
        
        name = str(name).strip()
        if not name:
            return None
        
        # Check cache
        if name in self._category_cache:
            return self._category_cache[name]
        
        # Query database
        category = self.db.query(Category).filter(
            Category.company_id == self.company_id,
            Category.name == name,
        ).first()
        
        if not category:
            # Create new category
            category = Category(
                company_id=self.company_id,
                name=name,
                type="both",  # Auto-created categories are for both
            )
            self.db.add(category)
            self.db.flush()
        
        self._category_cache[name] = category.id
        return category.id
    
    def import_data(
        self,
        df: pd.DataFrame,
        mapping: ColumnMapping,
        import_log_id: uuid.UUID,
        is_pos_import: bool = False
    ) -> dict[str, int]:
        """
        Import data from DataFrame into transactions.
        Returns counts of success/error/duplicate rows.
        """
        stats = {
            "total": len(df),
            "success": 0,
            "error": 0,
            "duplicate": 0,
            "new_products": set(),  # Track new product names
        }
        
        # Load existing dedup hashes
        existing_hashes = set(
            h[0] for h in self.db.query(Transaction.dedup_hash).filter(
                Transaction.company_id == self.company_id
            ).all()
        )
        
        # Load existing product names for this company
        existing_products = set(
            p[0].lower().strip() for p in self.db.query(Transaction.product_name).filter(
                Transaction.company_id == self.company_id,
                Transaction.product_name.isnot(None)
            ).distinct().all() if p[0]
        )
        
        # Check if type column is mapped
        has_type_col = mapping.type and mapping.type in df.columns
        
        print(f"[DEBUG] Total rows to import: {len(df)}")
        print(f"[DEBUG] Existing hashes count: {len(existing_hashes)}")
        print(f"[DEBUG] Is POS import: {is_pos_import}")
        print(f"[DEBUG] Has type column: {has_type_col}")
        
        for idx, row in df.iterrows():
            row_num = idx + 2
            
            try:
                # Parse date
                occurred_at = pd.to_datetime(row[mapping.occurred_at])
                if pd.isna(occurred_at):
                    raise ValueError("Invalid date")
                
                # Make timezone aware
                if occurred_at.tzinfo is None:
                    occurred_at = occurred_at.replace(tzinfo=timezone.utc)
                
                # Parse amount (allow negative for expenses)
                raw_amount = Decimal(str(row[mapping.amount]))
                if raw_amount == 0:
                    raise ValueError("Amount cannot be zero")
                
                # Parse type — flexible handling
                if has_type_col:
                    # Read actual type from column, even for POS imports
                    raw_type = str(row[mapping.type]).lower().strip()
                    if raw_type in ['income', 'expense']:
                        tx_type = raw_type
                    elif raw_type in ['รายรับ', 'รายได้', 'ขาย', 'sales']:
                        tx_type = 'income'
                    elif raw_type in ['รายจ่าย', 'ค่าใช้จ่าย', 'ซื้อ', 'cost', 'expense']:
                        tx_type = 'expense'
                    else:
                        # If type value is unrecognized, infer from amount sign
                        tx_type = 'expense' if raw_amount < 0 else 'income'
                elif raw_amount < 0:
                    # No type column but negative amount = expense
                    tx_type = 'expense'
                else:
                    tx_type = 'income'
                
                # Always store positive amount, type determines direction
                amount = abs(raw_amount)
                
                # Optional fields
                channel = None
                if mapping.channel and mapping.channel in df.columns:
                    channel = str(row[mapping.channel]) if pd.notna(row[mapping.channel]) else None
                
                note = None
                if mapping.note and mapping.note in df.columns:
                    note = str(row[mapping.note]) if pd.notna(row[mapping.note]) else None
                
                # Category (for linking to categories table)
                category_id = None
                category_name = None
                if mapping.category and mapping.category in df.columns:
                    cat_val = row[mapping.category]
                    if pd.notna(cat_val):
                        category_name = str(cat_val).strip()
                        category_id = self._get_or_create_category(category_name)
                
                # Product name
                product_name = None
                if mapping.product_name and mapping.product_name in df.columns:
                    val = row[mapping.product_name]
                    product_name = ' '.join(str(val).strip().split()) if pd.notna(val) else None
                    
                    # Track new products
                    if product_name and product_name.lower().strip() not in existing_products:
                        stats["new_products"].add(product_name)
                        existing_products.add(product_name.lower().strip())
                
                # POS-specific fields
                receipt_no = None
                if mapping.receipt_no and mapping.receipt_no in df.columns:
                    val = row[mapping.receipt_no]
                    receipt_no = str(val).strip() if pd.notna(val) else None
                
                external_txn_id = None
                if mapping.external_txn_id and mapping.external_txn_id in df.columns:
                    val = row[mapping.external_txn_id]
                    external_txn_id = str(val).strip() if pd.notna(val) else None
                
                qty = None
                if mapping.qty and mapping.qty in df.columns:
                    val = row[mapping.qty]
                    qty = Decimal(str(val)) if pd.notna(val) else None
                
                unit_price = None
                if mapping.unit_price and mapping.unit_price in df.columns:
                    val = row[mapping.unit_price]
                    unit_price = Decimal(str(val)) if pd.notna(val) else None
                
                discount = Decimal('0')
                if mapping.discount and mapping.discount in df.columns:
                    val = row[mapping.discount]
                    discount = Decimal(str(val)) if pd.notna(val) else Decimal('0')
                
                cogs = None
                if mapping.cogs and mapping.cogs in df.columns:
                    val = row[mapping.cogs]
                    cogs = Decimal(str(val)) if pd.notna(val) else None
                
                gross_profit = None
                if mapping.gross_profit and mapping.gross_profit in df.columns:
                    val = row[mapping.gross_profit]
                    gross_profit = Decimal(str(val)) if pd.notna(val) else None
                
                payment_method = None
                if mapping.payment_method and mapping.payment_method in df.columns:
                    val = row[mapping.payment_method]
                    payment_method = str(val).strip() if pd.notna(val) else None
                
                order_type = None
                if mapping.order_type and mapping.order_type in df.columns:
                    val = row[mapping.order_type]
                    order_type = str(val).strip() if pd.notna(val) else None
                
                cashier = None
                if mapping.cashier and mapping.cashier in df.columns:
                    val = row[mapping.cashier]
                    cashier = str(val).strip() if pd.notna(val) else None
                
                table_no = None
                if mapping.table_no and mapping.table_no in df.columns:
                    val = row[mapping.table_no]
                    table_no = str(val).strip() if pd.notna(val) else None
                
                # Custom field data
                custom_data = None
                if mapping.custom_field_mapping:
                    custom_data = {}
                    for field_key, col_name in mapping.custom_field_mapping.items():
                        if col_name in df.columns:
                            val = row[col_name]
                            custom_data[field_key] = str(val) if pd.notna(val) else None
                
                # Compute dedup hash (enhanced for POS imports)
                dedup_hash = Transaction.compute_dedup_hash(
                    company_id=str(self.company_id),
                    occurred_at=str(occurred_at),
                    amount=str(amount),
                    type=tx_type,
                    channel=channel,
                    external_txn_id=external_txn_id,
                    receipt_no=receipt_no,
                    product_name=product_name,
                    qty=str(qty) if qty else None,
                )
                
                # Check duplicate
                if dedup_hash in existing_hashes:
                    stats["duplicate"] += 1
                    continue
                
                # Determine source
                source = TransactionSource.POS_IMPORT if is_pos_import else TransactionSource.CSV_IMPORT
                
                # Create transaction
                transaction = Transaction(
                    company_id=self.company_id,
                    occurred_at=occurred_at,
                    type=TransactionType(tx_type),
                    amount=amount,
                    category_id=category_id,
                    category_name=category_name,
                    channel=channel,
                    note=note,
                    product_name=product_name,
                    source=source,
                    dedup_hash=dedup_hash,
                    created_by=self.user_id,
                    import_id=import_log_id,
                    # POS fields
                    receipt_no=receipt_no,
                    external_txn_id=external_txn_id,
                    qty=qty,
                    unit_price=unit_price,
                    discount=discount,
                    cogs=cogs,
                    gross_profit=gross_profit,
                    payment_method=payment_method,
                    order_type=order_type,
                    cashier=cashier,
                    table_no=table_no,
                    custom_data=custom_data if custom_data else None,
                )
                
                self.db.add(transaction)
                existing_hashes.add(dedup_hash)
                stats["success"] += 1
                
            except Exception as e:
                stats["error"] += 1
                
                # Log error
                import_error = ImportError(
                    import_id=import_log_id,
                    row_number=row_num,
                    error_message=str(e),
                    row_data=json.dumps(row.to_dict(), default=str),
                )
                self.db.add(import_error)
        
        self.db.commit()
        
        # Convert new_products set to count for return
        stats["new_products_count"] = len(stats["new_products"])
        stats["new_products"] = list(stats["new_products"])[:20]  # Limit to first 20 for display
        
        return stats

    def get_history(self, limit: int = 20) -> list[ImportLog]:
        """Get import history for company."""
        return self.db.query(ImportLog).filter(
            ImportLog.company_id == self.company_id
        ).order_by(ImportLog.created_at.desc()).limit(limit).all()

    def rollback_import(self, import_id: uuid.UUID) -> bool:
        """
        Rollback an import: delete transactions and mark log as rolled back.
        Returns True if successful.
        """
        # Get import log
        import_log = self.db.query(ImportLog).filter(
            ImportLog.id == import_id,
            ImportLog.company_id == self.company_id
        ).first()
        
        if not import_log:
            return False
            
        if import_log.status == ImportStatus.ROLLED_BACK:
            return True # Already done
            
        # Delete transactions associated with this import
        deleted_count = self.db.query(Transaction).filter(
            Transaction.import_id == import_id,
            Transaction.company_id == self.company_id
        ).delete()
        
        # Update log status
        import_log.status = ImportStatus.ROLLED_BACK
        
        self.db.commit()
        return True
