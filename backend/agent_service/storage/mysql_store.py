"""
MySQL：会话与消息主存储（可通过环境变量关闭）
"""

from __future__ import annotations

import json
import logging
import os
import re
from contextlib import contextmanager
from typing import Any, Dict, Generator, List, Optional

logger = logging.getLogger(__name__)


def _execute_ignore_duplicate(cur, sql: str) -> None:
    try:
        cur.execute(sql)
    except Exception as exc:
        message = str(exc).lower()
        if "duplicate column" in message or "already exists" in message:
            return
        raise


def _mysql_config() -> Optional[Dict[str, Any]]:
    host = os.getenv("MYSQL_HOST", "").strip()
    port = os.getenv("MYSQL_PORT", "").strip()
    user = os.getenv("MYSQL_USER", "root")
    password = os.getenv("MYSQL_PASSWORD", "root")
    database = os.getenv("MYSQL_DATABASE", "").strip()

    jdbc_url = os.getenv("MYSQL_URL", "").strip()
    if jdbc_url:
        match = re.match(r"jdbc:mysql://([^:/?#]+)(?::(\d+))?/([^?]+)", jdbc_url)
        if match:
            host = host or match.group(1)
            port = port or (match.group(2) or "3306")
            database = database or match.group(3)

    if not host:
        host = "127.0.0.1"
    if not port:
        port = "3306"
    if not database:
        database = "carbon_v2"

    return {
        "host": host,
        "port": int(port),
        "user": user,
        "password": password,
        "database": database,
        "charset": "utf8mb4",
    }


@contextmanager
def _connect(cfg: Dict[str, Any]):
    import pymysql

    conn = pymysql.connect(
        host=cfg["host"],
        port=cfg["port"],
        user=cfg["user"],
        password=cfg["password"],
        database=cfg["database"],
        charset=cfg["charset"],
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )
    try:
        yield conn
    finally:
        conn.close()


def init_mysql_schema() -> bool:
    cfg = _mysql_config()
    if not cfg:
        return False
    try:
        import pymysql

        db_name = cfg.pop("database")
        conn = pymysql.connect(
            host=cfg["host"],
            port=cfg["port"],
            user=cfg["user"],
            password=cfg["password"],
            charset=cfg["charset"],
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=True,
        )
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            cur.execute(f"USE `{db_name}`")
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS chat_sessions (
                    session_id VARCHAR(64) PRIMARY KEY,
                    user_key VARCHAR(128) NULL,
                    title VARCHAR(255) NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                """
            )
            _execute_ignore_duplicate(cur, "ALTER TABLE chat_sessions ADD COLUMN user_key VARCHAR(128) NULL")
            _execute_ignore_duplicate(cur, "ALTER TABLE chat_sessions ADD COLUMN title VARCHAR(255) NULL")
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS chat_messages (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY,
                    session_id VARCHAR(64) NOT NULL,
                    role VARCHAR(32) NOT NULL,
                    content MEDIUMTEXT NOT NULL,
                    meta JSON NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_session_time (session_id, created_at)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                """
            )
        conn.close()
        cfg["database"] = db_name
        logger.info("MySQL  schema 就绪: %s", db_name)
        return True
    except Exception as e:
        logger.warning("MySQL 初始化失败（将跳过持久化）: %s", e)
        return False


class MySQLStore:
    def __init__(self):
        self.cfg = _mysql_config()
        self._ok = False
        if self.cfg:
            self._ok = init_mysql_schema()

    @property
    def enabled(self) -> bool:
        return self._ok and self.cfg is not None

    def ensure_session(self, session_id: str, user_key: Optional[str] = None, title: Optional[str] = None) -> None:
        if not self.enabled or not self.cfg:
            return
        with _connect(self.cfg) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO chat_sessions (session_id, user_key, title)
                    VALUES (%s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        user_key = COALESCE(NULLIF(VALUES(user_key), ''), user_key),
                        title = COALESCE(NULLIF(VALUES(title), ''), title),
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (session_id, (user_key or "").strip() or None, (title or "").strip() or None),
                )

    def upsert_session(self, session_id: str, user_key: Optional[str], title: Optional[str] = None) -> None:
        if not self.enabled or not self.cfg:
            return
        self.ensure_session(session_id, user_key=user_key, title=title)

    def delete_session(self, session_id: str, user_key: Optional[str] = None) -> None:
        if not self.enabled or not self.cfg:
            return
        with _connect(self.cfg) as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM chat_messages WHERE session_id = %s", (session_id,))
                if user_key:
                    cur.execute("DELETE FROM chat_sessions WHERE session_id = %s AND user_key = %s", (session_id, user_key))
                else:
                    cur.execute("DELETE FROM chat_sessions WHERE session_id = %s", (session_id,))

    def list_sessions(self, user_key: str, limit: int = 100) -> List[Dict[str, Any]]:
        if not self.enabled or not self.cfg or not (user_key or "").strip():
            return []
        with _connect(self.cfg) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        s.session_id,
                        s.user_key,
                        COALESCE(NULLIF(s.title, ''), SUBSTRING_INDEX(MAX(CASE WHEN m.role='user' THEN m.content END), '\n', 1), '新对话') AS title,
                        s.created_at,
                        s.updated_at,
                        (
                            SELECT cm.content
                            FROM chat_messages cm
                            WHERE cm.session_id = s.session_id
                            ORDER BY cm.id DESC
                            LIMIT 1
                        ) AS last_message
                    FROM chat_sessions s
                    LEFT JOIN chat_messages m ON m.session_id = s.session_id
                    WHERE s.user_key = %s
                    GROUP BY s.session_id, s.user_key, s.title, s.created_at, s.updated_at
                    ORDER BY s.updated_at DESC
                    LIMIT %s
                    """,
                    (user_key, limit),
                )
                rows = cur.fetchall() or []
        return [
            {
                "session_id": row.get("session_id"),
                "user_key": row.get("user_key"),
                "title": row.get("title") or "新对话",
                "last_message": row.get("last_message"),
                "created_at": str(row.get("created_at")) if row.get("created_at") is not None else None,
                "updated_at": str(row.get("updated_at")) if row.get("updated_at") is not None else None,
            }
            for row in rows
        ]

    def append_message(
        self,
        session_id: str,
        role: str,
        content: str,
        meta: Optional[Dict[str, Any]] = None,
        *,
        user_key: Optional[str] = None,
        title: Optional[str] = None,
    ) -> None:
        if not self.enabled or not self.cfg:
            return
        self.ensure_session(session_id, user_key=user_key, title=title)
        meta_json = json.dumps(meta, ensure_ascii=False) if meta is not None else None
        with _connect(self.cfg) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO chat_messages (session_id, role, content, meta) VALUES (%s,%s,%s,%s)",
                    (session_id, role, content, meta_json),
                )

    def list_messages(self, session_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        if not self.enabled or not self.cfg:
            return []
        with _connect(self.cfg) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT role, content, meta, created_at
                    FROM chat_messages
                    WHERE session_id = %s
                    ORDER BY id ASC
                    LIMIT %s
                    """,
                    (session_id, limit),
                )
                rows = cur.fetchall() or []
        out = []
        for r in rows:
            meta = r.get("meta")
            if isinstance(meta, str):
                try:
                    meta = json.loads(meta)
                except json.JSONDecodeError:
                    meta = None
            out.append(
                {
                    "role": r.get("role"),
                    "content": r.get("content"),
                    "meta": meta,
                    "created_at": str(r.get("created_at")) if r.get("created_at") is not None else None,
                }
            )
        return out
