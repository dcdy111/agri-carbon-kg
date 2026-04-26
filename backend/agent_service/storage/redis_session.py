"""Redis：会话热数据与短期缓存（可选）"""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class RedisSession:
    def __init__(self):
        url = os.getenv("REDIS_URL", os.getenv("CELERY_BROKER_URL", "")).strip()
        self._url = url
        self._client = None

    @property
    def enabled(self) -> bool:
        return bool(self._url) and self._url.startswith("redis://")

    def _r(self):
        if not self.enabled:
            return None
        if self._client is None:
            import redis

            self._client = redis.Redis.from_url(self._url, decode_responses=True)
        return self._client

    def cache_json(self, key: str, value: Dict[str, Any], ttl_sec: int = 300) -> None:
        r = self._r()
        if r is None:
            return
        try:
            r.setex(key, ttl_sec, json.dumps(value, ensure_ascii=False))
        except Exception as e:
            logger.warning("Redis 写入失败: %s", e)

    def get_json(self, key: str) -> Optional[Dict[str, Any]]:
        r = self._r()
        if r is None:
            return None
        try:
            raw = r.get(key)
            if not raw:
                return None
            return json.loads(raw)
        except Exception:
            return None
