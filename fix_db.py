"""Fix: Add missing POS columns to transactions table."""
import sqlite3

conn = sqlite3.connect('aicfo.db')
cursor = conn.cursor()

# Get existing columns
cursor.execute('PRAGMA table_info(transactions)')
existing = {row[1] for row in cursor.fetchall()}
print('Existing columns:', sorted(existing))

# Columns to add
new_cols = {
    'receipt_no': 'VARCHAR(100)',
    'external_txn_id': 'VARCHAR(100)',
    'qty': 'NUMERIC(10,2)',
    'unit_price': 'NUMERIC(10,2)',
    'discount': 'NUMERIC(10,2) DEFAULT 0',
    'cogs': 'NUMERIC(10,2)',
    'gross_profit': 'NUMERIC(10,2)',
    'payment_method': 'VARCHAR(50)',
    'order_type': 'VARCHAR(50)',
    'cashier': 'VARCHAR(100)',
    'table_no': 'VARCHAR(20)',
    'category_name': 'VARCHAR(100)',
    'custom_data': 'JSON',
}

added = []
for col, dtype in new_cols.items():
    if col not in existing:
        try:
            cursor.execute(f'ALTER TABLE transactions ADD COLUMN {col} {dtype}')
            added.append(col)
        except Exception as e:
            print(f'Skip {col}: {e}')

conn.commit()
conn.close()
print(f'\nAdded {len(added)} columns: {added}')
print('Done! You can now restart the backend.')
