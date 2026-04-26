"""
Search Tool - 搜索工具
用于 Agent 联网搜索信息
支持 Tavily 和 SerpAPI 两种后端
"""

import logging
import os
import re
import time
from urllib.parse import urlparse
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)
_SEARCH_CACHE: Dict[str, Dict[str, Any]] = {}
_POLICY_AUTHORITY_DOMAINS = (
    "gov.cn",
    "www.gov.cn",
    "moa.gov.cn",
    "www.moa.gov.cn",
    "mee.gov.cn",
    "www.mee.gov.cn",
    "ndrc.gov.cn",
    "www.ndrc.gov.cn",
    "mnr.gov.cn",
    "www.mnr.gov.cn",
    "samr.gov.cn",
    "www.samr.gov.cn",
    "cac.gov.cn",
    "www.cac.gov.cn",
)
_POLICY_TOPIC_KEYWORDS = (
    "农业",
    "碳汇",
    "双碳",
    "温室气体",
    "低碳",
    "节能降碳",
    "绿色低碳",
    "减排",
    "固碳",
)
_CARBON_TOPIC_KEYWORDS = (
    "碳汇",
    "双碳",
    "温室气体",
    "低碳",
    "节能降碳",
    "绿色低碳",
    "减排",
    "固碳",
    "碳中和",
    "碳达峰",
)


def _is_policy_query(query: str) -> bool:
    text = (query or "").strip()
    if not text:
        return False
    keywords = ("政策", "标准", "文件", "办法", "通知", "意见", "方案", "条例", "指南", "最新", "发布")
    return any(keyword in text for keyword in keywords)


def _is_policy_document_query(query: str) -> bool:
    text = (query or "").strip()
    if not text:
        return False
    keywords = ("标准", "文件", "办法", "指南", "通知", "意见", "方案")
    return any(keyword in text for keyword in keywords)


def _extract_domain(url: str) -> str:
    try:
        return (urlparse(url).netloc or "").lower().strip()
    except Exception:
        return ""


def _is_authority_domain(url: str) -> bool:
    domain = _extract_domain(url)
    if not domain:
        return False
    return any(domain == item or domain.endswith(f".{item}") for item in _POLICY_AUTHORITY_DOMAINS)


def _rewrite_query(query: str) -> str:
    text = (query or "").strip()
    if not _is_policy_query(text):
        return text
    if "gov.cn" in text.lower():
        return text
    return f"{text} site:gov.cn OR site:moa.gov.cn OR site:mee.gov.cn OR site:ndrc.gov.cn"


def _rerank_and_filter_results(query: str, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    items = list(results or [])
    if not items:
        return items

    is_policy = _is_policy_query(query)

    def is_topic_relevant(item: Dict[str, Any]) -> bool:
        title = (item.get("title") or "").strip()
        snippet = (item.get("snippet") or item.get("content") or "").strip()
        url = (item.get("url") or item.get("link") or "").strip()
        text = f"{title} {snippet} {url}"
        has_policy_topic = any(keyword in text for keyword in _POLICY_TOPIC_KEYWORDS)
        if not has_policy_topic:
            return False
        if any(keyword in query for keyword in _CARBON_TOPIC_KEYWORDS):
            return any(keyword in text for keyword in _CARBON_TOPIC_KEYWORDS)
        return True

    def score(item: Dict[str, Any]) -> int:
        title = (item.get("title") or "").strip()
        snippet = (item.get("snippet") or item.get("content") or "").strip()
        url = (item.get("url") or "").strip()
        text = f"{title} {snippet}"
        value = 0
        if is_policy and _is_authority_domain(url):
            value += 100
        if is_policy and is_topic_relevant(item):
            value += 35
        if any(keyword in text for keyword in ("政策", "标准", "通知", "意见", "方案", "文件", "指南")):
            value += 15
        if any(keyword in text for keyword in ("农业", "碳汇", "双碳", "温室气体", "生态环境")):
            value += 10
        if any(keyword in url for keyword in ("gov.cn", "moa.gov.cn", "mee.gov.cn", "ndrc.gov.cn")):
            value += 10
        if is_policy and not is_topic_relevant(item):
            value -= 60
        if any(keyword in title for keyword in ("冰岛", "乌干达", "哥斯达黎加", "国外", "外资法规")):
            value -= 40
        if any(keyword in url for keyword in ("news", "article", "jingji", "sohu", "163.com", "toutiao", "baidu")):
            value -= 8
        return value

    items.sort(key=score, reverse=True)

    if is_policy:
        authority_items = [
            item for item in items
            if _is_authority_domain(item.get("url", "")) and is_topic_relevant(item)
        ]
        if authority_items:
            return authority_items[:5]
        topic_items = [item for item in items if is_topic_relevant(item)]
        if topic_items:
            return topic_items[:5]
        if _is_policy_document_query(query):
            return []
    return items[:5]


def _build_summary_from_results(query: str, results: List[Dict[str, Any]], original_summary: str = "") -> str:
    if original_summary and not _is_policy_query(query):
        return original_summary
    if not results:
        if _is_policy_query(query):
            return "已优先检索政府/部委来源，但暂未命中高相关的农业碳汇官方政策或文件。"
        return original_summary
    if _is_policy_query(query):
        top_titles = [item.get("title", "无标题") for item in results[:3]]
        return "已优先检索政府/部委来源，当前高相关结果包括：" + "；".join(top_titles)
    return original_summary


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
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        is_policy = _is_policy_query(query)
        effective_query = _rewrite_query(query)
        payloads = [
            {
                "query": effective_query,
                "search_depth": "basic",
                "max_results": 5,
                "include_answer": True,
                **({"include_domains": list(_POLICY_AUTHORITY_DOMAINS)} if is_policy else {}),
            },
            {
                "query": effective_query,
                "search_depth": "basic",
                "max_results": 5,
                "include_answer": True,
            },
        ]

        last_error: Optional[Exception] = None
        for payload in payloads:
            try:
                response = httpx.post(
                    "https://api.tavily.com/search",
                    json=payload,
                    headers=headers,
                    timeout=25.0,
                )
                response.raise_for_status()
                data = response.json()

                results = _rerank_and_filter_results(query, data.get("results", []))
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
                    continue

                summary = _build_summary_from_results(query, items, data.get("answer") or "")
                return {
                    "provider": "tavily",
                    "summary": summary,
                    "results": items,
                    "raw": data,
                    "query_rewritten": effective_query != query,
                    "authority_mode": is_policy,
                }
            except Exception as exc:
                last_error = exc
                continue

        if last_error:
            raise last_error
        return None

    except Exception as e:
        logger.warning(f"Tavily API 调用失败: {e}")
        return None


def _get_serpapi_results(query: str, api_key: Optional[str]) -> Optional[Dict[str, Any]]:
    """通过 SerpAPI (Google Search) 执行搜索"""
    if not api_key:
        return None
    try:
        import httpx

        effective_query = _rewrite_query(query)
        params = {
            "q": effective_query,
            "api_key": api_key,
            "engine": "google",
            "num": 5,
        }
        response = httpx.get(
            "https://serpapi.com/search", params=params, timeout=15.0
        )
        response.raise_for_status()
        data = response.json()

        organic = _rerank_and_filter_results(query, data.get("organic_results", []))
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

        summary = _build_summary_from_results(query, items, "")
        return {
            "provider": "serpapi",
            "summary": summary,
            "results": items,
            "raw": data,
            "query_rewritten": effective_query != query,
            "authority_mode": _is_policy_query(query),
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
