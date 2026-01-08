"""
Unit tests for market data LangChain tools.
Tests tool functions with mocked services.
"""

import pytest
from unittest.mock import patch, Mock

from src.tools.market_data_tools import (
    fetch_stock_price_tool,
    fetch_market_news_tool,
    fetch_stock_fundamentals_tool
)


@pytest.mark.unit
class TestFetchStockPriceTool:
    """Test fetch_stock_price_tool with mocked service."""

    @pytest.fixture
    def mock_market_service(self):
        """Mock MarketService."""
        with patch('src.tools.market_data_tools._market_service') as mock:
            yield mock

    def test_fetch_price_success(self, mock_market_service):
        """Test successful stock price fetch."""
        mock_market_service.get_stock_price.return_value = {
            'current_price': 175.50,
            'previous_close': 173.00,
            'day_high': 176.20,
            'day_low': 174.50,
            'volume': 52000000,
            'currency': 'USD',
            'exchange': 'NASDAQ',
            'timestamp': '2024-12-15 16:00:00'
        }

        result = fetch_stock_price_tool.invoke({'ticker': 'AAPL'})

        assert 'AAPL Stock Price' in result
        assert '$175.50' in result
        assert 'Previous Close: $173.00' in result
        assert 'Change: $2.50 (+1.45%)' in result
        assert 'Day High: $176.20' in result
        assert 'Day Low: $174.50' in result
        assert 'Volume: 52,000,000' in result
        assert 'Currency: USD' in result
        assert 'Exchange: NASDAQ' in result

        mock_market_service.get_stock_price.assert_called_once_with('AAPL', None)

    def test_fetch_price_with_exchange(self, mock_market_service):
        """Test fetching price with specific exchange."""
        mock_market_service.get_stock_price.return_value = {
            'current_price': 420.00,
            'currency': 'USD',
            'exchange': 'NASDAQ',
            'timestamp': '2024-12-15 16:00:00'
        }

        result = fetch_stock_price_tool.invoke({'ticker': 'MSFT', 'exchange': 'NASDAQ'})

        assert 'MSFT Stock Price' in result
        assert '$420.00' in result

        mock_market_service.get_stock_price.assert_called_once_with('MSFT', 'NASDAQ')

    def test_fetch_price_no_data(self, mock_market_service):
        """Test when no price data is available."""
        mock_market_service.get_stock_price.return_value = None

        result = fetch_stock_price_tool.invoke({'ticker': 'INVALID'})

        assert 'Could not fetch price data for INVALID' in result
        assert 'Ticker may be invalid' in result

    def test_fetch_price_minimal_data(self, mock_market_service):
        """Test with minimal price data (only current price)."""
        mock_market_service.get_stock_price.return_value = {
            'current_price': 100.00,
            'timestamp': '2024-12-15 16:00:00'
        }

        result = fetch_stock_price_tool.invoke({'ticker': 'TEST'})

        assert 'TEST Stock Price' in result
        assert '$100.00' in result
        # Should not crash on missing optional fields

    def test_fetch_price_error_handling(self, mock_market_service):
        """Test error handling when service fails."""
        mock_market_service.get_stock_price.side_effect = Exception("API timeout")

        result = fetch_stock_price_tool.invoke({'ticker': 'AAPL'})

        assert 'Error fetching stock price for AAPL' in result
        assert 'API timeout' in result


@pytest.mark.unit
class TestFetchMarketNewsTool:
    """Test fetch_market_news_tool with mocked service."""

    @pytest.fixture
    def mock_market_service(self):
        """Mock MarketService."""
        with patch('src.tools.market_data_tools._market_service') as mock:
            yield mock

    def test_fetch_news_general(self, mock_market_service):
        """Test fetching general market news."""
        mock_market_service.get_market_news.return_value = [
            {
                'title': 'Market rallies on strong earnings',
                'summary': 'Major indices posted gains as tech companies reported better than expected earnings...',
                'source': 'Reuters',
                'published_date': '2024-12-15'
            },
            {
                'title': 'Fed signals rate cuts in 2025',
                'summary': 'Federal Reserve chairman indicated potential rate cuts next year...',
                'source': 'Bloomberg',
                'published_date': '2024-12-14'
            }
        ]

        result = fetch_market_news_tool.invoke({})

        assert 'Recent Market News (2 articles)' in result
        assert 'Market rallies on strong earnings' in result
        assert 'Fed signals rate cuts' in result
        assert 'Reuters' in result
        assert 'Bloomberg' in result

        mock_market_service.get_market_news.assert_called_once_with(None, limit=5)

    def test_fetch_news_ticker_specific(self, mock_market_service):
        """Test fetching ticker-specific news."""
        mock_market_service.get_market_news.return_value = [
            {
                'title': 'Apple announces new product line',
                'summary': 'Apple Inc. unveiled its latest product innovations...',
                'source': 'TechCrunch',
                'published_date': '2024-12-15'
            }
        ]

        result = fetch_market_news_tool.invoke({'ticker': 'AAPL', 'limit': 3})

        assert 'Recent AAPL News (1 articles)' in result
        assert 'Apple announces new product line' in result

        mock_market_service.get_market_news.assert_called_once_with('AAPL', limit=3)

    def test_fetch_news_limit_enforced(self, mock_market_service):
        """Test that limit is enforced to max 10."""
        mock_market_service.get_market_news.return_value = []

        fetch_market_news_tool.invoke({'limit': 100})  # Request 100

        # Should be capped at 10
        mock_market_service.get_market_news.assert_called_once_with(None, limit=10)

    def test_fetch_news_long_summary_truncated(self, mock_market_service):
        """Test that long summaries are truncated."""
        long_summary = 'A' * 250  # 250 characters

        mock_market_service.get_market_news.return_value = [
            {
                'title': 'Test Article',
                'summary': long_summary,
                'source': 'Test Source',
                'published_date': '2024-12-15'
            }
        ]

        result = fetch_market_news_tool.invoke({})

        # Summary should be truncated to 200 chars + "..."
        assert long_summary[:200] in result
        assert '...' in result

    def test_fetch_news_no_results(self, mock_market_service):
        """Test when no news is available."""
        mock_market_service.get_market_news.return_value = []

        result = fetch_market_news_tool.invoke({'ticker': 'AAPL'})

        assert 'No recent news found for AAPL' in result

    def test_fetch_news_error_handling(self, mock_market_service):
        """Test error handling when service fails."""
        mock_market_service.get_market_news.side_effect = Exception("News API error")

        result = fetch_market_news_tool.invoke({})

        assert 'Error fetching market news' in result
        assert 'News API error' in result


@pytest.mark.unit
class TestFetchStockFundamentalsTool:
    """Test fetch_stock_fundamentals_tool with mocked service."""

    @pytest.fixture
    def mock_market_service(self):
        """Mock MarketService."""
        with patch('src.tools.market_data_tools._market_service') as mock:
            yield mock

    def test_fetch_fundamentals_success(self, mock_market_service):
        """Test successful fundamentals fetch."""
        mock_market_service.get_stock_fundamentals.return_value = {
            'company_name': 'Apple Inc.',
            'sector': 'Technology',
            'industry': 'Consumer Electronics',
            'market_cap': 2800000000000,  # 2.8T
            'pe_ratio': 28.5,
            'eps': 6.15,
            'dividend_yield': 0.52,
            'beta': 1.25,
            '52_week_high': 198.23,
            '52_week_low': 164.08,
            'description': 'Apple Inc. designs, manufactures, and markets smartphones, personal computers, tablets, wearables, and accessories worldwide.'
        }

        result = fetch_stock_fundamentals_tool.invoke({'ticker': 'AAPL'})

        assert 'AAPL Fundamentals' in result
        assert 'Company: Apple Inc.' in result
        assert 'Sector: Technology' in result
        assert 'Industry: Consumer Electronics' in result
        assert 'Market Cap: $2800.00B' in result
        assert 'P/E Ratio: 28.50' in result
        assert 'EPS: $6.15' in result
        assert 'Dividend Yield: 0.52%' in result
        assert 'Beta: 1.25' in result
        assert '52-Week High: $198.23' in result
        assert '52-Week Low: $164.08' in result
        assert 'Apple Inc. designs, manufactures' in result

    def test_fetch_fundamentals_market_cap_millions(self, mock_market_service):
        """Test market cap formatting in millions."""
        mock_market_service.get_stock_fundamentals.return_value = {
            'company_name': 'Small Cap Inc.',
            'market_cap': 500000000  # 500M
        }

        result = fetch_stock_fundamentals_tool.invoke({'ticker': 'SMALL'})

        assert 'Market Cap: $500.00M' in result

    def test_fetch_fundamentals_long_description_truncated(self, mock_market_service):
        """Test that long descriptions are truncated."""
        long_description = 'A' * 350  # 350 characters

        mock_market_service.get_stock_fundamentals.return_value = {
            'company_name': 'Test Corp',
            'description': long_description
        }

        result = fetch_stock_fundamentals_tool.invoke({'ticker': 'TEST'})

        # Description should be truncated to 300 chars + "..."
        assert long_description[:300] in result
        assert '...' in result

    def test_fetch_fundamentals_no_data(self, mock_market_service):
        """Test when no fundamentals data is available."""
        mock_market_service.get_stock_fundamentals.return_value = None

        result = fetch_stock_fundamentals_tool.invoke({'ticker': 'INVALID'})

        assert 'Could not fetch fundamentals for INVALID' in result
        assert 'Ticker may be invalid' in result

    def test_fetch_fundamentals_partial_data(self, mock_market_service):
        """Test with partial fundamentals data."""
        mock_market_service.get_stock_fundamentals.return_value = {
            'company_name': 'Minimal Corp',
            'sector': 'Technology'
            # Missing most fields
        }

        result = fetch_stock_fundamentals_tool.invoke({'ticker': 'MIN'})

        assert 'MIN Fundamentals' in result
        assert 'Company: Minimal Corp' in result
        assert 'Sector: Technology' in result
        # Should not crash on missing fields

    def test_fetch_fundamentals_error_handling(self, mock_market_service):
        """Test error handling when service fails."""
        mock_market_service.get_stock_fundamentals.side_effect = Exception("Fundamentals API error")

        result = fetch_stock_fundamentals_tool.invoke({'ticker': 'AAPL'})

        assert 'Error fetching fundamentals for AAPL' in result
        assert 'Fundamentals API error' in result
