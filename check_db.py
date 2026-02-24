import sqlite3
conn = sqlite3.connect('aicfo.db')
c = conn.cursor()

c.execute('SELECT COUNT(*) FROM transactions')
print(f'Total: {c.fetchone()[0]}')

c.execute('SELECT source, COUNT(*), ROUND(SUM(amount),2) FROM transactions GROUP BY source')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]} rows, total={r[2]}')

c.execute('SELECT type, COUNT(*), ROUND(SUM(amount),2) FROM transactions GROUP BY type')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]} rows, total={r[2]}')

conn.close()
