import sqlite3
from datetime import datetime
from models import get_conn


def insert_message(msg):
    conn = get_conn()
    try:
        conn.execute(
            """
            INSERT INTO messages
            (message_id, from_msisdn, to_msisdn, ts, text, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                msg["message_id"],
                msg["from"],
                msg["to"],
                msg["ts"],
                msg.get("text"),
                datetime.utcnow().isoformat() + "Z",
            ),
        )
        conn.commit()
        return "created"
    except sqlite3.IntegrityError:
        return "duplicate"
    finally:
        conn.close()


def list_messages(filters, limit, offset):
    conn = get_conn()
    where = []
    args = {}

    if filters.get("from"):
        where.append("from_msisdn = :from")
        args["from"] = filters["from"]

    if filters.get("since"):
        where.append("ts >= :since")
        args["since"] = filters["since"]

    if filters.get("q"):
        where.append("LOWER(text) LIKE '%' || LOWER(:q) || '%'")
        args["q"] = filters["q"]

    where_sql = "WHERE " + " AND ".join(where) if where else ""

    rows = conn.execute(
        f"""
        SELECT * FROM messages
        {where_sql}
        ORDER BY ts ASC, message_id ASC
        LIMIT :limit OFFSET :offset
        """,
        {**args, "limit": limit, "offset": offset},
    ).fetchall()

    total = conn.execute(
        f"SELECT COUNT(*) FROM messages {where_sql}",
        args,
    ).fetchone()[0]

    conn.close()
    return rows, total


def stats():
    conn = get_conn()

    total = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]

    senders = conn.execute(
        """
        SELECT from_msisdn as sender, COUNT(*) as c
        FROM messages
        GROUP BY from_msisdn
        ORDER BY c DESC
        LIMIT 10
        """
    ).fetchall()

    first = conn.execute("SELECT MIN(ts) FROM messages").fetchone()[0]
    last = conn.execute("SELECT MAX(ts) FROM messages").fetchone()[0]

    conn.close()

    return {
        "total_messages": total,
        "senders_count": len(senders),
        "messages_per_sender": [
            {"from": r["sender"], "count": r["c"]} for r in senders
        ],
        "first_message_ts": first,
        "last_message_ts": last,
    }
