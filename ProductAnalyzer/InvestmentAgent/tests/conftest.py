"""
Shared pytest fixtures for all tests.
Provides database fixtures, service mocks, and test data.
"""

import pytest
import warnings
import numpy as np
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from unittest.mock import Mock, patch

# Suppress ALL third-party warnings during import
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=Warning, module="pyparsing")
warnings.filterwarnings("ignore", category=Warning, module="matplotlib")
warnings.filterwarnings("ignore", category=Warning, module="sqlalchemy")

# Configure matplotlib to use non-interactive backend
try:
    import matplotlib
    matplotlib.use('Agg')
except ImportError:
    pass

from src.data.models import Base
from src.data.database import Database


# ============================================================================
# Database Fixtures
# ============================================================================

@pytest.fixture(scope="function")
def temp_db_engine():
    """
    Create temporary in-memory SQLite database engine.

    Yields:
        SQLAlchemy Engine instance with all tables created
    """
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(temp_db_engine):
    """
    Create database session with automatic rollback.

    Each test gets a fresh session that is rolled back after the test completes,
    ensuring test isolation.

    Args:
        temp_db_engine: In-memory database engine

    Yields:
        SQLAlchemy Session instance
    """
    Session = sessionmaker(bind=temp_db_engine)
    session = Session()

    yield session

    # Rollback and close after test
    session.rollback()
    session.close()


@pytest.fixture
def db_with_data(db_session, sample_transactions):
    """
    Database session pre-populated with sample transaction data.

    Args:
        db_session: Database session
        sample_transactions: Sample transaction data

    Returns:
        Database session with sample data loaded
    """
    from src.data.models import Transaction

    for txn_data in sample_transactions:
        txn = Transaction(**txn_data)
        db_session.add(txn)

    db_session.commit()

    return db_session


# ============================================================================
# Sample Data Fixtures
# ============================================================================

@pytest.fixture
def sample_transactions():
    """
    Deterministic transaction data for testing.

    Returns:
        List of transaction dictionaries
    """
    return [
        {
            "ticker": "AAPL",
            "transaction_type": "BUY",
            "quantity": 10.0,
            "price": 150.00,
            "transaction_date": datetime(2024, 1, 15),
            "currency": "USD",
            "exchange": "NASDAQ",
            "fees": 5.00,
            "notes": "Initial AAPL purchase"
        },
        {
            "ticker": "MSFT",
            "transaction_type": "BUY",
            "quantity": 5.0,
            "price": 380.00,
            "transaction_date": datetime(2024, 1, 20),
            "currency": "USD",
            "exchange": "NASDAQ",
            "fees": 3.00,
            "notes": "Initial MSFT purchase"
        },
        {
            "ticker": "VTI",
            "transaction_type": "BUY",
            "quantity": 15.0,
            "price": 200.00,
            "transaction_date": datetime(2024, 2, 1),
            "currency": "USD",
            "exchange": "NYSE",
            "fees": 0.00,
            "notes": "ETF purchase"
        }
    ]


@pytest.fixture
def sample_portfolio():
    """
    Fixed portfolio data for reproducible tests.

    Returns:
        List of position dictionaries
    """
    return [
        {
            "ticker": "AAPL",
            "quantity": 10.0,
            "avg_cost_basis": 150.50,
            "current_value_base_currency": 1755.00,
            "sector": "Technology",
            "asset_type": "STOCK",
            "currency": "USD",
            "exchange": "NASDAQ"
        },
        {
            "ticker": "MSFT",
            "quantity": 5.0,
            "avg_cost_basis": 380.60,
            "current_value_base_currency": 2100.00,
            "sector": "Technology",
            "asset_type": "STOCK",
            "currency": "USD",
            "exchange": "NASDAQ"
        },
        {
            "ticker": "VTI",
            "quantity": 15.0,
            "avg_cost_basis": 200.00,
            "current_value_base_currency": 3300.00,
            "sector": "Diversified",
            "asset_type": "ETF",
            "currency": "USD",
            "exchange": "NYSE"
        }
    ]


@pytest.fixture
def sample_returns():
    """
    Generate deterministic returns data for testing.

    Returns:
        List of daily returns (252 trading days)
    """
    np.random.seed(42)  # Fixed seed for reproducibility
    return np.random.normal(0.001, 0.02, 252).tolist()


@pytest.fixture
def sample_portfolio_history():
    """
    Generate sample portfolio value history.

    Returns:
        List of dictionaries with date and value
    """
    base_value = 10000.0
    dates = [datetime(2024, 1, 1) + timedelta(days=i) for i in range(100)]

    # Create portfolio with growth and a drawdown period
    values = []
    for i in range(100):
        if i < 50:
            # Growth phase
            value = base_value + (i * 50)
        else:
            # Drawdown and recovery
            drawdown = ((i - 50) ** 2) * 0.5
            value = base_value + (50 * 50) - drawdown
        values.append(value)

    return [{"date": d, "value": v} for d, v in zip(dates, values)]


# ============================================================================
# Service Mocks
# ============================================================================

@pytest.fixture
def mock_market_service(monkeypatch):
    """
    Mock MarketService to avoid real API calls.

    Provides deterministic price data for common tickers.

    Args:
        monkeypatch: pytest monkeypatch fixture
    """
    def mock_get_current_price(self, ticker, use_cache=True):
        """Mock price fetching"""
        prices = {
            "AAPL": 175.50,
            "MSFT": 420.00,
            "VTI": 220.00,
            "GOOGL": 140.00,
            "AMZN": 178.00
        }
        return {
            "price": prices.get(ticker, 100.0),
            "currency": "USD",
            "source": "mock",
            "timestamp": datetime.now()
        }

    def mock_get_cache_stats(self):
        """Mock cache stats"""
        return {
            "total_entries": 5,
            "fresh_entries": 5,
            "stale_entries": 0
        }

    # Patch the MarketService methods
    monkeypatch.setattr(
        "src.services.market_service.MarketService.get_current_price",
        mock_get_current_price
    )
    monkeypatch.setattr(
        "src.services.market_service.MarketService.get_cache_stats",
        mock_get_cache_stats
    )


@pytest.fixture
def mock_currency_service(monkeypatch):
    """
    Mock CurrencyService to avoid real API calls.

    Provides fixed exchange rates for testing.

    Args:
        monkeypatch: pytest monkeypatch fixture
    """
    def mock_convert(self, amount, from_currency, to_currency):
        """Mock currency conversion"""
        # Fixed exchange rates
        rates = {
            ("USD", "EUR"): 0.92,
            ("EUR", "USD"): 1.09,
            ("USD", "CZK"): 22.5,
            ("CZK", "USD"): 0.0444,
            ("USD", "GBP"): 0.79,
            ("GBP", "USD"): 1.27
        }

        if from_currency == to_currency:
            return amount

        rate = rates.get((from_currency, to_currency), 1.0)
        return amount * rate

    def mock_normalize_to_base(self, amount, currency):
        """Mock normalization to base currency (USD)"""
        if currency == "USD":
            return amount
        return mock_convert(None, amount, currency, "USD")

    monkeypatch.setattr(
        "src.services.currency_service.CurrencyService.convert",
        mock_convert
    )
    monkeypatch.setattr(
        "src.services.currency_service.CurrencyService.normalize_to_base",
        mock_normalize_to_base
    )


@pytest.fixture
def mock_llm(monkeypatch):
    """
    Mock LLM (OpenAI) to return deterministic responses.

    Classifies user intent based on keyword matching.

    Args:
        monkeypatch: pytest monkeypatch fixture
    """
    from langchain_core.messages import AIMessage

    def mock_invoke(self, messages):
        """Mock LLM invocation"""
        # Get the last message content
        content = messages[-1].content.lower() if messages else ""

        # Simple keyword-based classification
        if "portfolio" in content or "value" in content or "positions" in content:
            return AIMessage(content="query_portfolio")
        elif "buy" in content or "sell" in content or "transaction" in content:
            return AIMessage(content="log_transaction")
        elif "report" in content or "analysis" in content:
            return AIMessage(content="generate_report")
        elif "price" in content or "market" in content or "news" in content:
            return AIMessage(content="market_data")
        else:
            return AIMessage(content="general_chat")

    # Mock the LLM class
    mock_llm_instance = Mock()
    mock_llm_instance.invoke = mock_invoke

    # You'll need to patch the actual LLM import location
    # This is a placeholder - adjust based on actual import path
    try:
        monkeypatch.setattr(
            "src.agent.prompts._llm",
            mock_llm_instance
        )
    except AttributeError:
        pass  # LLM not yet implemented


# ============================================================================
# Agent Fixtures
# ============================================================================

@pytest.fixture
def test_agent_state():
    """
    Create initial AgentState for testing.

    Returns:
        Fresh AgentState dictionary
    """
    from src.agent.state import create_initial_state
    return create_initial_state()


@pytest.fixture
def mock_checkpointer():
    """
    Create in-memory checkpointer for testing.

    Returns:
        MemorySaver instance
    """
    from langgraph.checkpoint.memory import MemorySaver
    return MemorySaver()


# ============================================================================
# Cleanup Fixtures
# ============================================================================

@pytest.fixture(autouse=True)
def cleanup_matplotlib():
    """
    Auto-close matplotlib figures after each test.

    Prevents memory leaks and resource warnings.
    """
    yield
    try:
        import matplotlib.pyplot as plt
        plt.close('all')
    except ImportError:
        pass


@pytest.fixture(autouse=True)
def reset_random_seed():
    """
    Reset numpy random seed before each test.

    Ensures deterministic behavior in tests using random data.
    """
    np.random.seed(42)
    yield
    # Optionally reset again after test
    np.random.seed(42)


# ============================================================================
# Phase 5: Visualization & Reporting Fixtures
# ============================================================================

@pytest.fixture
def sample_portfolio_summary():
    """
    Complete portfolio summary for report generation.

    Returns:
        Dictionary with portfolio summary data
    """
    return {
        'total_positions': 3,
        'total_value': 7155.00,
        'total_cost': 5903.00,
        'total_unrealized_gain': 1252.00,
        'total_unrealized_gain_percent': 21.21,
        'positions': [
            {
                'ticker': 'AAPL',
                'quantity': 10.0,
                'avg_cost_basis': 150.50,
                'current_price': 175.50,
                'current_value_base_currency': 1755.00,
                'unrealized_gain': 250.00,
                'unrealized_gain_percent': 16.61,
                'sector': 'Technology',
                'asset_type': 'STOCK',
                'currency': 'USD',
                'exchange': 'NASDAQ'
            },
            {
                'ticker': 'MSFT',
                'quantity': 5.0,
                'avg_cost_basis': 380.60,
                'current_price': 420.00,
                'current_value_base_currency': 2100.00,
                'unrealized_gain': 197.00,
                'unrealized_gain_percent': 10.35,
                'sector': 'Technology',
                'asset_type': 'STOCK',
                'currency': 'USD',
                'exchange': 'NASDAQ'
            },
            {
                'ticker': 'VTI',
                'quantity': 15.0,
                'avg_cost_basis': 200.00,
                'current_price': 220.00,
                'current_value_base_currency': 3300.00,
                'unrealized_gain': 300.00,
                'unrealized_gain_percent': 10.00,
                'sector': 'Diversified',
                'asset_type': 'ETF',
                'currency': 'USD',
                'exchange': 'NYSE'
            }
        ]
    }


@pytest.fixture
def sample_analysis_results():
    """
    Sample analytics results for testing.

    Returns:
        Dictionary with performance, diversification, and risk data
    """
    return {
        'performance': {
            'total_return': 1252.00,
            'total_return_percent': 21.21,
            'unrealized_return_percent': 21.21,
            'realized_return_percent': 0.0,
            'volatility': 15.5,
            'sharpe_ratio': 1.37,
            'sortino_ratio': 1.85,
            'max_drawdown_percent': -8.5
        },
        'diversification': {
            'sector_count': 2,
            'sector_allocation': {
                'Technology': 53.9,
                'Diversified': 46.1
            },
            'top_5_concentration': 100.0,
            'herfindahl_index': 0.5055,
            'asset_allocation': {
                'STOCK': 53.9,
                'ETF': 46.1
            }
        },
        'risk': {
            'portfolio_beta': 1.05,
            'var_95': 357.75,
            'cvar_95': 536.62
        }
    }


@pytest.fixture
def sample_recommendations():
    """
    Sample LLM recommendations for testing.

    Returns:
        List of recommendation dictionaries
    """
    return [
        {
            'ticker': 'AAPL',
            'action': 'HOLD',
            'reasoning': 'Strong performer in technology sector with solid fundamentals. Current allocation appropriate.',
            'confidence': 0.85
        },
        {
            'ticker': 'MSFT',
            'action': 'BUY',
            'reasoning': 'Underweight in portfolio relative to market cap. Good growth potential in cloud computing.',
            'confidence': 0.75
        },
        {
            'ticker': 'GOOGL',
            'action': 'BUY',
            'reasoning': 'Missing from portfolio. Would improve diversification within technology sector.',
            'confidence': 0.70
        },
        {
            'ticker': 'VTI',
            'action': 'HOLD',
            'reasoning': 'ETF provides good diversification. Maintain current allocation.',
            'confidence': 0.80
        }
    ]


@pytest.fixture
def mock_recommendation_service(monkeypatch):
    """
    Mock RecommendationService to avoid LLM API calls.

    Args:
        monkeypatch: pytest monkeypatch fixture
    """
    def mock_generate_recommendations(self, portfolio_summary, analysis_results,
                                     market_news=None, user_strategy='balanced'):
        """Mock recommendation generation"""
        return [
            {
                'ticker': 'AAPL',
                'action': 'HOLD',
                'reasoning': 'Strong performer in technology sector.',
                'confidence': 0.85
            },
            {
                'ticker': 'MSFT',
                'action': 'BUY',
                'reasoning': 'Good growth potential.',
                'confidence': 0.75
            }
        ]

    def mock_generate_strategy_assessment(self, portfolio_summary, analysis_results,
                                          user_strategy='balanced'):
        """Mock strategy assessment"""
        return "Portfolio is well-aligned with balanced strategy. Diversification is adequate with room for improvement."

    def mock_parse_recommendations(self, llm_response):
        """Mock recommendation parsing"""
        # Parse test response format
        recommendations = []
        sections = llm_response.split('---')

        for section in sections:
            if not section.strip():
                continue

            ticker = None
            action = None
            reasoning = None
            confidence = 0.75

            for line in section.split('\n'):
                line = line.strip()
                if line.startswith('TICKER:'):
                    ticker = line.replace('TICKER:', '').strip()
                elif line.startswith('ACTION:'):
                    action = line.replace('ACTION:', '').strip().upper()
                elif line.startswith('REASONING:'):
                    reasoning = line.replace('REASONING:', '').strip()
                elif line.startswith('CONFIDENCE:'):
                    try:
                        confidence = float(line.replace('CONFIDENCE:', '').strip())
                    except ValueError:
                        confidence = 0.75

            if ticker and action in ['BUY', 'SELL', 'HOLD'] and reasoning:
                recommendations.append({
                    'ticker': ticker,
                    'action': action,
                    'reasoning': reasoning,
                    'confidence': confidence
                })

        return recommendations

    monkeypatch.setattr(
        "src.services.recommendation_service.RecommendationService.generate_recommendations",
        mock_generate_recommendations
    )
    monkeypatch.setattr(
        "src.services.recommendation_service.RecommendationService.generate_strategy_assessment",
        mock_generate_strategy_assessment
    )
    monkeypatch.setattr(
        "src.services.recommendation_service.RecommendationService._parse_recommendations",
        mock_parse_recommendations
    )


@pytest.fixture
def temp_chart_dir(tmp_path):
    """
    Create temporary directory for chart output.

    Args:
        tmp_path: pytest tmp_path fixture

    Returns:
        Path to temporary chart directory
    """
    chart_dir = tmp_path / "charts"
    chart_dir.mkdir(parents=True, exist_ok=True)
    return chart_dir


@pytest.fixture
def temp_report_dir(tmp_path):
    """
    Create temporary directory for report output.

    Args:
        tmp_path: pytest tmp_path fixture

    Returns:
        Path to temporary report directory
    """
    report_dir = tmp_path / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    return report_dir
