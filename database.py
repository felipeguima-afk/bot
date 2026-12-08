import sqlite3
from contextlib import contextmanager
from config import DB_PATH

def init_db():
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS guild_config (
            guild_id INTEGER PRIMARY KEY,
            support_role_id INTEGER,
            category_id INTEGER,
            closed_category_id INTEGER,
            log_channel_id INTEGER,
            transcript_channel_id INTEGER,
            panel_channel_id INTEGER,
            welcome_message TEXT DEFAULT 'Explique sua solicitação.',
            ticket_counter INTEGER DEFAULT 0,
            max_open_per_user INTEGER DEFAULT 1,
            cooldown_seconds INTEGER DEFAULT 30,
            auto_close_hours INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            channel_id INTEGER UNIQUE NOT NULL,
            user_id INTEGER NOT NULL,
            ticket_number INTEGER NOT NULL,
            ticket_type TEXT NOT NULL,
            priority TEXT DEFAULT 'Normal',
            status TEXT DEFAULT 'open',
            claimed_by INTEGER,
            created_at TEXT NOT NULL,
            closed_at TEXT,
            closed_by INTEGER,
            close_reason TEXT
        );
        CREATE TABLE IF NOT EXISTS blacklist (
            guild_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            reason TEXT,
            created_at TEXT NOT NULL,
            PRIMARY KEY(guild_id,user_id)
        );
        CREATE TABLE IF NOT EXISTS ratings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_id INTEGER NOT NULL,
            guild_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            stars INTEGER NOT NULL,
            comment TEXT,
            created_at TEXT NOT NULL
        );
        """)

@contextmanager
def get_db():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    try:
        yield db
        db.commit()
    finally:
        db.close()

def ensure_guild(guild_id):
    with get_db() as db:
        db.execute("INSERT OR IGNORE INTO guild_config(guild_id) VALUES(?)", (guild_id,))

def get_config(guild_id):
    ensure_guild(guild_id)
    with get_db() as db:
        return db.execute("SELECT * FROM guild_config WHERE guild_id=?", (guild_id,)).fetchone()

def set_config(guild_id, field, value):
    allowed = {"support_role_id","category_id","closed_category_id","log_channel_id",
               "transcript_channel_id","panel_channel_id","welcome_message",
               "max_open_per_user","cooldown_seconds","auto_close_hours"}
    if field not in allowed:
        raise ValueError("Campo inválido")
    ensure_guild(guild_id)
    with get_db() as db:
        db.execute(f"UPDATE guild_config SET {field}=? WHERE guild_id=?", (value,guild_id))

def next_ticket_number(guild_id):
    ensure_guild(guild_id)
    with get_db() as db:
        row = db.execute("SELECT ticket_counter FROM guild_config WHERE guild_id=?", (guild_id,)).fetchone()
        n = (row["ticket_counter"] or 0) + 1
        db.execute("UPDATE guild_config SET ticket_counter=? WHERE guild_id=?", (n,guild_id))
        return n

def create_ticket(guild_id, channel_id, user_id, number, ticket_type, created_at):
    with get_db() as db:
        db.execute("""INSERT INTO tickets
        (guild_id,channel_id,user_id,ticket_number,ticket_type,created_at)
        VALUES(?,?,?,?,?,?)""",(guild_id,channel_id,user_id,number,ticket_type,created_at))

def get_ticket(channel_id):
    with get_db() as db:
        return db.execute("SELECT * FROM tickets WHERE channel_id=?",(channel_id,)).fetchone()

def update_ticket(channel_id, **fields):
    allowed={"priority","status","claimed_by","closed_at","closed_by","close_reason","ticket_type"}
    fields={k:v for k,v in fields.items() if k in allowed}
    if not fields: return
    sql=", ".join(f"{k}=?" for k in fields)
    with get_db() as db:
        db.execute(f"UPDATE tickets SET {sql} WHERE channel_id=?",
                   (*fields.values(),channel_id))

def open_tickets_for_user(guild_id,user_id):
    with get_db() as db:
        return db.execute("""SELECT * FROM tickets
        WHERE guild_id=? AND user_id=? AND status='open'""",(guild_id,user_id)).fetchall()

def ticket_stats(guild_id):
    with get_db() as db:
        total=db.execute("SELECT COUNT(*) c FROM tickets WHERE guild_id=?",(guild_id,)).fetchone()["c"]
        op=db.execute("SELECT COUNT(*) c FROM tickets WHERE guild_id=? AND status='open'",(guild_id,)).fetchone()["c"]
        cl=db.execute("SELECT COUNT(*) c FROM tickets WHERE guild_id=? AND status='closed'",(guild_id,)).fetchone()["c"]
        avg=db.execute("SELECT AVG(stars) a FROM ratings WHERE guild_id=?",(guild_id,)).fetchone()["a"]
        return total,op,cl,avg

def blacklist_add(guild_id,user_id,reason,created_at):
    with get_db() as db:
        db.execute("""INSERT OR REPLACE INTO blacklist(guild_id,user_id,reason,created_at)
        VALUES(?,?,?,?)""",(guild_id,user_id,reason,created_at))

def blacklist_remove(guild_id,user_id):
    with get_db() as db:
        db.execute("DELETE FROM blacklist WHERE guild_id=? AND user_id=?",(guild_id,user_id))

def is_blacklisted(guild_id,user_id):
    with get_db() as db:
        return db.execute("SELECT 1 FROM blacklist WHERE guild_id=? AND user_id=?",
                          (guild_id,user_id)).fetchone() is not None

def blacklist_list(guild_id):
    with get_db() as db:
        return db.execute("SELECT * FROM blacklist WHERE guild_id=? ORDER BY created_at DESC",
                          (guild_id,)).fetchall()
