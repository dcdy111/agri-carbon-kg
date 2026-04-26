"""会话编排：MySQL 主库 + Mongo / Neo4j / Redis 可选"""

from __future__ import annotations

import logging
import uuid
from typing import Any, Dict, List, Optional

from .mongo_store import MongoStore
from .mysql_store import MySQLStore
from .neo4j_store import Neo4jStore
from .redis_session import RedisSession

logger = logging.getLogger(__name__)

_service: Optional["ConversationService"] = None


class ConversationService:
    def __init__(self):
        self.mysql = MySQLStore()
        self.mongo = MongoStore()
        self.neo4j = Neo4jStore()
        self.redis = RedisSession()
        self._session_memory_cache: Dict[str, Dict[str, Any]] = {}

    def normalize_session_id(self, session_id: Optional[str]) -> str:
        sid = (session_id or "").strip()
        if not sid:
            return str(uuid.uuid4())
        return sid

    def history_snippets(self, session_id: str, limit: int = 10) -> List[str]:
        rows = self.mysql.list_messages(session_id, limit=limit)
        lines = []
        for r in rows:
            role = r.get("role", "")
            content = (r.get("content") or "")[:500]
            lines.append(f"{role}: {content}")
        return lines

    def upsert_session(self, session_id: str, user_key: Optional[str], title: Optional[str] = None) -> None:
        self.mysql.upsert_session(session_id, user_key=user_key, title=title)

    def list_sessions(self, user_key: str, limit: int = 100) -> List[Dict[str, Any]]:
        return self.mysql.list_sessions(user_key, limit=limit)

    def delete_session(self, session_id: str, user_key: Optional[str] = None) -> None:
        self.mysql.delete_session(session_id, user_key=user_key)

    def append_user(self, session_id: str, content: str, *, user_key: Optional[str] = None, title: Optional[str] = None) -> None:
        self.mysql.append_message(session_id, "user", content, meta=None, user_key=user_key, title=title)

    def append_assistant(
        self,
        session_id: str,
        content: str,
        *,
        meta: Optional[Dict[str, Any]] = None,
        user_key: Optional[str] = None,
        title: Optional[str] = None,
    ) -> None:
        self.mysql.append_message(session_id, "assistant", content, meta=meta, user_key=user_key, title=title)

    def get_session_memory(self, session_id: str) -> Dict[str, Any]:
        cached = self.redis.get_json(f"session:{session_id}:memory")
        if cached:
            self._session_memory_cache[session_id] = cached
            return cached
        return dict(self._session_memory_cache.get(session_id) or {})

    def save_session_memory(self, session_id: str, memory: Dict[str, Any]) -> None:
        self._session_memory_cache[session_id] = dict(memory or {})
        self.redis.cache_json(f"session:{session_id}:memory", dict(memory or {}), ttl_sec=7200)

    def persist_turn(
        self,
        session_id: str,
        *,
        intent: Optional[str],
        graph: Optional[Dict[str, Any]],
        reasoning_chain: Optional[Dict[str, Any]],
        sub_traces: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        self.mongo.save_turn(
            session_id,
            graph=graph,
            reasoning_chain=reasoning_chain,
            intent=intent,
        )
        if graph:
            self.neo4j.sync_graph(session_id, graph)
        if sub_traces is not None:
            self.redis.cache_json(f"session:{session_id}:last_traces", {"traces": sub_traces}, ttl_sec=600)


def get_conversation_service() -> ConversationService:
    global _service
    if _service is None:
        _service = ConversationService()
    return _service
