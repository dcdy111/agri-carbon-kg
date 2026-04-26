"""Neo4j：实体与关系可选落库（用于图查询与扩展）"""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class Neo4jStore:
    def __init__(self):
        self.uri = os.getenv("NEO4J_URI", "").strip()
        self.user = os.getenv("NEO4J_USER", "neo4j")
        self.password = os.getenv("NEO4J_PASSWORD", "")

    @property
    def enabled(self) -> bool:
        return bool(self.uri and self.password)

    def sync_graph(self, session_id: str, graph: Dict[str, Any]) -> None:
        if not self.enabled:
            return
        try:
            from neo4j import GraphDatabase
        except ImportError:
            logger.warning("neo4j 驱动未安装，跳过 Neo4j 写入")
            return

        entities: List[Dict[str, Any]] = graph.get("entities") or []
        rels: List[Dict[str, Any]] = graph.get("relationships") or []

        driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
        try:
            with driver.session() as session:
                session.run(
                    "MERGE (s:Session {id: $sid}) SET s.updated = timestamp()",
                    sid=session_id,
                )
                for e in entities:
                    if not isinstance(e, dict):
                        continue
                    name = e.get("name")
                    if not name:
                        continue
                    session.run(
                        """
                        MERGE (n:Entity {name: $name, session: $sid})
                        SET n.type = $type,
                            n.labels = $labels,
                            n.attributes = $attrs
                        WITH n
                        MATCH (s:Session {id: $sid})
                        MERGE (s)-[:HAS_ENTITY]->(n)
                        """,
                        name=name,
                        type=e.get("type") or "",
                        labels=e.get("labels") or [],
                        attrs=e.get("attributes") or {},
                        sid=session_id,
                    )
                for r in rels:
                    if not isinstance(r, dict):
                        continue
                    a, b = r.get("from"), r.get("to")
                    rel = r.get("relation") or "RELATED"
                    ctx = r.get("context") if isinstance(r.get("context"), dict) else {}
                    if not a or not b:
                        continue
                    session.run(
                        """
                        MATCH (x:Entity {name: $a, session: $sid})
                        MATCH (y:Entity {name: $b, session: $sid})
                        MERGE (x)-[rel:CARBON_REL {name: $rel}]->(y)
                        SET rel.context = $ctx
                        """,
                        a=a,
                        b=b,
                        sid=session_id,
                        rel=rel,
                        ctx=ctx,
                    )
        except Exception as e:
            logger.warning("Neo4j 同步失败: %s", e)
        finally:
            driver.close()
