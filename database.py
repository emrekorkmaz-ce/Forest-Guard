"""
Forest Guard — Database Module
===============================
Thread-safe SQLite database manager for sensor readings, alerts, and
ML predictions.  Uses ``threading.local()`` so each thread gets its
own connection — safe for Flask + background threads.
"""

import logging
import sqlite3
import threading
from datetime import datetime, timedelta, timezone

from config import Config

logger = logging.getLogger(__name__)

# Thread-local storage for per-thread DB connections
_local = threading.local()


def _get_connection() -> sqlite3.Connection:
    """Return (or create) a DB connection for the current thread."""
    if not hasattr(_local, 'conn') or _local.conn is None:
        _local.conn = sqlite3.connect(Config.DB_PATH)
        _local.conn.row_factory = sqlite3.Row
        _local.conn.execute("PRAGMA journal_mode=WAL")
        _local.conn.execute("PRAGMA foreign_keys=ON")
    return _local.conn


# ─── Schema ───────────────────────────────────────────────────────────

def init_db() -> None:
    """Create all required tables if they do not already exist."""
    conn = _get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sensor_readings (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            node_id     TEXT    NOT NULL,
            timestamp   TEXT    NOT NULL,
            temp        REAL,
            hum         REAL,
            fire        INTEGER NOT NULL DEFAULT 0,
            smoke       INTEGER NOT NULL DEFAULT 0,
            mq2_raw     INTEGER
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            node_id         TEXT    NOT NULL,
            timestamp       TEXT    NOT NULL,
            alert_type      TEXT    NOT NULL,
            severity        TEXT    NOT NULL CHECK(severity IN ('low','medium','high','critical')),
            message         TEXT    NOT NULL,
            acknowledged    INTEGER NOT NULL DEFAULT 0,
            acknowledged_at TEXT
        )
    """)


    # Indexes for common queries
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_readings_node_ts
        ON sensor_readings(node_id, timestamp DESC)
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_alerts_ts
        ON alerts(timestamp DESC)
    """)

    conn.commit()
    logger.info("Database initialised at %s", Config.DB_PATH)


# ─── Sensor Readings ─────────────────────────────────────────────────

def insert_reading(node_id: str, data: dict) -> int:
    """
    Insert a sensor reading and return the new row id.

    Parameters
    ----------
    node_id : str
        Identifier of the sensor node (e.g. ``'node_1'``).
    data : dict
        Must contain keys: temp, hum, fire, smoke, mq2_raw.
    """
    conn = _get_connection()
    try:
        cursor = conn.execute(
            """INSERT INTO sensor_readings
               (node_id, timestamp, temp, hum, fire, smoke, mq2_raw)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                node_id,
                datetime.now(timezone.utc).isoformat(),
                data.get('temp'),
                data.get('hum'),
                int(bool(data.get('fire', False))),
                int(bool(data.get('smoke', False))),
                data.get('mq2_raw'),
            ),
        )
        conn.commit()
        return cursor.lastrowid
    except sqlite3.Error:
        logger.exception("Failed to insert reading for %s", node_id)
        conn.rollback()
        return -1


def get_latest_reading(node_id: str) -> dict | None:
    """Return the most recent sensor reading for *node_id*, or ``None``."""
    conn = _get_connection()
    row = conn.execute(
        """SELECT * FROM sensor_readings
           WHERE node_id = ?
           ORDER BY timestamp DESC LIMIT 1""",
        (node_id,),
    ).fetchone()
    return dict(row) if row else None


def get_readings_history(node_id: str, hours: int = 24) -> list[dict]:
    """Return all readings for *node_id* within the last *hours* hours."""
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
    conn = _get_connection()
    rows = conn.execute(
        """SELECT * FROM sensor_readings
           WHERE node_id = ? AND timestamp >= ?
           ORDER BY timestamp ASC""",
        (node_id, since),
    ).fetchall()
    return [dict(r) for r in rows]


# ─── Alerts ───────────────────────────────────────────────────────────

def insert_alert(node_id: str, alert_type: str, severity: str, message: str) -> int:
    """Insert an alert record and return the new row id."""
    conn = _get_connection()
    try:
        cursor = conn.execute(
            """INSERT INTO alerts
               (node_id, timestamp, alert_type, severity, message)
               VALUES (?, ?, ?, ?, ?)""",
            (
                node_id,
                datetime.now(timezone.utc).isoformat(),
                alert_type,
                severity,
                message,
            ),
        )
        conn.commit()
        return cursor.lastrowid
    except sqlite3.Error:
        logger.exception("Failed to insert alert for %s", node_id)
        conn.rollback()
        return -1


def get_alerts(limit: int = 50) -> list[dict]:
    """Return the most recent *limit* alerts (newest first)."""
    conn = _get_connection()
    rows = conn.execute(
        "SELECT * FROM alerts ORDER BY timestamp DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [dict(r) for r in rows]


def acknowledge_alert(alert_id: int) -> bool:
    """Mark an alert as acknowledged. Returns ``True`` on success."""
    conn = _get_connection()
    try:
        conn.execute(
            """UPDATE alerts
               SET acknowledged = 1, acknowledged_at = ?
               WHERE id = ?""",
            (datetime.now(timezone.utc).isoformat(), alert_id),
        )
        conn.commit()
        return True
    except sqlite3.Error:
        logger.exception("Failed to acknowledge alert %s", alert_id)
        conn.rollback()
        return False



# ─── Statistics ───────────────────────────────────────────────────────

def get_stats(node_id: str, hours: int = 24) -> dict:
    """
    Return aggregated min / max / avg statistics for temp, hum, and
    mq2_raw over the last *hours* hours.
    """
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
    conn = _get_connection()
    row = conn.execute(
        """SELECT
               MIN(temp)    AS temp_min,
               MAX(temp)    AS temp_max,
               AVG(temp)    AS temp_avg,
               MIN(hum)     AS hum_min,
               MAX(hum)     AS hum_max,
               AVG(hum)     AS hum_avg,
               MIN(mq2_raw) AS mq2_min,
               MAX(mq2_raw) AS mq2_max,
               AVG(mq2_raw) AS mq2_avg,
               COUNT(*)     AS reading_count
           FROM sensor_readings
           WHERE node_id = ? AND timestamp >= ?""",
        (node_id, since),
    ).fetchone()
    res = dict(row) if row else {}
    if not res or res.get('temp_min') is None:
        return {}
    
    return {
        'temp': {'min': res['temp_min'], 'max': res['temp_max'], 'avg': res['temp_avg']},
        'hum': {'min': res['hum_min'], 'max': res['hum_max'], 'avg': res['hum_avg']},
        'mq2_raw': {'min': res['mq2_min'], 'max': res['mq2_max'], 'avg': res['mq2_avg']},
        'reading_count': res['reading_count']
    }

def get_reading_count(node_id: str) -> int:
    """Return the total number of readings for *node_id*."""
    conn = _get_connection()
    row = conn.execute(
        "SELECT COUNT(*) AS cnt FROM sensor_readings WHERE node_id = ?",
        (node_id,),
    ).fetchone()
    return row['cnt'] if row else 0
