# AI Investment Portfolio Agent

Production-ready AI agent for intelligent portfolio management, analysis, and AI-powered investment recommendations.

[![Test Status](https://img.shields.io/badge/tests-599%2F627_passing-brightgreen)](FINAL_TEST_REPORT.md)
[![Coverage](https://img.shields.io/badge/coverage-77%25-yellowgreen)](FINAL_TEST_REPORT.md)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

## 🌟 Key Features

- **Natural Language Interface** - Chat naturally with your portfolio agent
- **Smart Transaction Logging** - "I bought 10 shares of AAPL at $150 yesterday"
- **AI-Powered Recommendations** - Personalized investment suggestions based on your risk tolerance
- **Comprehensive Analytics** - Performance, risk, and diversification metrics
- **Beautiful Reports** - Professional Markdown reports with embedded charts
- **Persistent Memory** - Conversations and context survive across sessions
- **Realized Gains Tracking** - Accurate FIFO cost basis calculation for tax reporting
- **Multi-Currency Support** - USD, EUR, GBP, CZK with automatic conversion
- **Interactive CLI** - Beautiful Rich-based terminal UI with color-coded tables

## 🚀 Quick Start

### Prerequisites

- **Python 3.10 or higher** ([Download here](https://www.python.org/downloads/))
- **OpenAI API key** ([Get one here](https://platform.openai.com/api-keys))
- **Alpha Vantage API key** ([Free tier here](https://www.alphavantage.co/support/#api-key))

### Installation (5 minutes)

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd InvestmentAgent
   ```

2. **Create virtual environment**
   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate

   # Linux/Mac
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure API keys**
   ```bash
   cp .env.example .env
   ```

   Edit `.env` and add your API keys:
   ```ini
   # REQUIRED: Your OpenAI API key
   OPENAI_API_KEY=sk-proj-YOUR_KEY_HERE

   # REQUIRED: Your Alpha Vantage API key (free tier available)
   ALPHA_VANTAGE_API_KEY=YOUR_KEY_HERE

   # ⚠️ IMPORTANT: Set a valid OpenAI model!
   # DO NOT use gpt-5.2 (it doesn't exist!)
   LLM_MODEL=gpt-4-turbo
   # Valid options: gpt-4-turbo (recommended), gpt-4o (latest), gpt-4, gpt-3.5-turbo

   LLM_TEMPERATURE=0.7
   BASE_CURRENCY=USD
   LOG_LEVEL=INFO
   ```

   **⚠️ CRITICAL:** The `.env.example` file contains an invalid model (`gpt-5.2`). You **must** change `LLM_MODEL` to one of these valid options:
   - `gpt-4-turbo` (Recommended - best balance of performance and cost)
   - `gpt-4o` (Latest model, most capable)
   - `gpt-4` (Reliable, well-tested)
   - `gpt-3.5-turbo` (Budget option, faster but less capable)

5. **Initialize database**
   ```bash
   python scripts/init_database.py
   ```

6. **Verify setup (optional but recommended)**
   ```bash
   python scripts/validate_setup.py
   ```

7. **Run the agent!**
   ```bash
   python scripts/run_agent.py
   ```

## 💬 Example Usage

### Transaction Logging

```
You: I bought 50 shares of Microsoft at $380 yesterday

🤖 Agent: I'll log that BUY transaction for MSFT. What were the transaction fees?

You: $7.50

🤖 Agent: Perfect! Transaction saved:
  • MSFT: 50 shares @ $380.00
  • Total cost: $19,007.50 (including $7.50 fees)
  • Date: 2026-01-07
  • Your MSFT position: 50 shares, avg cost $380.15
```

### Portfolio Analysis

```
You: Show me my portfolio

🤖 Agent: Here's your current portfolio:

Portfolio Summary (as of 2026-01-08)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Total Value: $2,936,825
Total Cost:  $2,850,000
Total P&L:   +$86,825 (+3.0%)

Top Holdings:
┏━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━━┓
┃ Ticker ┃ Shares  ┃ Avg Cost  ┃ Value     ┃ Return    ┃
┡━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━━┩
│ AAPL   │ 321     │ $48.50    │ $1,790,428│ +3592.8%  │
│ MSFT   │ 69      │ $27.80    │ $671,617  │ +2317.6%  │
│ GOOGL  │ 12      │ $35.20    │ $3,864    │ +4679.1%  │
└────────┴─────────┴───────────┴───────────┴───────────┘
```

### AI Recommendations

```
You: What should I invest in next?

🤖 Agent: Based on your balanced risk profile and current portfolio, I recommend:

1. **JNJ (Johnson & Johnson)** - $165/share
   - Defensive healthcare stock with 3.2% dividend yield
   - Low correlation with your tech-heavy portfolio
   - Recommended allocation: 5% ($146,841)

2. **VTI (Vanguard Total Market ETF)** - $240/share
   - Broad market diversification
   - Low expense ratio (0.03%)
   - Recommended allocation: 10% ($293,682)

Rationale: Your portfolio is 65% technology sector. Adding defensive
positions would improve risk-adjusted returns and reduce volatility.
```

## 🏗️ Project Structure

```
InvestmentAgent/
├── config/                    # Configuration files
│   ├── settings.py           # Pydantic settings management
│   └── portfolio_config.yaml # Portfolio preferences
├── src/
│   ├── agent/                # LangGraph agent core
│   │   ├── graph.py         # Agent workflow definition
│   │   ├── nodes.py         # Node implementations
│   │   └── state.py         # State schema
│   ├── tools/                # LangChain tools for agent
│   ├── data/                 # Database layer
│   │   ├── models.py        # SQLAlchemy models
│   │   ├── repositories.py  # Data access patterns
│   │   └── database.py      # DB connection & session
│   ├── services/             # Business logic
│   │   ├── transaction_service.py
│   │   ├── portfolio_service.py
│   │   ├── market_data_service.py
│   │   ├── preferences_service.py
│   │   └── recommendation_service.py
│   ├── analytics/            # Portfolio analysis
│   │   ├── performance.py   # Performance metrics
│   │   ├── risk.py          # Risk calculations
│   │   └── diversification.py
│   ├── visualization/        # Chart generation
│   ├── reporting/            # Report assembly
│   ├── integrations/         # External APIs
│   ├── memory/               # Persistent conversation memory
│   │   └── custom_checkpointer.py  # SqliteSaver with custom serialization
│   └── utils/                # Utilities
├── data/                     # Data storage
│   ├── portfolio.db         # Main SQLite database
│   ├── agent_checkpoints.db # LangGraph conversation state
│   ├── reports/             # Generated Markdown reports
│   ├── charts/              # Generated PNG charts
│   └── sessions/            # CLI session history
├── scripts/                  # Utility scripts
│   ├── run_agent.py         # Main CLI entry point
│   ├── init_database.py     # Database initialization
│   ├── validate_setup.py    # Setup validation
│   ├── migrate_db.py        # Database migrations
│   ├── test_realized_gains.py   # Realized gains tests
│   ├── test_preferences.py      # Preferences integration tests
│   └── test_cli_simple.py       # CLI session persistence tests
└── tests/                    # Test suite (627 tests)
    ├── unit/                 # Unit tests
    ├── integration/          # Integration tests
    └── conftest.py          # Pytest fixtures
```

## 📊 Current Status

**Implementation**: 85% complete (Production-ready for single-user deployment)

### Completed Features ✅

- **✅ Phase 1: Foundation** (Database, Models, Config, Logging)
- **✅ Phase 2: Core Services** (Transactions, Portfolio, Market Data, Currency)
- **✅ Phase 3: Analytics** (Performance, Risk, Diversification, Benchmarking)
- **✅ Phase 4: LangGraph Agent** (Workflow, Nodes, Tools, Memory)
- **✅ Phase 5: Reporting & Visualization** (Charts, Reports, Recommendations)
- **✅ Week 1: Interactive CLI** (Rich UI, Session Management, Command System)
- **✅ Week 2: Advanced Features**
  - SqliteSaver persistent memory (custom serialization for LangChain messages)
  - User preferences system (risk tolerance, investment goals)
  - Realized gains tracking (FIFO cost basis calculation)

### Test Coverage

- **599 out of 627 tests passing** (95.5%)
- **77% code coverage**
- Comprehensive test suite with fixtures and mocks
- Integration tests for critical workflows

### In Progress / Planned 📋

- **Google Sheets Integration** - Import transactions from spreadsheets
- **Web UI** - Browser-based interface (complementing CLI)
- **Multi-user Support** - User authentication and separate portfolios
- **Advanced Tax Reporting** - Wash sale detection, tax loss harvesting
- **Mobile App** - iOS/Android companion app

## 📖 Documentation

### Getting Started
- **[Getting Started Guide](GETTING_STARTED.md)** - Step-by-step tutorial for beginners
- **[Features Documentation](FEATURES.md)** - Complete feature reference with examples
- **[CLI User Guide](CLI_README.md)** - Command reference and CLI usage

### Implementation Notes
- **[SqliteSaver Implementation](SQLITESAVER_NOTES.md)** - Custom checkpointer for persistent memory
- **[User Preferences](PREFERENCES_IMPLEMENTATION.md)** - Risk tolerance and investment goals
- **[Realized Gains Tracking](REALIZED_GAINS_IMPLEMENTATION.md)** - FIFO cost basis calculation
- **[Week 2 Integration Testing](WEEK2_DAY4-5_INTEGRATION_TESTING.md)** - Advanced features testing

### Technical Documentation
- **[Implementation Log](IMPLEMENTATION_LOG.md)** - Development history and decisions
- **[Final Test Report](FINAL_TEST_REPORT.md)** - Comprehensive test results
- **[Test Inventory](TEST_INVENTORY.md)** - Test suite documentation

### Quick Reference (Czech)
- **[QUICKSTART.md](QUICKSTART.md)** - Czech language quick start guide

## 🧪 Running Tests

### Full Test Suite

```bash
# Run all tests
pytest tests/

# Run with coverage report
pytest tests/ --cov=src --cov-report=html

# Run specific test category
pytest tests/unit/test_services/
pytest tests/integration/
```

### Specific Feature Tests

```bash
# Test realized gains tracking
python scripts/test_realized_gains.py

# Test user preferences integration
python scripts/test_preferences.py

# Test CLI session persistence
python scripts/test_cli_simple.py
```

### Validate Setup

```bash
# Check all dependencies and configuration
python scripts/validate_setup.py
```

Expected output:
```
✓ Python version (3.10+)
✓ Virtual environment active
✓ All dependencies installed
✓ OpenAI API key configured
✓ Alpha Vantage API key configured
✓ Database initialized
✓ All services operational
```

## 🔧 Configuration

### Environment Variables (.env)

| Variable | Required | Description | Default |
|----------|----------|-------------|---------|
| `OPENAI_API_KEY` | **Yes** | Your OpenAI API key | - |
| `ALPHA_VANTAGE_API_KEY` | **Yes** | Your Alpha Vantage API key | - |
| `LLM_MODEL` | **Yes** | OpenAI model to use | `gpt-4-turbo` |
| `LLM_TEMPERATURE` | No | Creativity level (0.0-2.0) | `0.7` |
| `BASE_CURRENCY` | No | Your preferred currency | `USD` |
| `LOG_LEVEL` | No | Logging verbosity | `INFO` |
| `CACHE_TTL_MINUTES` | No | Market data cache duration | `30` |
| `DATABASE_PATH` | No | SQLite database location | `data/portfolio.db` |

### User Preferences

Customize the agent's behavior through the preferences service:

```python
from src.services.preferences_service import PreferencesService

service = PreferencesService()

# Update your investment preferences
service.update_preferences(
    "default",  # user_id
    risk_tolerance="balanced",  # conservative, balanced, aggressive
    investment_goals=["growth", "income"],
    time_horizon_years=10
)
```

**Risk Tolerance Options:**
- `conservative` - Focus on stability, low volatility, dividend income
- `balanced` - Mix of growth and stability (default)
- `aggressive` - Higher growth potential, accepts more risk

**Investment Goals:**
- `growth` - Capital appreciation
- `income` - Dividend/interest income
- `preservation` - Wealth preservation
- `speculation` - High-risk/high-reward opportunities

The agent automatically tailors recommendations to your preferences!

## 📈 Analytics & Metrics

The agent provides comprehensive portfolio analytics:

### Performance Metrics
- Returns: Daily, Weekly, Monthly, YTD, All-time, CAGR
- Risk-adjusted returns: Sharpe ratio, Sortino ratio
- Benchmark comparison (S&P 500, custom benchmarks)

### Risk Analysis
- Volatility (standard deviation)
- Beta (market sensitivity)
- Value at Risk (VaR)
- Maximum drawdown
- Correlation matrix

### Diversification
- Sector allocation
- Geographic distribution
- Asset class breakdown
- Concentration risk
- Position sizing

### Realized Gains Tracking (FIFO)
- Automatic cost basis calculation on SELL transactions
- Holding period tracking for tax purposes
- Total realized gains/losses aggregation
- Integration with portfolio reports

## 🎨 Visualization

The agent generates beautiful charts for reports:

- **Portfolio composition** (pie charts)
- **Performance over time** (line charts)
- **Sector allocation** (stacked bar charts)
- **Risk metrics** (heat maps)
- **Drawdown analysis** (area charts)

All charts are:
- High resolution PNG format
- Consistent visual styling
- Embedded in Markdown reports
- Color-coded for clarity

## 🔌 API Integrations

### Market Data Sources

1. **Yahoo Finance** (Primary)
   - Historical prices and dividends
   - Free, no API key required
   - Uses `yfinance` library

2. **Alpha Vantage** (Secondary)
   - Real-time quotes
   - Fundamental data
   - Free tier: 25 requests/day
   - Premium: $49.99/month for 75 req/min

### Future Integrations

- **Google Sheets** - Import transactions from spreadsheets
- **Polygon.io** - Professional market data
- **Financial news APIs** - Market sentiment analysis

## 🐛 Troubleshooting

### Common Issues

**Error: "Invalid model gpt-5.2"**
```
Solution: Edit .env and change LLM_MODEL to a valid model:
LLM_MODEL=gpt-4-turbo
```

**Error: "OpenAI API Key not found"**
```
Solution: Check your .env file has:
OPENAI_API_KEY=sk-proj-YOUR_ACTUAL_KEY
```

**Error: "Alpha Vantage rate limit exceeded"**
```
Explanation: Free tier allows 25 requests/day
Solutions:
1. Wait 24 hours for reset
2. Increase cache: CACHE_TTL_MINUTES=60
3. Upgrade to premium tier
4. Use fewer stocks in portfolio
```

**Error: "Database locked"**
```
Solution: Only run one agent instance at a time
1. Close all agent windows
2. Delete data/portfolio.db-journal if it exists
3. Restart agent
```

**Unicode errors on Windows**
```
Solution: Use Windows Terminal or PowerShell instead of CMD
The validation script may show encoding errors - this is cosmetic only
```

### Getting Help

1. Check the [Getting Started Guide](GETTING_STARTED.md)
2. Review the [Features Documentation](FEATURES.md)
3. Read implementation notes for specific features
4. Search existing issues (if GitHub repo)
5. Create a new issue with:
   - Error message
   - Python version
   - Operating system
   - Steps to reproduce

## 🤝 Contributing

Contributions are welcome! To contribute:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass (`pytest tests/`)
6. Commit your changes (`git commit -m 'Add amazing feature'`)
7. Push to the branch (`git push origin feature/amazing-feature`)
8. Open a Pull Request

### Development Setup

```bash
# Install development dependencies
pip install -r requirements-dev.txt

# Run tests with coverage
pytest tests/ --cov=src --cov-report=html

# Check code style
flake8 src/ tests/
black src/ tests/ --check

# Type checking
mypy src/
```

## 📝 License

MIT License - see [LICENSE](LICENSE) file for details

## 🙏 Acknowledgments

This project is built with amazing open-source tools:

- **[LangChain](https://github.com/langchain-ai/langchain)** - AI orchestration framework
- **[LangGraph](https://github.com/langchain-ai/langgraph)** - Stateful agent workflows
- **[OpenAI GPT-4](https://openai.com/)** - Language model intelligence
- **[Rich](https://github.com/Textualize/rich)** - Beautiful terminal UI
- **[SQLAlchemy](https://www.sqlalchemy.org/)** - Database ORM
- **[yfinance](https://github.com/ranaroussi/yfinance)** - Yahoo Finance market data
- **[Pydantic](https://docs.pydantic.dev/)** - Data validation
- **[pytest](https://pytest.org/)** - Testing framework
- **[matplotlib](https://matplotlib.org/)** & **[seaborn](https://seaborn.pydata.org/)** - Visualization

## 📞 Support

For questions, issues, or feature requests:

- **GitHub Issues**: [Create an issue](https://github.com/your-repo/issues) (if applicable)
- **Documentation**: Check the `docs/` folder and implementation notes
- **Email**: [your-email@example.com]

---

**Current Version**: 1.0 (Week 2 Complete)
**Last Updated**: 2026-01-08
**Status**: ✅ Production-ready for single-user deployment
**Test Coverage**: 599/627 tests passing (95.5%), 77% coverage

---

💡 **Pro Tip**: Start with the [Getting Started Guide](GETTING_STARTED.md) for a step-by-step tutorial!
