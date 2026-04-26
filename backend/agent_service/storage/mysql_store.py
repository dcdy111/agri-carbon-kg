"""
MySQL：会话与消息主存储（可通过环境变量关闭）
"""

from __future__ import annotations

import json
import logging
import os
from contextlib import contextmanager
from typing import Any, Dict, Generator, List, Optional

logger = logging.getLogger(__name__)


def _mysql_config() -> Optional[Dict[str, Any]]:
    host = os.getenv("MYSQL_HOST", "").strip()
    if not host:
        return None
    return {
        "host": host,
        "port": int(os.getenv("MYSQL_PORT", "3306")),
        "user": os.getenv("MYSQL_USER", "root"),
        "password": os.getenv("MYSQL_PASSWORD", ""),
        "database": os.getenv("MYSQL_DATABASE", "carbon_agent"),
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
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                """
            )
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
        self._ok = bool(self.cfg)
        if self._ok:
            init_mysql_schema()

    @property
    def enabled(self) -> bool:
        return self._ok and self.cfg is not None

    def ensure_session(self, session_id: str) -> None:
        if not self.enabled or not self.cfg:
            return
        with _connect(self.cfg) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT IGNORE INTO chat_sessions (session_id) VALUES (%s)",
                    (session_id,),
                )

    def append_message(self, session_id: str, role: str, content: str, meta: Optional[Dict[str, Any]] = None) -> None:
        if not self.enabled or not self.cfg:
            return
        self.ensure_session(session_id)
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
