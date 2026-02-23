"""
database.py - Handles all data storage using SQLite.
SQLite is a file-based database — no server setup needed. Perfect for beginners.
The spending.db file is created automatically when the app first runs.
"""

import sqlite3
from datetime import datetime, timedelta

DB_FILE = "spending.db"

CATEGORY_EMOJIS = {
    "food":      "🍽️",
    "transport": "🚌",
    "data":      "📱",
    "recharge":  "📞",
    "bills":     "💡",
    "shopping":  "🛍️",
    "health":    "💊",
    "savings":   "💰",
    "business":  "💼",
    "other":     "💸",
}


def _get_db():
    """Open a connection to the SQLite database."""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row  # Makes rows behave like dictionaries
    return conn


def init_db():
    """Create the expenses table if it doesn't exist yet."""
    conn = _get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            phone       TEXT    NOT NULL,
            amount      REAL    NOT NULL,
            category    TEXT    NOT NULL DEFAULT 'other',
            description TEXT,
            source      TEXT    DEFAULT 'manual',
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def log_expense(phone: str, amount: float, category: str,
                description: str = "", source: str = "manual"):
    """Save one spending entry to the database."""
    conn = _get_db()
    conn.execute(
        "INSERT INTO expenses (phone, amount, category, description, source) "
        "VALUES (?, ?, ?, ?, ?)",
        (phone, amount, category, description, source)
    )
    conn.commit()
    conn.close()


def get_summary(phone: str, period: str = "today") -> str:
    """
    Returns a formatted spending summary for a given period.
    period can be 'today' or 'week'.
    """
    conn = _get_db()

    if period == "today":
        start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        label = "Today"
    else:  # week
        start = datetime.now() - timedelta(days=7)
        label = "Last 7 Days"

    # Group by category
    category_rows = conn.execute(
        """SELECT category, SUM(amount) as total, COUNT(*) as count
           FROM expenses
           WHERE phone = ? AND created_at >= ?
           GROUP BY category
           ORDER BY total DESC""",
        (phone, start.isoformat())
    ).fetchall()

    # Grand total
    totals = conn.execute(
        """SELECT SUM(amount) as grand_total, COUNT(*) as tx_count
           FROM expenses
           WHERE phone = ? AND created_at >= ?""",
        (phone, start.isoformat())
    ).fetchone()

    conn.close()

    if not category_rows:
        return (
            f"📭 No spending logged for {label.lower()} yet.\n\n"
            "Try: _500 food_ or _1200 transport_"
        )

    lines = [f"📊 *{label}'s Spending*\n"]
    for row in category_rows:
        emoji = CATEGORY_EMOJIS.get(row["category"], "💸")
        lines.append(
            f"{emoji} {row['category'].title()}: ₦{row['total']:,.0f} "
            f"({row['count']} {'entry' if row['count'] == 1 else 'entries'})"
        )

    lines.append(
        f"\n━━━━━━━━━━━━━━━\n"
        f"💰 *Total: ₦{totals['grand_total']:,.0f}*\n"
        f"📝 {totals['tx_count']} transactions"
    )
    return "\n".join(lines)


def get_weekly_summary(phone: str) -> str:
    return get_summary(phone, "week")


def get_all_users() -> list:
    """Get all unique phone numbers (used for sending weekly broadcasts)."""
    conn = _get_db()
    rows = conn.execute("SELECT DISTINCT phone FROM expenses").fetchall()
    conn.close()
    return [row["phone"] for row in rows]


# Auto-create the database table when this file is imported
init_db()
