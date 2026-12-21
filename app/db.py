import sqlite3
from contextlib import contextmanager
from .config import DATABASE_PATH

@contextmanager
def connection():
    con=sqlite3.connect(DATABASE_PATH,timeout=30)
    con.row_factory=sqlite3.Row
    try:
        yield con
        con.commit()
    finally: con.close()

def init_db():
    with connection() as c:
        c.execute("PRAGMA journal_mode=WAL")
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(user_id INTEGER PRIMARY KEY,username TEXT,first_name TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,kind TEXT NOT NULL,item TEXT NOT NULL,amount REAL NOT NULL,currency TEXT NOT NULL,provider TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'pending',invoice_id TEXT,pay_url TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP,paid_at TEXT);
        CREATE TABLE IF NOT EXISTS subscriptions(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,plan TEXT NOT NULL,expires_at TEXT NOT NULL,access_key TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS course_purchases(id INTEGER PRIMARY KEY AUTOINCREMENT,order_id INTEGER NOT NULL UNIQUE,user_id INTEGER NOT NULL,course_key TEXT NOT NULL,course_title TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP,delivery_status TEXT NOT NULL DEFAULT 'awaiting_delivery');
        CREATE TABLE IF NOT EXISTS webhook_events(id INTEGER PRIMARY KEY AUTOINCREMENT,provider TEXT NOT NULL,body TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        """)

def save_user(u):
    with connection() as c:
        c.execute("INSERT INTO users(user_id,username,first_name) VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE SET username=excluded.username,first_name=excluded.first_name",(u.id,u.username,u.first_name))
def create_order(user_id,kind,item,amount,currency,provider):
    with connection() as c:
        cur=c.execute("INSERT INTO orders(user_id,kind,item,amount,currency,provider) VALUES(?,?,?,?,?,?)",(user_id,kind,item,amount,currency,provider))
        return cur.lastrowid
def get_order(order_id):
    with connection() as c: return c.execute("SELECT * FROM orders WHERE id=?",(order_id,)).fetchone()
def set_invoice(order_id,invoice_id,url):
    with connection() as c: c.execute("UPDATE orders SET invoice_id=?,pay_url=? WHERE id=?",(str(invoice_id),url,order_id))
def set_status(order_id,status):
    with connection() as c: c.execute("UPDATE orders SET status=?,paid_at=CASE WHEN ?='paid' THEN CURRENT_TIMESTAMP ELSE paid_at END WHERE id=?",(status,status,order_id))
def create_subscription(user_id,plan,days,key):
    with connection() as c: c.execute("INSERT INTO subscriptions(user_id,plan,expires_at,access_key) VALUES(?,?,datetime('now',?),?)",(user_id,plan,f"+{days} days",key))
def get_subscriptions(user_id):
    with connection() as c: return c.execute("SELECT * FROM subscriptions WHERE user_id=? ORDER BY id DESC",(user_id,)).fetchall()
def recent_orders(limit=25):
    with connection() as c: return c.execute("SELECT * FROM orders ORDER BY id DESC LIMIT ?",(limit,)).fetchall()
def recent_users(limit=30):
    with connection() as c: return c.execute("SELECT * FROM users ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
def statistics():
    with connection() as c:
        return (c.execute("SELECT COUNT(*) FROM users").fetchone()[0],c.execute("SELECT COUNT(*) FROM orders").fetchone()[0],c.execute("SELECT COUNT(*) FROM orders WHERE status='paid'").fetchone()[0],c.execute("SELECT COALESCE(SUM(amount),0) FROM orders WHERE status='paid'").fetchone()[0])
def log_webhook(provider,body):
    with connection() as c: c.execute("INSERT INTO webhook_events(provider,body) VALUES(?,?)",(provider,body))

def create_course_purchase(order_id,user_id,course_key,course_title):
    with connection() as c:
        c.execute("INSERT OR IGNORE INTO course_purchases(order_id,user_id,course_key,course_title) VALUES(?,?,?,?)",(order_id,user_id,course_key,course_title))
def get_course_purchases(user_id):
    with connection() as c:
        return c.execute("SELECT * FROM course_purchases WHERE user_id=? ORDER BY id DESC",(user_id,)).fetchall()

def set_course_delivery_status(order_id,status):
    with connection() as c:
        c.execute("UPDATE course_purchases SET delivery_status=? WHERE order_id=?",(status,order_id))
