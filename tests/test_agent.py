import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from api.agent import ToolTrackingMiddleware, tavily_search


def test_create_agent_returns_agent():
    """create_agent() がエージェントオブジェクトを返すことを確認する"""
    mock_agent = MagicMock()
    mock_client = MagicMock()
    mock_client.create_agent.return_value = mock_agent

    with patch("api.agent.OpenAIChatClient", return_value=mock_client):
        from api.agent import create_agent
        agent = create_agent()

    mock_client.create_agent.assert_called_once()
    call_kwargs = mock_client.create_agent.call_args.kwargs
    assert call_kwargs["name"] == "ResearchAgent"
    assert tavily_search in call_kwargs["tools"]
    assert agent is mock_agent


@pytest.mark.asyncio
async def test_tavily_search_formats_results():
    """tavily_search ツールが検索結果を整形して返すことを確認する"""
    mock_results = {
        "results": [
            {
                "title": "AIニュース",
                "url": "https://example.com/ai",
                "content": "最新の AI 動向について",
            }
        ]
    }

    with patch("api.agent._tavily_client") as mock_tavily:
        mock_tavily.search.return_value = mock_results
        result = await tavily_search("AI ニュース")

    assert "AIニュース" in result
    assert "https://example.com/ai" in result
    assert "最新の AI 動向" in result


@pytest.mark.asyncio
async def test_tavily_search_handles_empty_results():
    """検索結果が空の場合にメッセージを返すことを確認する"""
    with patch("api.agent._tavily_client") as mock_tavily:
        mock_tavily.search.return_value = {"results": []}
        result = await tavily_search("unknown query")

    assert "見つかりませんでした" in result


@pytest.mark.asyncio
async def test_tool_tracking_middleware_appends_tool_name():
    """ToolTrackingMiddleware がツール名を used_tools リストに追加することを確認する"""
    used_tools: list[str] = []
    middleware = ToolTrackingMiddleware(used_tools)

    mock_context = MagicMock()
    mock_context.function.name = "tavily_search"
    mock_next = AsyncMock()

    await middleware.process(mock_context, mock_next)

    mock_next.assert_called_once_with(mock_context)
    assert "tavily_search" in used_tools
