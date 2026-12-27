import os, sqlite3, json
from contextlib import contextmanager
DB_PATH=os.getenv('DB_PATH','dellivery.db')

def init_db():
    with sqlite3.connect(DB_PATH) as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS conversations(id TEXT PRIMARY KEY, awb TEXT NOT NULL, language TEXT, status TEXT DEFAULT 'active', outcome TEXT, customer_name TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP, opted_out INTEGER DEFAULT 0, takeover INTEGER DEFAULT 0, reminder_sent INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT, sender TEXT, text TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT, awb TEXT, conversation_id TEXT, event_type TEXT, detail TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS writebacks(idempotency_key TEXT PRIMARY KEY, awb TEXT, action TEXT, result TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        ''')
@contextmanager
def conn():
    c=sqlite3.connect(DB_PATH); c.row_factory=sqlite3.Row
    try: yield c; c.commit()
    finally: c.close()
def rowdict(r): return dict(r) if r else None
