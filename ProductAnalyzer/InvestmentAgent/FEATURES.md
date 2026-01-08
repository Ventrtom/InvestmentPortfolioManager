# Investment Portfolio Agent - Features Documentation

Complete guide to all features with usage examples and technical details.

**Version:** 1.0 (Week 2 Complete)
**Last Updated:** 2026-01-08

---

## Table of Contents

1. [Transaction Management](#1-transaction-management)
2. [Portfolio Tracking](#2-portfolio-tracking)
3. [Market Data Integration](#3-market-data-integration)
4. [Analytics & Reporting](#4-analytics--reporting)
5. [AI-Powered Recommendations](#5-ai-powered-recommendations)
6. [User Preferences](#6-user-preferences)
7. [Realized Gains Tracking](#7-realized-gains-tracking)
8. [Persistent Memory](#8-persistent-memory)
9. [Visualization](#9-visualization)
10. [CLI Interface](#10-cli-interface)
11. [Feature Status Matrix](#feature-status-matrix)
12. [API Reference](#api-reference)

---

## 1. Transaction Management

### Overview

Log, edit, and manage all your investment transactions through natural language or structured commands.

### Supported Transaction Types

- **BUY** - Purchase shares (increases position)
- **SELL** - Sell shares (decreases position, calculates realized gains)
- **DIVIDEND** - Dividend payments received
- **FEE** - Brokerage fees and commissions

### Features

✅ Natural language transaction logging
✅ Automatic position calculation and updates
✅ Duplicate detection (prevents double-entry)
✅ Transaction validation (dates, prices, quantities)
✅ Edit and delete transactions
✅ Filter by ticker, type, date range
✅ FIFO cost basis for realized gains
✅ Multi-currency support

### Usage Examples

#### Add Transaction - Natural Language

```
You: I bought 50 shares of Microsoft at $380 yesterday

Agent: I'll log that BUY transaction for MSFT. What were the fees?

You: $7.50

Agent: Perfect! Transaction saved:
  • MSFT: 50 shares @ $380.00
  • Total cost: $19,007.50 (including $7.50 fees)
  • Date: 2026-01-07
  • Your MSFT position: 50 shares, avg cost $380.15
```

#### Add Transaction - Programmatic

```python
from src.services.transaction_service import TransactionService

service = TransactionService()

result = service.add_transaction(
    ticker="AAPL",
    transaction_type="BUY",
    quantity=10,
    price=150.00,
    transaction_date="2026-01-05",
    fees=5.00,
    notes="Initial investment"
)

print(f"Transaction ID: {result['id']}")
print(f"Position updated: {result['quantity']} shares")
```

#### List Transactions

**Natural language:**
```
You: Show me all my Apple transactions from last month
```

**Programmatic:**
```python
from datetime import datetime, timedelta
from src.data.repositories import TransactionRepository
from src.data.database import get_database

db = get_database()
with db.session_scope() as session:
    transactions = TransactionRepository.get_all(
        session,
        ticker="AAPL",
        start_date=datetime.now() - timedelta(days=30),
        end_date=datetime.now()
    )

    for txn in transactions:
        print(f"{txn.transaction_date}: {txn.transaction_type} "
              f"{txn.quantity} @ ${txn.price}")
```

#### Delete Transaction

```python
service = TransactionService()
service.delete_transaction(transaction_id=42)
```

### Technical Details

**Service:** `TransactionService` in [src/services/transaction_service.py](src/services/transaction_service.py)
**Tools:** `add_transaction_tool`, `list_transactions_tool`
**Database Table:** `transactions`
**Model:** `Transaction` in [src/data/models.py](src/data/models.py)

**Transaction Schema:**
```python
{
    "id": int,
    "ticker": str,
    "transaction_type": str,  # BUY, SELL, DIVIDEND, FEE
    "quantity": float,
    "price": float,
    "transaction_date": datetime,
    "fees": float,
    "notes": str,
    "created_at": datetime,
    "updated_at": datetime
}
```

---

## 2. Portfolio Tracking

### Overview

Real-time portfolio valuation with position aggregation, cost basis calculation, and P&L tracking.

### Features

✅ Real-time portfolio valuation
✅ Position aggregation from transactions
✅ Average cost basis per position
✅ Unrealized P&L (open positions)
✅ Realized P&L (from SELL transactions)
✅ Multi-currency support (USD, EUR, GBP, CZK)
✅ Sector and asset allocation
✅ Top holdings analysis
✅ Historical portfolio value tracking

### Usage Examples

#### Quick Portfolio Summary

```
You: /portfolio

Agent:
Portfolio Summary (as of 2026-01-08)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Total Value: $2,936,825
Total Cost:  $2,850,000
Total P&L:   +$86,825 (+3.0%)
Realized Gains: $15,342.50

Holdings (7 positions):

┏━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━━┓
┃ Ticker ┃ Shares  ┃ Avg Cost  ┃ Value     ┃ Return    ┃
┡━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━━┩
│ AAPL   │ 321     │ $48.50    │ $1,790,428│ +3592.8%  │
│ MSFT   │ 69      │ $27.80    │ $671,617  │ +2317.6%  │
│ GOOGL  │ 12      │ $35.20    │ $3,864    │ +4679.1%  │
│ AMZN   │ 45      │ $62.30    │ $245,070  │ +8633.5%  │
│ TSLA   │ 18      │ $145.00   │ $78,408   │ +199.4%   │
│ VOO    │ 15      │ $385.00   │ $98,175   │ +70.1%    │
│ VTI    │ 8       │ $235.00   │ $49,263   │ +162.0%   │
└────────┴─────────┴───────────┴───────────┴───────────┘

Sector Allocation:
• Technology: 85.2%
• Consumer Cyclical: 8.4%
• Diversified (ETFs): 6.4%
```

#### Get Portfolio Programmatically

```python
from src.services.portfolio_service import PortfolioService

service = PortfolioService()

# Get complete portfolio summary
summary = service.get_portfolio_summary()

print(f"Total Value: ${summary['total_value']:,.2f}")
print(f"Total Cost: ${summary['total_cost']:,.2f}")
print(f"Total P&L: ${summary['total_pnl']:,.2f} ({summary['total_pnl_percent']:.2f}%)")

# List all positions
for position in summary['positions']:
    print(f"{position['ticker']}: {position['quantity']} shares, "
          f"value ${position['current_value']:,.2f}, "
          f"return {position['pnl_percent']:.2f}%")
```

#### Get Specific Position

```python
position = service.get_position("AAPL")

if position:
    print(f"AAPL Position:")
    print(f"  Shares: {position.quantity}")
    print(f"  Avg cost: ${position.avg_cost_basis:.2f}")
    print(f"  Total cost: ${position.total_cost:.2f}")
    print(f"  Current value: ${position.current_value:.2f}")
    print(f"  Unrealized P&L: ${position.unrealized_pnl:.2f}")
```

### Technical Details

**Service:** `PortfolioService` in [src/services/portfolio_service.py](src/services/portfolio_service.py)
**Tools:** `get_portfolio_summary_tool`
**Database Table:** `positions`
**Model:** `Position` in [src/data/models.py](src/data/models.py)

**Position Schema:**
```python
{
    "id": int,
    "ticker": str,
    "quantity": float,
    "avg_cost_basis": float,  # Average purchase price per share
    "total_cost": float,  # Total amount invested (including fees)
    "current_price": float,  # Latest market price
    "current_value": float,  # quantity × current_price
    "unrealized_pnl": float,  # current_value - total_cost
    "unrealized_pnl_percent": float,
    "updated_at": datetime
}
```

---

## 3. Market Data Integration

### Overview

Real-time and historical market data from multiple sources with intelligent caching.

### Data Sources

1. **Yahoo Finance** (Primary) - via yfinance library
   - Historical prices and dividends
   - Real-time quotes (15-min delay)
   - Company information
   - **Free, unlimited**

2. **Alpha Vantage** (Secondary)
   - Real-time quotes
   - Fundamental data
   - Free tier: 25 requests/day
   - Premium: $49.99/month for 75/min

### Features

✅ Real-time price fetching
✅ Historical price data
✅ Dividend history
✅ Company information (sector, industry)
✅ Intelligent caching (reduces API calls)
✅ Multi-currency exchange rates
✅ Automatic fallback (Alpha Vantage → Yahoo Finance)

### Usage Examples

#### Get Current Price

```
You: What's the current price of Apple?

Agent: AAPL is currently trading at $157.82 (as of 2026-01-08 15:45:00 EST)
  • Day's range: $155.20 - $158.50
  • 52-week range: $124.17 - $199.62
  • Market cap: $2.48T
```

**Programmatic:**
```python
from src.services.market_data_service import MarketDataService

service = MarketDataService()

# Get current price
price_data = service.get_current_price("AAPL")
print(f"AAPL: ${price_data['price']:.2f}")
print(f"Last updated: {price_data['timestamp']}")

# Get historical prices
historical = service.get_historical_prices(
    ticker="AAPL",
    start_date="2024-01-01",
    end_date="2026-01-08"
)

for date, row in historical.iterrows():
    print(f"{date.date()}: Close ${row['Close']:.2f}")
```

#### Currency Conversion

```python
from src.services.currency_service import CurrencyService

service = CurrencyService()

# Convert USD to EUR
amount_eur = service.convert(
    amount=1000.00,
    from_currency="USD",
    to_currency="EUR"
)
print(f"$1,000 USD = €{amount_eur:.2f} EUR")

# Get exchange rate
rate = service.get_exchange_rate("USD", "GBP")
print(f"1 USD = {rate:.4f} GBP")
```

### Caching

Market data is cached to reduce API calls:

- **Cache duration:** Configurable via `CACHE_TTL_MINUTES` in `.env` (default: 30 minutes)
- **Cache storage:** SQLite table `market_data_cache`
- **Cache key:** `{ticker}_{data_type}_{timestamp}`

**Adjust cache duration:**
```bash
# In .env file
CACHE_TTL_MINUTES=60  # Cache for 1 hour
```

### Technical Details

**Service:** `MarketDataService` in [src/services/market_data_service.py](src/services/market_data_service.py)
**Currency Service:** `CurrencyService` in [src/services/currency_service.py](src/services/currency_service.py)
**Tools:** `get_stock_price_tool`, `get_company_info_tool`
**Database Table:** `market_data`, `market_data_cache`

---

## 4. Analytics & Reporting

### Overview

Comprehensive portfolio analytics covering performance, risk, and diversification metrics.

### Analytics Modules

1. **Performance Analytics** ([src/analytics/performance.py](src/analytics/performance.py))
2. **Risk Analytics** ([src/analytics/risk.py](src/analytics/risk.py))
3. **Diversification Analytics** ([src/analytics/diversification.py](src/analytics/diversification.py))
4. **Benchmark Comparison** ([src/analytics/benchmark.py](src/analytics/benchmark.py))

### Performance Metrics

**Returns:**
- Daily, weekly, monthly returns
- Year-to-date (YTD) return
- All-time return
- Compound Annual Growth Rate (CAGR)

**Risk-Adjusted Returns:**
- Sharpe Ratio (return per unit of volatility)
- Sortino Ratio (return per unit of downside risk)
- Information Ratio (excess return vs benchmark)

**Example:**
```python
from src.analytics.performance import PerformanceAnalyzer

analyzer = PerformanceAnalyzer()
metrics = analyzer.calculate_portfolio_returns(portfolio_data)

print(f"All-time return: {metrics['total_return']:.2f}%")
print(f"CAGR: {metrics['cagr']:.2f}%")
print(f"Sharpe Ratio: {metrics['sharpe_ratio']:.2f}")
print(f"Sortino Ratio: {metrics['sortino_ratio']:.2f}")
```

### Risk Metrics

**Volatility:**
- Standard deviation (annualized)
- Daily, weekly, monthly volatility
- Rolling volatility windows

**Market Risk:**
- Beta (sensitivity to market movements)
- Correlation to benchmark (S&P 500)
- R-squared (% of variance explained by market)

**Downside Risk:**
- Maximum drawdown
- Value at Risk (VaR) - 95% confidence
- Conditional VaR (CVaR/Expected Shortfall)
- Downside deviation

**Example:**
```python
from src.analytics.risk import RiskAnalyzer

analyzer = RiskAnalyzer()
risk_metrics = analyzer.calculate_risk_metrics(portfolio_data, benchmark_data)

print(f"Volatility (annualized): {risk_metrics['volatility']:.2f}%")
print(f"Beta: {risk_metrics['beta']:.2f}")
print(f"Max Drawdown: {risk_metrics['max_drawdown']:.2f}%")
print(f"VaR (95%): ${risk_metrics['var_95']:,.2f}")
```

### Diversification Analysis

**Allocation:**
- Sector allocation
- Geographic distribution
- Asset class breakdown
- Market cap distribution

**Concentration:**
- Top 5 holdings concentration
- Herfindahl Index (concentration measure)
- Effective number of stocks

**Correlation:**
- Correlation matrix between holdings
- Average pairwise correlation
- Cluster analysis

**Example:**
```python
from src.analytics.diversification import DiversificationAnalyzer

analyzer = DiversificationAnalyzer()
diversification = analyzer.analyze_diversification(portfolio_data)

print("Sector Allocation:")
for sector, weight in diversification['sector_allocation'].items():
    print(f"  {sector}: {weight:.1f}%")

print(f"\nTop 5 concentration: {diversification['top5_concentration']:.1f}%")
print(f"Herfindahl Index: {diversification['herfindahl_index']:.4f}")
```

### Benchmark Comparison

Compare your portfolio to market benchmarks:

- S&P 500 (SPY)
- Nasdaq 100 (QQQ)
- Total Market (VTI)
- Custom benchmarks

**Example:**
```
You: How am I performing compared to the S&P 500?

Agent: Portfolio vs S&P 500 (SPY):

Your Portfolio:
  • YTD Return: +12.5%
  • Volatility: 18.2%
  • Sharpe Ratio: 1.45

S&P 500 (SPY):
  • YTD Return: +8.3%
  • Volatility: 14.5%
  • Sharpe Ratio: 1.12

Analysis:
  ✓ You're outperforming by +4.2%
  ✓ Higher Sharpe Ratio (better risk-adjusted returns)
  ⚠ Higher volatility (+3.7%) - more risk taken
```

### Report Generation

Generate comprehensive Markdown reports with embedded charts:

```python
from src.reporting.report_builder import ReportBuilder

builder = ReportBuilder()

# Generate full report
report = builder.generate_full_report(
    portfolio_data=portfolio_data,
    include_charts=True,
    include_recommendations=True
)

# Save to file
report_path = builder.save_report(report, filename="portfolio_report_20260108.md")
print(f"Report saved to: {report_path}")
```

**Report includes:**
- Portfolio summary table
- Performance metrics
- Risk analysis
- Diversification breakdown
- Embedded charts (portfolio composition, performance, allocation)
- AI-generated recommendations
- Benchmark comparison

### Technical Details

**Services:**
- `PerformanceAnalyzer` - [src/analytics/performance.py](src/analytics/performance.py)
- `RiskAnalyzer` - [src/analytics/risk.py](src/analytics/risk.py)
- `DiversificationAnalyzer` - [src/analytics/diversification.py](src/analytics/diversification.py)
- `ReportBuilder` - [src/reporting/report_builder.py](src/reporting/report_builder.py)

---

## 5. AI-Powered Recommendations

### Overview

LangGraph-based AI agent that generates personalized investment recommendations using GPT-4.

### How It Works

The agent uses a multi-step reasoning process:

1. **Analyze Portfolio** - Current holdings, sector allocation, risk metrics
2. **Fetch Market Data** - Current prices, trends, fundamentals
3. **Retrieve User Preferences** - Risk tolerance, investment goals, time horizon
4. **Generate Recommendations** - AI-powered analysis tailored to your profile
5. **Provide Rationale** - Explains reasoning behind each recommendation

### Features

✅ Personalized to your risk tolerance
✅ Context-aware (considers existing holdings)
✅ Multi-turn conversations
✅ Explains reasoning
✅ Considers diversification
✅ Suggests specific allocation amounts
✅ Provides alternative options

### Usage Examples

#### Basic Recommendation Request

```
You: What should I invest in next?

Agent: Based on your balanced risk profile and current portfolio analysis:

Current Portfolio Summary:
• Technology: 85% (VERY HIGH concentration)
• Total value: $2.94M
• Sharpe ratio: 1.24

Recommendations:

1. **JNJ (Johnson & Johnson)** - $165/share
   • Defensive healthcare stock
   • 3.2% dividend yield
   • Low correlation with tech (0.42)
   • Suggested allocation: 5% ($146,800)

   Rationale: Reduces portfolio volatility and provides dividend income.
   Your tech-heavy portfolio would benefit from defensive exposure.

2. **VTI (Vanguard Total Market ETF)** - $240/share
   • Broad market diversification
   • 0.03% expense ratio
   • Suggested allocation: 10% ($293,600)

   Rationale: Instant diversification across 3,500+ US stocks.
   Reduces concentration risk significantly.

3. **SCHD (Schwab US Dividend Equity ETF)** - $78/share
   • Quality dividend stocks
   • 3.5% yield
   • Suggested allocation: 5% ($146,800)

   Rationale: Income generation + capital appreciation.
   Complements growth-focused holdings.

Risk Analysis:
⚠ Current tech concentration (85%) is HIGH RISK
✓ Adding these positions would reduce to 70% (more balanced)
✓ Expected portfolio volatility: 18.2% → 15.8%
```

#### Sector-Specific Recommendation

```
You: I want to add some defensive stocks. What do you suggest?

Agent: For defensive positioning, I recommend:

1. **Consumer Staples:**
   - PG (Procter & Gamble) - $155/share
   - KO (Coca-Cola) - $62/share
   - WMT (Walmart) - $168/share

2. **Utilities:**
   - NEE (NextEra Energy) - $58/share
   - DUK (Duke Energy) - $102/share

3. **Healthcare:**
   - UNH (UnitedHealth) - $520/share
   - JNJ (Johnson & Johnson) - $165/share

These sectors tend to:
✓ Perform well in recessions
✓ Provide stable dividends
✓ Have low correlation to tech
```

#### Rebalancing Suggestions

```
You: Should I rebalance my portfolio?

Agent: Yes, rebalancing is recommended:

Current Allocation:
• MSFT: 22.9% of portfolio ($671,617)
• AAPL: 61.0% of portfolio ($1,790,428)  ⚠ OVERWEIGHT
• Other: 16.1%

Issues:
1. ⚠ AAPL position is 61% (extremely concentrated)
2. ⚠ Total tech exposure is 85% (high risk)
3. ⚠ Single-stock risk in AAPL

Suggested Rebalancing:

1. **Trim AAPL:**
   - Sell ~100 shares (current: 321 shares)
   - Reduce position to 40% ($1.17M)
   - Realized gain: ~$107,000 (be aware of tax implications)

2. **Diversify Proceeds:**
   - 30% to diversified ETF (VTI or VOO): $75,000
   - 30% to defensive stocks: $75,000
   - 20% to international (VXUS): $50,000
   - 20% to bonds (BND): $50,000

Expected Impact:
✓ Volatility: 18.2% → 14.5% (less risk)
✓ Sharpe Ratio: 1.24 → 1.38 (better risk-adjusted returns)
✓ Max drawdown: -25% → -18% (improved downside protection)
```

### How User Preferences Affect Recommendations

The agent retrieves your risk tolerance from the database and tailors suggestions accordingly:

**Conservative Profile:**
```
Risk tolerance: conservative
Investment goals: [preservation, income]

Recommendations will focus on:
• Blue-chip dividend stocks
• Investment-grade bonds
• Low-volatility ETFs
• Defensive sectors (healthcare, utilities, consumer staples)
```

**Balanced Profile (Default):**
```
Risk tolerance: balanced
Investment goals: [growth, income]

Recommendations will include:
• Mix of growth and value stocks
• Diversified ETFs
• Some dividend payers
• Moderate sector allocation
```

**Aggressive Profile:**
```
Risk tolerance: aggressive
Investment goals: [growth, speculation]

Recommendations will focus on:
• High-growth stocks
• Technology and emerging sectors
• Small-cap stocks
• Higher volatility tolerance
```

### Technical Details

**Agent:** LangGraph-based workflow in [src/agent/graph.py](src/agent/graph.py)
**Nodes:** [src/agent/nodes.py](src/agent/nodes.py)
**Tools:** [src/tools/](src/tools/) (13 specialized tools)
**Service:** `RecommendationService` in [src/services/recommendation_service.py](src/services/recommendation_service.py)

**Agent Workflow:**
```
User Input
    ↓
Classify Intent (route to appropriate node)
    ↓
Fetch Portfolio Data
    ↓
Get Market Prices
    ↓
Retrieve User Preferences  ← Risk tolerance, goals
    ↓
Run Analytics
    ↓
Generate Recommendations (GPT-4)
    ↓
Format Response
    ↓
Return to User
```

---

## 6. User Preferences

### Overview

**Status:** ✅ **IMPLEMENTED** (Week 2 Day 2)

Customize the agent's behavior and recommendations based on your investment style, risk tolerance, and goals.

Full documentation: [PREFERENCES_IMPLEMENTATION.md](PREFERENCES_IMPLEMENTATION.md)

### Features

✅ Risk tolerance (conservative, balanced, aggressive)
✅ Investment goals (growth, income, preservation, speculation)
✅ Time horizon (years)
✅ Base currency preference
✅ Benchmark selection (SPY, QQQ, VTI, custom)
✅ Alert thresholds
✅ Display preferences (decimal places, date format)
✅ Automatic integration with recommendations

### Default Preferences

When first accessed, these defaults are created:

```python
{
    "risk_tolerance": "balanced",
    "investment_goals": ["growth", "income"],
    "time_horizon_years": 10,
    "base_currency": "USD",
    "benchmark_ticker": "SPY",
    "alert_threshold_percent": 10.0,
    "enable_notifications": True,
    "decimal_places": 2,
    "date_format": "%Y-%m-%d"
}
```

### Usage Examples

#### Update Risk Tolerance

```python
from src.services.preferences_service import PreferencesService
from src.data.database import get_database

db = get_database()
service = PreferencesService(db.get_session())

# Set to aggressive growth strategy
service.update_preferences(
    "default",  # user_id
    risk_tolerance="aggressive",
    investment_goals=["growth", "speculation"],
    time_horizon_years=5
)
```

#### Get Current Preferences

```python
# Get all preferences as dictionary
prefs = service.get_preferences_dict("default")
print(prefs)

# Get specific preference
risk_level = service.get_risk_tolerance("default")
print(f"Current risk tolerance: {risk_level}")  # "aggressive"

goals = service.get_investment_goals("default")
print(f"Investment goals: {goals}")  # ["growth", "speculation"]
```

### Preference Options

**Risk Tolerance:**
- `conservative` - Stability, low volatility, dividend income
- `balanced` - Mix of growth and stability (default)
- `aggressive` - Higher growth potential, accepts more risk

**Investment Goals** (can select multiple):
- `growth` - Capital appreciation
- `income` - Dividend/interest income
- `preservation` - Wealth preservation
- `speculation` - High-risk/high-reward opportunities

### Impact on Recommendations

The agent automatically retrieves your preferences when generating recommendations:

**Conservative Example:**
```
User preferences: risk_tolerance="conservative", goals=["preservation", "income"]

Agent recommendations:
1. JNJ (Johnson & Johnson) - Stable dividend aristocrat
2. PG (Procter & Gamble) - Defensive consumer staples
3. VZ (Verizon) - High yield, low beta
4. BND (Vanguard Total Bond Market) - Fixed income

Characteristics:
✓ Low volatility
✓ Dividend yield 2.5-4%
✓ Defensive sectors
✓ Capital preservation focus
```

**Aggressive Example:**
```
User preferences: risk_tolerance="aggressive", goals=["growth", "speculation"]

Agent recommendations:
1. NVDA (NVIDIA) - AI/semiconductor growth leader
2. TSLA (Tesla) - High-growth electric vehicles
3. ARKK (ARK Innovation ETF) - Disruptive innovation
4. Small-cap growth stocks

Characteristics:
✓ High volatility acceptable
✓ Growth-focused (minimal dividends)
✓ Technology/innovation heavy
✓ Higher risk/reward profile
```

### Database Schema

```sql
CREATE TABLE user_preferences (
    id INTEGER PRIMARY KEY,
    user_id TEXT UNIQUE NOT NULL DEFAULT 'default',

    -- Investment strategy
    risk_tolerance TEXT DEFAULT 'balanced',
    investment_goals JSON,  -- ["growth", "income"]
    time_horizon_years INTEGER DEFAULT 10,

    -- Reporting preferences
    base_currency TEXT DEFAULT 'USD',
    benchmark_ticker TEXT DEFAULT 'SPY',

    -- Notification settings
    alert_threshold_percent REAL DEFAULT 10.0,
    enable_notifications INTEGER DEFAULT 1,

    -- Display preferences
    decimal_places INTEGER DEFAULT 2,
    date_format TEXT DEFAULT '%Y-%m-%d',

    -- Metadata
    created_at DATETIME,
    updated_at DATETIME
);
```

### Technical Details

**Service:** `PreferencesService` in [src/services/preferences_service.py](src/services/preferences_service.py)
**Model:** `UserPreferences` in [src/data/models.py](src/data/models.py:177-209)
**Agent Integration:** [src/agent/nodes.py](src/agent/nodes.py:44-363) (line 44: service initialization, line 355-363: recommendation usage)

---

## 7. Realized Gains Tracking

### Overview

**Status:** ✅ **IMPLEMENTED** (Week 2 Day 3)

Automatic calculation of realized gains/losses using FIFO (First In First Out) cost basis method for accurate tax reporting.

Full documentation: [REALIZED_GAINS_IMPLEMENTATION.md](REALIZED_GAINS_IMPLEMENTATION.md)

### What is FIFO?

FIFO (First In First Out) matches sold shares with the earliest purchased shares to calculate cost basis.

**Example:**
```
Purchases:
- Jan 1:  100 shares @ $10 ($5 fees) = $1,005 total
- Jan 15: 50 shares @ $12 ($3 fees) = $603 total

Sale:
- Mar 1:  120 shares @ $20 ($6 fees) = $2,394 proceeds

FIFO Matching:
- First 100 shares from Jan 1: cost = $1,005
- Next 20 shares from Jan 15: cost = 20 × ($603/50) = $241

Total Cost Basis: $1,246
Realized Gain: $2,394 - $1,246 = $1,148
```

### Features

✅ Automatic FIFO calculation on SELL transactions
✅ Proportional fee inclusion in cost basis
✅ Holding period tracking (days)
✅ Total realized gains aggregation
✅ Integration with portfolio reports
✅ Stored in transaction notes for reference
✅ Tested to $0.01 accuracy

### Usage Examples

#### Automatic (No Action Needed)

When you sell shares, realized gain is calculated automatically:

```
You: I sold 120 shares of AAPL at $20

Agent: ✓ SELL transaction recorded!

Transaction Details:
• Sold: 120 shares @ $20.00
• Proceeds: $2,394.00 (after $6 fees)
• Cost Basis: $1,246.00 (FIFO method)
• Realized Gain: $1,148.00
• Holding Period: 59 days (short-term)

This gain has been automatically recorded for tax reporting.
```

The gain is stored in the transaction's `notes` field:
```
"Realized gain: $1,148.00 (FIFO, 59 days holding)"
```

#### View Total Realized Gains

**Natural language:**
```
You: How much have I made from selling stocks?

Agent: Total Realized Gains: $15,342.50

Breakdown by ticker:
• AAPL: $3,250.00 (2 sales)
• MSFT: $8,500.00 (3 sales)
• GOOGL: $3,592.50 (1 sale)
```

**Programmatic:**
```python
from src.services.transaction_service import TransactionService

service = TransactionService()

# Total across all stocks
total = service.get_total_realized_gains()
print(f"Total realized gains: ${total:,.2f}")

# For specific stock
aapl_gains = service.get_total_realized_gains(ticker="AAPL")
print(f"AAPL realized gains: ${aapl_gains:,.2f}")
```

#### In Portfolio Reports

Realized gains automatically appear in the Performance section of reports:

```markdown
## Performance Metrics

| Metric | Value |
|--------|-------|
| Unrealized Gains | $86,825.00 |
| Realized Gains | $15,342.50 |
| **Total Gains** | **$102,167.50** |
| Total Return | +3.58% |
```

### How It Works

**Algorithm:**

1. Get all BUY transactions for ticker, sorted by date (oldest first)
2. Match sold quantity with BUY transactions sequentially (FIFO)
3. Calculate cost basis from matched shares (including proportional fees)
4. Calculate proceeds from sale (quantity × price - fees)
5. Realized gain = proceeds - cost basis
6. Calculate holding period (sell date - earliest buy date)
7. Store result in transaction notes

**Example Implementation:**
```python
# From src/services/transaction_service.py

def _calculate_realized_gain_fifo(self, ticker, quantity, price, sell_date, fees):
    """Calculate realized gain using FIFO method"""

    # Get all BUY transactions, oldest first
    buys = self._get_buy_transactions(ticker, before_date=sell_date)

    remaining_to_match = quantity
    total_cost_basis = 0.0
    matched_txns = []

    for buy_txn in buys:
        if remaining_to_match <= 0:
            break

        available = buy_txn.quantity
        match_qty = min(available, remaining_to_match)

        # Cost per share = price + proportional fees
        cost_per_share = buy_txn.price + (buy_txn.fees / buy_txn.quantity)
        match_cost = match_qty * cost_per_share

        total_cost_basis += match_cost
        remaining_to_match -= match_qty
        matched_txns.append((buy_txn, match_qty, match_cost))

    # Calculate proceeds and gain
    proceeds = (quantity * price) - fees
    realized_gain = proceeds - total_cost_basis

    # Calculate holding period
    earliest_buy = matched_txns[0][0] if matched_txns else None
    holding_days = (sell_date - earliest_buy.transaction_date).days if earliest_buy else 0

    return {
        'cost_basis': total_cost_basis,
        'proceeds': proceeds,
        'realized_gain': realized_gain,
        'holding_period_days': holding_days,
        'matched_transactions': matched_txns
    }
```

### Test Results

**Validation:** ✅ ALL TESTS PASSING

Test script: [scripts/test_realized_gains.py](scripts/test_realized_gains.py)

- ✅ Test 1: FIFO with multiple buys - Accurate to $0.01
- ✅ Test 2: Multiple sell transactions - Aggregation correct
- ✅ Test 3: Fees included proportionally - Verified
- ✅ Test 4: Position closed - Extracts gain from notes
- ✅ Test 5: Edge cases - Handled correctly

### Limitations

**Current Implementation:**
- ✅ FIFO method only (no LIFO, average cost, specific identification)
- ✅ No wash sale detection
- ✅ No short-term vs long-term classification (holds period tracked but not categorized)
- ✅ Gains stored in transaction notes (not dedicated table)

**Future Enhancements:**
- Multiple cost basis methods (LIFO, average cost, specific ID)
- Tax reporting features (Form 1099-B generation)
- Wash sale rule detection
- Tax loss harvesting opportunities
- Short-term (≤365 days) vs long-term capital gains classification

### Technical Details

**Service:** `TransactionService` in [src/services/transaction_service.py](src/services/transaction_service.py:263-432)
**Methods:**
- `_calculate_realized_gain_fifo()` - Line 263-378
- `get_total_realized_gains(ticker=None)` - Line 380-432

**Integration:**
- Automatically called on SELL transactions (line 258-261)
- Used in report generation ([src/reporting/report_builder.py](src/reporting/report_builder.py:153-159))

---

## 8. Persistent Memory

### Overview

**Status:** ✅ **IMPLEMENTED** (Week 2 Day 1)

Conversation state persists across process restarts using CustomSqliteSaver with custom metadata serialization.

Full documentation: [SQLITESAVER_NOTES.md](SQLITESAVER_NOTES.md)

### Features

✅ Conversations survive agent restarts
✅ Multi-turn transaction logging preserved
✅ Pending transactions restored after crash
✅ Multi-process deployment capable
✅ No serialization errors
✅ Session history tracking

### How It Works

All conversation state is saved to `data/agent_checkpoints.db` using LangGraph's SqliteSaver with a custom JSON encoder that handles LangChain message objects.

**Before (MemorySaver - in-memory only):**
```
You: I bought 10 shares of AAPL
Agent: What was the price?
[Agent crashes or you close terminal]

[Restart agent]
Agent: Hello! How can I help?  ← Lost all context
```

**After (SqliteSaver - persistent):**
```
You: I bought 10 shares of AAPL
Agent: What was the price?
[Agent crashes or you close terminal]

[Restart agent]
Agent: Welcome back! You were logging an AAPL purchase.
       What was the price?  ← Context restored!
```

### Session Management

Each CLI session gets a unique `thread_id`. The agent:

1. Saves all messages to SQLite after each turn
2. Can resume any previous session by `thread_id`
3. Supports multiple concurrent sessions
4. Lists recent sessions on startup

**Session list example:**
```
Recent Sessions:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. thread_abc123 - 2026-01-08 10:30 - "Logging AAPL transaction"
2. thread_def456 - 2026-01-07 15:45 - "Portfolio analysis"
3. thread_ghi789 - 2026-01-06 09:15 - "Risk assessment"

Select session to resume or press Enter for new session:
```

### Custom Serialization

**Problem:** LangChain's `BaseMessage` objects can't be serialized to JSON by default.

**Solution:** Custom JSON encoder in `src/memory/custom_checkpointer.py`:

```python
class MessageAwareJsonEncoder(json.JSONEncoder):
    """Custom JSON encoder that handles LangChain message objects"""

    def default(self, obj):
        if isinstance(obj, BaseMessage):
            return {
                "__message_type__": obj.__class__.__name__,
                "content": obj.content,
                "additional_kwargs": getattr(obj, "additional_kwargs", {}),
                "type": getattr(obj, "type", "unknown"),
            }
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, date):
            return obj.isoformat()
        return super().default(obj)


class CustomSqliteSaver(SqliteSaver):
    """SqliteSaver with custom metadata serialization"""

    def put(self, config, checkpoint, metadata):
        # Serialize metadata with custom encoder
        metadata_json = json.dumps(metadata, cls=MessageAwareJsonEncoder)
        # ... save to database
```

### Database Structure

**Tables:**
- `checkpoints` - Stores graph state at each step
- `writes` - Stores node outputs

**Location:** `data/agent_checkpoints.db`

### Usage

**Automatic** - The agent uses persistent memory by default:

```python
# In src/agent/graph.py

from src.memory.custom_checkpointer import CustomSqliteSaver

# Create checkpointer
checkpointer = CustomSqliteSaver.from_conn_string("data/agent_checkpoints.db")

# Create agent with memory
agent = create_agent_with_memory(checkpointer=checkpointer)

# Run with session ID
config = {"configurable": {"thread_id": "session_123"}}
result = agent.invoke(user_input, config=config)

# State is automatically saved after each step
```

**Resume session:**
```python
# Later, in a new process:
config = {"configurable": {"thread_id": "session_123"}}
result = agent.invoke("continue from before", config=config)
# Agent has full context of previous conversation!
```

### Technical Details

**Implementation:** [src/memory/custom_checkpointer.py](src/memory/custom_checkpointer.py)
**Agent Integration:** [src/agent/graph.py](src/agent/graph.py)
**CLI Integration:** [src/cli/](src/cli/) (session management)
**Tests:** [scripts/test_cli_simple.py](scripts/test_cli_simple.py) - Session persistence tests

---

## 9. Visualization

### Overview

Beautiful, high-quality charts for portfolio reports using matplotlib and seaborn.

### Chart Types

1. **Portfolio Composition** (Pie chart)
2. **Performance Over Time** (Line chart)
3. **Sector Allocation** (Stacked bar chart)
4. **Risk Metrics** (Heat map)
5. **Drawdown Analysis** (Area chart)
6. **Correlation Matrix** (Heatmap)

### Features

✅ High-resolution PNG format (300 DPI)
✅ Consistent visual styling
✅ Color-coded for clarity
✅ Embedded in Markdown reports
✅ Saved to `data/charts/`
✅ Automatic filename generation

### Usage Examples

#### Generate Portfolio Composition Chart

```python
from src.visualization.charts import ChartGenerator

generator = ChartGenerator()

# Portfolio composition pie chart
chart_path = generator.create_portfolio_composition_chart(
    positions=[
        {"ticker": "AAPL", "value": 1790428},
        {"ticker": "MSFT", "value": 671617},
        {"ticker": "GOOGL", "value": 3864},
    ],
    title="Portfolio Composition by Value"
)

print(f"Chart saved to: {chart_path}")
# Output: data/charts/portfolio_composition_20260108_103045.png
```

#### Create Performance Chart

```python
import pandas as pd

# Historical portfolio values
portfolio_history = pd.DataFrame({
    'date': pd.date_range('2024-01-01', '2026-01-08'),
    'value': [100000, 102500, ...],  # Daily values
    'benchmark': [100000, 101800, ...]  # S&P 500 comparison
})

chart_path = generator.create_performance_chart(
    portfolio_history,
    title="Portfolio Performance vs S&P 500"
)
```

### Chart Styling

All charts use a consistent color scheme:

```python
PRIMARY_COLOR = "#2E86AB"  # Blue
SECONDARY_COLOR = "#A23B72"  # Purple
POSITIVE_COLOR = "#06A77D"  # Green
NEGATIVE_COLOR = "#D62246"  # Red
NEUTRAL_COLOR = "#F18F01"  # Orange

STYLE = {
    'figure.figsize': (12, 6),
    'figure.dpi': 300,
    'font.size': 10,
    'axes.labelsize': 12,
    'axes.titlesize': 14,
    'legend.fontsize': 10,
    'xtick.labelsize': 10,
    'ytick.labelsize': 10,
}
```

### Integration with Reports

Charts are automatically embedded in Markdown reports:

```markdown
## Portfolio Composition

![Portfolio Composition](../charts/portfolio_composition_20260108.png)

The chart above shows your portfolio allocation by value...
```

### Technical Details

**Service:** `ChartGenerator` in [src/visualization/charts.py](src/visualization/charts.py)
**Dependencies:** matplotlib, seaborn, pandas
**Output:** PNG files in `data/charts/`
**Resolution:** 300 DPI (print quality)

---

## 10. CLI Interface

### Overview

Beautiful, interactive command-line interface powered by Rich library.

Full documentation: [CLI_README.md](CLI_README.md)

### Features

✅ Colored, formatted terminal output
✅ Progress bars for long operations
✅ Syntax-highlighted tables
✅ Error/success/info messages with icons
✅ Command history
✅ Tab completion (planned)
✅ Session persistence

### Commands

**Core Commands:**
- `/help` - Show command list
- `/portfolio` - Display portfolio summary table
- `/report` - Generate comprehensive report
- `/log` - Guided transaction logging
- `/history` - View conversation history
- `/clear` - Clear current session
- `/exit` or `/quit` - Save and exit

**Natural Language:**
Just chat naturally - no commands needed!

### Example Output

**Portfolio Table:**
```
Portfolio Summary (as of 2026-01-08 10:45:00)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┏━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━━┓
┃ Ticker ┃ Shares  ┃ Avg Cost  ┃ Value     ┃ Return    ┃
┡━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━━┩
│ AAPL   │ 321     │ $48.50    │ $1,790,428│ +3592.8%  │ GREEN
│ MSFT   │ 69      │ $27.80    │ $671,617  │ +2317.6%  │ GREEN
│ GOOGL  │ 12      │ $35.20    │ $3,864    │ -0.5%     │ RED
└────────┴─────────┴───────────┴───────────┴───────────┘
```

**Progress Indicator:**
```
Generating report...
[████████████████████████████████] 100% Complete

✓ Report generated successfully!
```

### Technical Details

**Implementation:** [scripts/run_agent.py](scripts/run_agent.py)
**Library:** Rich (terminal formatting)
**Session Storage:** `data/sessions/`

---

## Feature Status Matrix

Complete list of features and their implementation status.

| Feature | Status | Phase | Documentation |
|---------|--------|-------|---------------|
| **Core Features** |  |  |  |
| Transaction Management | ✅ Complete | Phase 2 | This doc |
| Portfolio Tracking | ✅ Complete | Phase 2 | This doc |
| Market Data (Yahoo Finance) | ✅ Complete | Phase 2 | This doc |
| Market Data (Alpha Vantage) | ✅ Complete | Phase 2 | This doc |
| Currency Conversion | ✅ Complete | Phase 2 | This doc |
| Database (SQLite) | ✅ Complete | Phase 1 | - |
| Configuration Management | ✅ Complete | Phase 1 | - |
| **Analytics** |  |  |  |
| Performance Analytics | ✅ Complete | Phase 3 | This doc |
| Risk Analytics | ✅ Complete | Phase 3 | This doc |
| Diversification Analysis | ✅ Complete | Phase 3 | This doc |
| Benchmark Comparison | ✅ Complete | Phase 3 | This doc |
| **AI & Agent** |  |  |  |
| LangGraph Agent | ✅ Complete | Phase 4 | This doc |
| AI Recommendations | ✅ Complete | Phase 4 | This doc |
| Natural Language Processing | ✅ Complete | Phase 4 | This doc |
| Multi-turn Conversations | ✅ Complete | Phase 4 | This doc |
| **Reporting** |  |  |  |
| Report Generation | ✅ Complete | Phase 5 | This doc |
| Chart Generation | ✅ Complete | Phase 5 | This doc |
| Markdown Reports | ✅ Complete | Phase 5 | This doc |
| **Week 1 Features** |  |  |  |
| Interactive CLI | ✅ Complete | Week 1 | CLI_README.md |
| Rich Terminal UI | ✅ Complete | Week 1 | CLI_README.md |
| Session Management | ✅ Complete | Week 1 | CLI_README.md |
| Command System | ✅ Complete | Week 1 | CLI_README.md |
| **Week 2 Features** |  |  |  |
| SqliteSaver (Persistent Memory) | ✅ Complete | Week 2 Day 1 | SQLITESAVER_NOTES.md |
| User Preferences | ✅ Complete | Week 2 Day 2 | PREFERENCES_IMPLEMENTATION.md |
| Realized Gains (FIFO) | ✅ Complete | Week 2 Day 3 | REALIZED_GAINS_IMPLEMENTATION.md |
| Integration Testing | ✅ Complete | Week 2 Day 4-5 | WEEK2_DAY4-5_INTEGRATION_TESTING.md |
| **Planned Features** |  |  |  |
| Google Sheets Import | ❌ Not Started | Future | - |
| Web UI | ❌ Not Started | Future | - |
| Multi-user Support | ❌ Not Started | Future | - |
| OAuth Authentication | ❌ Not Started | Future | - |
| Advanced Tax Reporting | ❌ Not Started | Future | - |
| Wash Sale Detection | ❌ Not Started | Future | - |
| Tax Loss Harvesting | ❌ Not Started | Future | - |
| Mobile App | ❌ Not Started | Future | - |

**Legend:**
- ✅ Complete - Fully implemented and tested
- 🚧 In Progress - Currently being developed
- ❌ Not Started - Planned for future implementation

---

## API Reference

For programmatic usage of the agent's services.

### Transaction Service

```python
from src.services.transaction_service import TransactionService

service = TransactionService()

# Add transaction
txn = service.add_transaction(
    ticker="AAPL",
    transaction_type="BUY",
    quantity=10,
    price=150.00,
    transaction_date="2026-01-05",
    fees=5.00,
    notes="Initial purchase"
)

# List transactions
transactions = service.list_transactions(
    ticker="AAPL",
    transaction_type="BUY",
    start_date="2024-01-01",
    end_date="2026-01-08",
    limit=100
)

# Delete transaction
service.delete_transaction(transaction_id=42)

# Get realized gains
total_gains = service.get_total_realized_gains()
aapl_gains = service.get_total_realized_gains(ticker="AAPL")
```

### Portfolio Service

```python
from src.services.portfolio_service import PortfolioService

service = PortfolioService()

# Get portfolio summary
summary = service.get_portfolio_summary()
# Returns: {
#   'total_value': float,
#   'total_cost': float,
#   'total_pnl': float,
#   'total_pnl_percent': float,
#   'positions': [...]
# }

# Get specific position
position = service.get_position("AAPL")
# Returns Position object or None

# Get all positions
positions = service.get_all_positions()
```

### Market Data Service

```python
from src.services.market_data_service import MarketDataService

service = MarketDataService()

# Get current price
price_data = service.get_current_price("AAPL")
# Returns: {
#   'price': float,
#   'timestamp': datetime,
#   'source': str  # 'yahoo' or 'alpha_vantage'
# }

# Get historical prices
historical = service.get_historical_prices(
    ticker="AAPL",
    start_date="2024-01-01",
    end_date="2026-01-08"
)
# Returns pandas DataFrame with OHLCV data

# Get company info
info = service.get_company_info("AAPL")
# Returns: {
#   'name': str,
#   'sector': str,
#   'industry': str,
#   'market_cap': float,
#   'description': str
# }
```

### Preferences Service

```python
from src.services.preferences_service import PreferencesService
from src.data.database import get_database

db = get_database()
service = PreferencesService(db.get_session())

# Get preferences
prefs = service.get_preferences("default")
prefs_dict = service.get_preferences_dict("default")

# Update preferences
updated = service.update_preferences(
    "default",
    risk_tolerance="aggressive",
    investment_goals=["growth", "speculation"],
    time_horizon_years=5
)

# Get specific preference
risk = service.get_risk_tolerance("default")
goals = service.get_investment_goals("default")
```

### Analytics

```python
from src.analytics.performance import PerformanceAnalyzer
from src.analytics.risk import RiskAnalyzer
from src.analytics.diversification import DiversificationAnalyzer

# Performance
perf = PerformanceAnalyzer()
metrics = perf.calculate_portfolio_returns(portfolio_data)
# Returns: {
#   'total_return': float,
#   'cagr': float,
#   'sharpe_ratio': float,
#   'sortino_ratio': float
# }

# Risk
risk = RiskAnalyzer()
risk_metrics = risk.calculate_risk_metrics(portfolio_data, benchmark_data)
# Returns: {
#   'volatility': float,
#   'beta': float,
#   'max_drawdown': float,
#   'var_95': float
# }

# Diversification
div = DiversificationAnalyzer()
div_metrics = div.analyze_diversification(portfolio_data)
# Returns: {
#   'sector_allocation': dict,
#   'top5_concentration': float,
#   'herfindahl_index': float
# }
```

### Report Builder

```python
from src.reporting.report_builder import ReportBuilder

builder = ReportBuilder()

# Generate full report
report = builder.generate_full_report(
    portfolio_data=portfolio_data,
    include_charts=True,
    include_recommendations=True
)

# Save report
path = builder.save_report(report, filename="portfolio_report_20260108.md")
```

---

**Document Version:** 1.0
**Last Updated:** 2026-01-08
**Status:** Complete
**Coverage:** All implemented features documented

For questions or issues, see [README.md](README.md) or [GETTING_STARTED.md](GETTING_STARTED.md).
