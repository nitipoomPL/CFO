import sqlite3
conn = sqlite3.connect('aicfo.db')
c = conn.cursor()

c.execute('SELECT COUNT(*) FROM transactions')
before = c.fetchone()[0]

c.execute('DELETE FROM transactions')
c.execute('DELETE FROM import_logs')
conn.commit()

c.execute('SELECT COUNT(*) FROM transactions')
after = c.fetchone()[0]

print(f'Deleted {before} transactions. Remaining: {after}')
conn.close()
