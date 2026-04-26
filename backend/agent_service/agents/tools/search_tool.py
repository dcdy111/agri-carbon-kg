"""
Search Tool - 搜索工具
用于 Agent 联网搜索信息
支持 Tavily 和 SerpAPI 两种后端
"""

import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)


def _get_tavily_results(query: str, api_key: Optional[str]) -> Optional[str]:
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

        parts = []
        if data.get("answer"):
            parts.append(f"**摘要**: {data['answer']}")

        results = data.get("results", [])
        if results:
            items = []
            for r in results[:5]:
                title = r.get("title", "无标题")
                url = r.get("url", "")
                snippet = r.get("content", "")
                items.append(f"- **{title}**\n  {snippet}\n  来源: {url}")
            parts.append("**相关结果**:\n" + "\n\n".join(items))

        return "\n\n".join(parts) if parts else None

    except Exception as e:
        logger.warning(f"Tavily API 调用失败: {e}")
        return None


def _get_serpapi_results(query: str, api_key: Optional[str]) -> Optional[str]:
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

        parts = []
        for r in organic[:5]:
            title = r.get("title", "无标题")
            snippet = r.get("snippet", "")
            link = r.get("link", "")
            parts.append(f"- **{title}**\n  {snippet}\n  链接: {link}")

        return "**搜索结果**:\n\n" + "\n\n".join(parts)

    except Exception as e:
        logger.warning(f"SerpAPI 调用失败: {e}")
        return None


class SearchTool:
    """联网搜索工具"""

    name = "search"
    description = "用于搜索互联网上的信息"

    def run(self, query: str) -> str:
        """执行搜索（依次尝试 Tavily → SerpAPI → fallback）"""
        logger.info(f"执行联网搜索: {query}")

        tavily_key = os.getenv("TAVILY_API_KEY")
        serpapi_key = os.getenv("SERPAPI_API_KEY")

        result = _get_tavily_results(query, tavily_key)
        if result:
            logger.info("使用 Tavily 搜索成功")
            return result

        result = _get_serpapi_results(query, serpapi_key)
        if result:
            logger.info("使用 SerpAPI 搜索成功")
            return result

        logger.warning("所有搜索 API 均不可用，返回本地 fallback")
        return self._fallback(query)

    def _fallback(self, query: str) -> str:
        """当无有效 API Key 时的本地降级响应"""
        return f"""【搜索结果 — 离线模式】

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
"""

def create_search_tool():
    """创建搜索工具实例"""
    return SearchTool()
