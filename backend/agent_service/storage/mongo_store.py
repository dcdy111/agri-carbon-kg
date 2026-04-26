"""
MongoDB 存储（可选）
用于存储图谱快照等非结构化数据
"""

import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class MongoStore:
    """MongoDB 存储（可选功能）"""

    def __init__(self):
        self.enabled = False
        logger.warning("MongoDB 未配置，图谱快照功能已禁用")

    def save_turn(
        self,
        session_id: str,
        graph: Optional[Dict[str, Any]],
        reasoning_chain: Optional[Dict[str, Any]],
        intent: Optional[str],
    ) -> None:
        """保存对话轮次数据（MongoDB 可选）"""
        if not self.enabled:
            return

    def get_turn(self, session_id: str, turn_id: str) -> Optional[Dict[str, Any]]:
        """获取对话轮次数据"""
        return None

    def list_turns(self, session_id: str, limit: int = 100) -> list:
        """列出对话轮次"""
        return []
