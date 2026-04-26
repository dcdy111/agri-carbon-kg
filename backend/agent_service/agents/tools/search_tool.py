"""
Search Tool - 搜索工具
用于 Agent 联网搜索信息
支持 Tavily 和 SerpAPI 两种后端
"""

import logging
import os
import re
import time
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)
_SEARCH_CACHE: Dict[str, Dict[str, Any]] = {}


def _normalize_query(query: str) -> str:
    return re.sub(r"\s+", " ", (query or "").strip().lower())


def _cache_ttl_seconds() -> int:
    raw = os.getenv("SEARCH_CACHE_TTL_SECONDS", "1800")
    try:
        return max(60, int(raw))
    except ValueError:
        return 1800


def _cache_get(query: str) -> Optional[Dict[str, Any]]:
    key = _normalize_query(query)
    item = _SEARCH_CACHE.get(key)
    if not item:
        return None
    if time.time() - item["cached_at"] > _cache_ttl_seconds():
        _SEARCH_CACHE.pop(key, None)
        return None
    result = dict(item["result"])
    result["cache_hit"] = True
    return result


def _cache_set(query: str, result: Dict[str, Any]) -> Dict[str, Any]:
    key = _normalize_query(query)
    cached = dict(result)
    cached["cache_hit"] = False
    _SEARCH_CACHE[key] = {
        "cached_at": time.time(),
        "result": cached,
    }
    return cached


def _get_tavily_results(query: str, api_key: Optional[str]) -> Optional[Dict[str, Any]]:
    """通过 Tavily API 执行搜索"""
    if not api_key:
        return None
    try:
        import httpx

        headers = {"Authorization": f"Bearer {api_key}"}
        payload = {
            "query": query,
            "searchDepth": "basic",
            "maxResults": 5,
            "includeAnswer": True,
        }

        response = httpx.post(
            "https://api.tavily.com/search",
            json=payload,
            headers=headers,
            timeout=15.0,
        )
        response.raise_for_status()
        data = response.json()

        results = data.get("results", [])
        items = []
        for r in results[:5]:
            items.append(
                {
                    "title": r.get("title", "无标题"),
                    "url": r.get("url", ""),
                    "snippet": r.get("content", ""),
                }
            )

        if not data.get("answer") and not items:
            return None

        return {
            "provider": "tavily",
            "summary": data.get("answer") or "",
            "results": items,
            "raw": data,
        }

    except Exception as e:
        logger.warning(f"Tavily API 调用失败: {e}")
        return None


def _get_serpapi_results(query: str, api_key: Optional[str]) -> Optional[Dict[str, Any]]:
    """通过 SerpAPI (Google Search) 执行搜索"""
    if not api_key:
        return None
    try:
        import httpx

        params = {
            "q": query,
            "api_key": api_key,
            "engine": "google",
            "num": 5,
        }
        response = httpx.get(
            "https://serpapi.com/search", params=params, timeout=15.0
        )
        response.raise_for_status()
        data = response.json()

        organic = data.get("organic_results", [])
        if not organic:
            return None

        items = []
        for r in organic[:5]:
            items.append(
                {
                    "title": r.get("title", "无标题"),
                    "url": r.get("link", ""),
                    "snippet": r.get("snippet", ""),
                }
            )

        return {
            "provider": "serpapi",
            "summary": "",
            "results": items,
            "raw": data,
        }

    except Exception as e:
        logger.warning(f"SerpAPI 调用失败: {e}")
        return None


class SearchTool:
    """联网搜索工具"""

    name = "search"
    description = "用于搜索互联网上的信息"

    def search(self, query: str) -> Dict[str, Any]:
        """执行搜索并返回结构化结果（带 TTL 缓存）"""
        logger.info(f"执行联网搜索: {query}")
        cached = _cache_get(query)
        if cached:
            logger.info("联网搜索命中缓存")
            return cached

        tavily_key = os.getenv("TAVILY_API_KEY")
        serpapi_key = os.getenv("SERPAPI_API_KEY")

        result = _get_tavily_results(query, tavily_key)
        if result:
            logger.info("使用 Tavily 搜索成功")
            return _cache_set(query, result)

        result = _get_serpapi_results(query, serpapi_key)
        if result:
            logger.info("使用 SerpAPI 搜索成功")
            return _cache_set(query, result)

        logger.warning("所有搜索 API 均不可用，返回本地 fallback")
        return _cache_set(query, self._fallback(query))

    def run(self, query: str) -> str:
        """兼容旧接口：返回文本结果"""
        result = self.search(query)
        return self._format_result(result)

    def _format_result(self, result: Dict[str, Any]) -> str:
        if result.get("offline"):
            return result.get("text", "")

        parts = []
        summary = (result.get("summary") or "").strip()
        if summary:
            parts.append(f"**摘要**: {summary}")

        results = result.get("results") or []
        if results:
            items = []
            for item in results[:5]:
                title = item.get("title", "无标题")
                snippet = item.get("snippet", "")
                url = item.get("url", "")
                items.append(f"- **{title}**\n  {snippet}\n  来源: {url}")
            parts.append("**相关结果**:\n" + "\n\n".join(items))

        if result.get("cache_hit"):
            parts.append("**缓存**: 本次结果来自短时搜索缓存。")

        return "\n\n".join(parts) if parts else "未获取到有效搜索结果。"

    def _fallback(self, query: str) -> Dict[str, Any]:
        """当无有效 API Key 时的本地降级响应"""
        return {
            "provider": "offline",
            "summary": "",
            "results": [],
            "offline": True,
            "cache_hit": False,
            "text": f"""【搜索结果 — 离线模式】

关于 "{query}" 的相关信息：

由于当前环境未配置搜索 API（Tavily / SerpAPI)，以下为本地知识参考：

碳汇相关基础知识：
1. 碳汇是指通过植树造林、植被恢复等方式吸收CO2的过程
2. 农业碳汇是重要的碳汇来源，包括农作物碳汇和森林碳汇
3. 根据IPCC报告，农业活动贡献了全球约10-12%的温室气体排放

配置说明：
请在 .env 文件中添加以下任一 API Key：
- TAVILY_API_KEY  (推荐，免费额度大)
- SERPAPI_API_KEY

获取方式：
- Tavily: https://app.tavily.com (免费注册，月1000次)
- SerpAPI: https://serpapi.com (免费注册，有限额度)
""",
        }

def create_search_tool():
    """创建搜索工具实例"""
    return SearchTool()
