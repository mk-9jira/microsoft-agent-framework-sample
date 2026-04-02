import os
from typing import Annotated, Any

from agent_framework import FunctionInvocationContext, FunctionMiddleware
from agent_framework.openai import OpenAIChatClient
from dotenv import load_dotenv
from langfuse import observe
from langfuse.openai import AsyncOpenAI
from pydantic import Field
from tavily import TavilyClient

load_dotenv()

_tavily_client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])


@observe()
async def tavily_search(
    query: Annotated[str, Field(description="検索クエリ文字列")],
) -> str:
    """Web を検索して最新情報を取得する"""
    results = _tavily_client.search(query, max_results=3)

    lines: list[str] = []
    for r in results.get("results", []):
        lines.append(
            f"タイトル: {r['title']}\nURL: {r['url']}\n概要: {r['content']}\n"
        )

    if not lines:
        return "検索結果が見つかりませんでした。"

    return "\n".join(lines)


class ToolTrackingMiddleware(FunctionMiddleware):
    """ツール呼び出し名を記録するミドルウェア。リクエストごとにインスタンスを作成する。"""

    def __init__(self, used_tools: list[str]) -> None:
        self.used_tools = used_tools

    async def process(
        self,
        context: FunctionInvocationContext,
        next: Any,
    ) -> None:
        await next(context)
        self.used_tools.append(context.function.name)


def create_agent() -> Any:
    client = OpenAIChatClient(async_client=AsyncOpenAI())
    return client.create_agent(
        name="ResearchAgent",
        instructions=(
            "あなたは情報収集の専門家です。\n"
            "ユーザーの質問に答えるため、必要に応じて Web 検索を行ってください。\n"
            "回答は日本語で、簡潔かつ正確に述べてください。"
        ),
        tools=[tavily_search],
    )
