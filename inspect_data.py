"""
Inspect most recent transactions to check dates.
"""
import sys
sys.path.insert(0, '.')

from app.database import SessionLocal
from app.models import Transaction
from sqlalchemy import desc

def main():
    db = SessionLocal()
    try:
        txs = db.query(Transaction).order_by(desc(Transaction.occurred_at)).limit(5).all()
        print(f"Found {len(txs)} transactions.")
        for t in txs:
            print(f"Date: {t.occurred_at} | Amount: {t.amount} | Desc: {t.note}")
            
    finally:
        db.close()

if __name__ == "__main__":
    main()
