import os
from typing import Annotated, Any

from agent_framework._middleware import FunctionInvocationContext
from agent_framework._tools import ai_function
from agent_framework.openai import OpenAIChatClient
from dotenv import load_dotenv
from pydantic import Field
from tavily import TavilyClient

load_dotenv()

_tavily_client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])


async def tavily_search(
    query: Annotated[str, Field(description="検索クエリ文字列")],
    ctx: FunctionInvocationContext,
) -> str:
    """Web を検索して最新情報を取得する"""
    used_tools: list[str] = ctx.kwargs.get("used_tools", [])
    results = _tavily_client.search(query, max_results=3)

    lines: list[str] = []
    for r in results.get("results", []):
        lines.append(
            f"タイトル: {r['title']}\nURL: {r['url']}\n概要: {r['content']}\n"
        )

    if not lines:
        return "検索結果が見つかりませんでした。"

    used_tools.append("tavily_search")
    return "\n".join(lines)


def create_agent() -> Any:
    client = OpenAIChatClient()
    return client.as_agent(
        name="ResearchAgent",
        instructions=(
            "あなたは情報収集の専門家です。\n"
            "ユーザーの質問に答えるため、必要に応じて Web 検索を行ってください。\n"
            "回答は日本語で、簡潔かつ正確に述べてください。"
        ),
        tools=[tavily_search],
    )
