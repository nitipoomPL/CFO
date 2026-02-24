"""
Cleanup orphan transactions that have no import_id
These are from imports before the import_id column was added
"""
import sys
import os
sys.path.append(os.getcwd())

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Transaction
from app.config import get_settings

def cleanup():
    settings = get_settings()
    print(f"Using DB: {settings.database_url}")
    
    engine = create_engine(settings.database_url)
    Session = sessionmaker(bind=engine)
    db = Session()
    
    try:
        # Count transactions without import_id
        count = db.query(Transaction).filter(
            Transaction.import_id == None,
            Transaction.source == "csv_import"  # Only cleanup CSV imports
        ).count()
        
        print(f"Found {count} orphan transactions (CSV imports without import_id)")
        
        if count > 0:
            confirm = input(f"Delete all {count} orphan transactions? (yes/no): ")
            if confirm.lower() == "yes":
                deleted = db.query(Transaction).filter(
                    Transaction.import_id == None,
                    Transaction.source == "csv_import"
                ).delete()
                db.commit()
                print(f"Deleted {deleted} transactions")
            else:
                print("Cancelled")
        else:
            print("No orphan transactions found")
            
    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    cleanup()
