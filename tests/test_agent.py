import pytest
from unittest.mock import AsyncMock, MagicMock, patch


def test_create_agent_returns_agent():
    """create_agent() がエージェントオブジェクトを返すことを確認する"""
    mock_agent = MagicMock()
    mock_client = MagicMock()
    mock_client.as_agent.return_value = mock_agent

    with patch("api.agent.OpenAIChatClient", return_value=mock_client):
        from api.agent import create_agent
        agent = create_agent()

    mock_client.as_agent.assert_called_once()
    call_kwargs = mock_client.as_agent.call_args.kwargs
    assert call_kwargs["name"] == "ResearchAgent"
    assert "tavily_search" in str(call_kwargs["tools"])
    assert agent is mock_agent


@pytest.mark.asyncio
async def test_tavily_search_formats_results():
    """tavily_search ツールが検索結果を整形して返すことを確認する"""
    from unittest.mock import MagicMock
    from api.agent import tavily_search

    mock_ctx = MagicMock()
    used_tools: list[str] = []
    mock_ctx.kwargs = {"used_tools": used_tools}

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
        result = await tavily_search("AI ニュース", mock_ctx)

    assert "AIニュース" in result
    assert "https://example.com/ai" in result
    assert "最新の AI 動向" in result
    assert "tavily_search" in used_tools


@pytest.mark.asyncio
async def test_tavily_search_handles_empty_results():
    """検索結果が空の場合にメッセージを返すことを確認する"""
    from unittest.mock import MagicMock
    from api.agent import tavily_search

    mock_ctx = MagicMock()
    mock_ctx.kwargs = {"used_tools": []}

    with patch("api.agent._tavily_client") as mock_tavily:
        mock_tavily.search.return_value = {"results": []}
        result = await tavily_search("unknown query", mock_ctx)

    assert "見つかりませんでした" in result
