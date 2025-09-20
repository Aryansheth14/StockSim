import os
import random
from datetime import datetime, timedelta, date
from decimal import Decimal
from typing import Any, Dict, Iterable, Optional, Tuple, List

from dotenv import load_dotenv
import sqlite3

# Load .env so env vars are available even if app didn't load yet
load_dotenv()


def _get_sqlite_path() -> str:
    # Default DB file in project root
    return os.path.join(os.getcwd(), os.getenv("SQLITE_PATH", "stocksim.db"))


def get_db_connection() -> sqlite3.Connection:
    path = _get_sqlite_path()
    conn = sqlite3.connect(path, detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    return conn


# ============ Schema management ============

def ensure_database_and_schema() -> None:
    """Ensure the SQLite database file exists and schema is applied."""
    path = _get_sqlite_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path)
    try:
        cur = conn.cursor()
        # Users table
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                username TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                balance NUMERIC NOT NULL DEFAULT 0.00,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        # Transactions table
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                symbol TEXT NOT NULL,
                shares INTEGER NOT NULL,
                price NUMERIC NOT NULL,
                trade_type TEXT NOT NULL CHECK (trade_type IN ('BUY','SELL')),
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """
        )
        cur.execute("CREATE INDEX IF NOT EXISTS idx_user_symbol ON transactions(user_id, symbol)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_user_created_at ON transactions(user_id, created_at)")
        # Prices (OHLCV) table
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                ts DATETIME NOT NULL,
                open NUMERIC NOT NULL,
                high NUMERIC NOT NULL,
                low NUMERIC NOT NULL,
                close NUMERIC NOT NULL,
                volume INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        cur.execute("CREATE INDEX IF NOT EXISTS idx_prices_symbol_ts ON prices(symbol, ts)")
        conn.commit()
    finally:
        conn.close()

    # Seed default symbols if prices table is empty
    _seed_defaults_if_needed()


# ============ SQL helpers ============

def _prepare_sql(query: str) -> str:
    # Convert MySQL-style %s placeholders to SQLite ? placeholders, and drop FOR UPDATE
    q = query.replace("%s", "?")
    q = q.replace(" FOR UPDATE", "")
    return q


# ============ Data helpers ============

def fetch_one(query: str, params: Tuple[Any, ...]) -> Optional[Dict[str, Any]]:
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(_prepare_sql(query), params)
        row = cur.fetchone()
        return dict(row) if row is not None else None
    finally:
        conn.close()


def fetch_all(query: str, params: Tuple[Any, ...]) -> Iterable[Dict[str, Any]]:
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(_prepare_sql(query), params)
        rows = cur.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def execute(query: str, params: Tuple[Any, ...]) -> int:
    """Execute a write query and return lastrowid if available."""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(_prepare_sql(query), params)
        conn.commit()
        return int(cur.lastrowid or 0)
    finally:
        conn.close()


# ============ Domain helpers ============

def perform_trade(user_id: int, symbol: str, shares: int, trade_type: str, price: Decimal):
    conn = get_db_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")  # acquire write lock early
        cur = conn.cursor()
        # Fetch user
        cur.execute("SELECT id, balance FROM users WHERE id=?", (user_id,))
        user_row = cur.fetchone()
        if not user_row:
            conn.rollback()
            return False, "User not found"
        balance = Decimal(str(user_row[1]))
        if trade_type == "BUY":
            total_cost = (price * Decimal(shares)).quantize(Decimal("0.01"))
            if balance < total_cost:
                conn.rollback()
                return False, "Insufficient balance"
            cur.execute(
                "INSERT INTO transactions (user_id, symbol, shares, price, trade_type) VALUES (?, ?, ?, ?, 'BUY')",
                (user_id, symbol, shares, str(price)),
            )
            cur.execute("UPDATE users SET balance = balance - ? WHERE id=?", (str(total_cost), user_id))
        else:  # SELL
            cur.execute(
                """
                SELECT COALESCE(SUM(CASE WHEN trade_type='BUY' THEN shares ELSE -shares END), 0) AS net
                FROM transactions
                WHERE user_id=? AND symbol=?
                """,
                (user_id, symbol),
            )
            net_row = cur.fetchone()
            net_shares = int(net_row[0]) if net_row and net_row[0] is not None else 0
            if net_shares < shares:
                conn.rollback()
                return False, "Insufficient shares to sell"
            total_proceeds = (price * Decimal(shares)).quantize(Decimal("0.01"))
            cur.execute(
                "INSERT INTO transactions (user_id, symbol, shares, price, trade_type) VALUES (?, ?, ?, ?, 'SELL')",
                (user_id, symbol, shares, str(price)),
            )
            cur.execute("UPDATE users SET balance = balance + ? WHERE id=?", (str(total_proceeds), user_id))
        conn.commit()
        return True, "OK"
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        return False, "Trade failed"
    finally:
        conn.close()


# ============ Price helpers (charts) ============

def _seed_defaults_if_needed() -> None:
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(1) FROM prices")
        count = cur.fetchone()[0]
        if int(count or 0) > 0:
            return
    finally:
        conn.close()
    # Seed a set of popular symbols
    for sym, start in [("AAPL", 175.0), ("GOOG", 150.0), ("MSFT", 360.0), ("TSLA", 220.0), ("AMZN", 140.0)]:
        seed_symbol_prices_if_missing(sym, 365, Decimal(str(start)))


def seed_symbol_prices_if_missing(symbol: str, num_days: int = 365, start_price: Optional[Decimal] = None) -> None:
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(1) FROM prices WHERE symbol=?", (symbol.upper(),))
        count = cur.fetchone()[0]
        if int(count or 0) > 0:
            return
    finally:
        conn.close()
    seed_symbol_prices(symbol, num_days=num_days, start_price=start_price)


def seed_symbol_prices(symbol: str, num_days: int = 365, start_price: Optional[Decimal] = None) -> None:
    s = symbol.upper().strip()
    if not s:
        return
    if start_price is None:
        start_price = Decimal("100.00")
    today = datetime.utcnow().date()
    start_date = today - timedelta(days=num_days)
    price = Decimal(start_price)
    rows: List[Tuple[str, str, str, str, str, int]] = []
    rng = random.Random(s)  # deterministic per symbol
    for i in range(num_days + 1):
        d = start_date + timedelta(days=i)
        # daily return -3%..+3%
        pct = Decimal(str(rng.uniform(-0.03, 0.03)))
        open_p = price
        close_p = (price * (Decimal("1.0") + pct)).quantize(Decimal("0.01"))
        high_p = max(open_p, close_p) * (Decimal("1.0") + Decimal(str(rng.uniform(0.0, 0.01))))
        low_p = min(open_p, close_p) * (Decimal("1.0") - Decimal(str(rng.uniform(0.0, 0.01))))
        high_p = high_p.quantize(Decimal("0.01"))
        low_p = low_p.quantize(Decimal("0.01"))
        volume = int(rng.uniform(1_000_000, 10_000_000))
        rows.append((s, d.isoformat(), str(open_p), str(high_p), str(low_p), str(close_p), volume))
        price = close_p
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.executemany(
            "INSERT INTO prices (symbol, ts, open, high, low, close, volume) VALUES (?, ?, ?, ?, ?, ?, ?)",
            rows,
        )
        conn.commit()
    finally:
        conn.close()


def _maybe_step_price(symbol: str) -> None:
    """Simulate a new daily candle if last row is before today, to make price move over time."""
    s = symbol.upper().strip()
    today_str = date.today().isoformat()
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT ts, close FROM prices WHERE symbol=? ORDER BY ts DESC LIMIT 1", (s,))
        row = cur.fetchone()
        if not row:
            return
        last_ts, last_close = row[0], Decimal(str(row[1]))
        if str(last_ts) >= today_str:
            return  # already have today
        rng = random.Random(f"{s}-{today_str}")
        open_p = last_close
        pct = Decimal(str(rng.uniform(-0.02, 0.02)))
        close_p = (open_p * (Decimal("1.0") + pct)).quantize(Decimal("0.01"))
        high_p = max(open_p, close_p) * (Decimal("1.0") + Decimal(str(rng.uniform(0.0, 0.01))))
        low_p = min(open_p, close_p) * (Decimal("1.0") - Decimal(str(rng.uniform(0.0, 0.01))))
        high_p = high_p.quantize(Decimal("0.01"))
        low_p = low_p.quantize(Decimal("0.01"))
        volume = int(rng.uniform(1_000_000, 10_000_000))
        cur.execute(
            "INSERT INTO prices (symbol, ts, open, high, low, close, volume) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (s, today_str, str(open_p), str(high_p), str(low_p), str(close_p), volume),
        )
        conn.commit()
    finally:
        conn.close()


def get_prices_last_year(symbol: str) -> List[Dict[str, Any]]:
    s = symbol.upper().strip()
    _maybe_step_price(s)
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT ts, open, high, low, close, volume FROM prices WHERE symbol=? ORDER BY ts ASC",
            (s,),
        )
        rows = cur.fetchall()
        return [
            {
                "ts": r[0],
                "open": float(r[1]),
                "high": float(r[2]),
                "low": float(r[3]),
                "close": float(r[4]),
                "volume": int(r[5]),
            }
            for r in rows
        ]
    finally:
        conn.close()


def get_latest_close(symbol: str) -> Optional[Decimal]:
    s = symbol.upper().strip()
    _maybe_step_price(s)
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT close FROM prices WHERE symbol=? ORDER BY ts DESC LIMIT 1",
            (s,),
        )
        row = cur.fetchone()
        if not row:
            return None
        return Decimal(str(row[0]))
    finally:
        conn.close()
