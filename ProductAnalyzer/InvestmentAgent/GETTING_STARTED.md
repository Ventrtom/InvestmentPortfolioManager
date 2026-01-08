# Getting Started with AI Investment Portfolio Agent

Complete beginner's guide from installation to your first portfolio report.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation](#installation)
3. [First Run](#first-run)
4. [Your First Transaction](#your-first-transaction)
5. [Generating Reports](#generating-reports)
6. [Understanding the CLI](#understanding-the-cli)
7. [Customizing Preferences](#customizing-preferences)
8. [Troubleshooting](#troubleshooting)
9. [Next Steps](#next-steps)

---

## Prerequisites

### 1. Python Installation

You'll need Python 3.10 or higher installed on your system.

**Check your Python version:**
```bash
python --version
# or on some systems:
python3 --version
```

You should see something like `Python 3.10.x` or `Python 3.11.x`.

**Don't have Python?**
- Download from [python.org](https://www.python.org/downloads/)
- During installation, **check "Add Python to PATH"**
- Restart your terminal after installation

### 2. Get API Keys

You'll need two API keys to use the agent. Both are free to get started!

#### OpenAI API Key (REQUIRED)

The agent uses OpenAI's GPT-4 for intelligent analysis and recommendations.

**Steps to get your key:**

1. Go to [https://platform.openai.com/api-keys](https://platform.openai.com/api-keys)
2. Sign up or log in to your OpenAI account
3. Click **"Create new secret key"**
4. **Copy the key** (starts with `sk-proj-...`)
5. **Save it securely** - you won't be able to see it again!

**Cost:** ~$0.01-0.10 per conversation depending on complexity. OpenAI gives $5 free credit to new accounts.

#### Alpha Vantage API Key (REQUIRED)

Used for real-time stock market data.

**Steps to get your key:**

1. Go to [https://www.alphavantage.co/support/#api-key](https://www.alphavantage.co/support/#api-key)
2. Enter your email address
3. Click **"GET FREE API KEY"**
4. Your key will be shown immediately (no email verification needed)
5. Save the key

**Cost:** Completely free! The free tier allows 25 API requests per day, which is enough for testing and small portfolios.

---

## Installation

### Step 1: Clone the Repository

Open your terminal (Command Prompt on Windows, Terminal on Mac/Linux) and run:

```bash
# Navigate to where you want the project
cd Documents  # or wherever you prefer

# Clone the repository
git clone <repository-url>
cd InvestmentAgent
```

**Don't have git?**
- Windows: Download from [git-scm.com](https://git-scm.com/download/win)
- Mac: Install Xcode Command Line Tools: `xcode-select --install`
- Linux: `sudo apt-get install git` (Ubuntu/Debian) or `sudo yum install git` (CentOS/Fedora)

### Step 2: Set Up Virtual Environment

A virtual environment keeps this project's dependencies isolated from other Python projects.

**Create the virtual environment:**

```bash
# Windows
python -m venv venv

# Linux/Mac
python3 -m venv venv
```

This creates a `venv` folder in your project directory.

**Activate the virtual environment:**

```bash
# Windows (Command Prompt)
venv\Scripts\activate

# Windows (PowerShell)
venv\Scripts\Activate.ps1

# Linux/Mac
source venv/bin/activate
```

You'll see `(venv)` appear at the start of your command line, indicating the virtual environment is active.

**Troubleshooting:**
- **Windows PowerShell error**: If you get "cannot be loaded because running scripts is disabled", run:
  ```powershell
  Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
  ```

### Step 3: Install Dependencies

With your virtual environment active, install all required packages:

```bash
pip install -r requirements.txt
```

This will install ~60 packages including:
- LangChain & LangGraph (AI orchestration)
- OpenAI SDK (GPT-4 access)
- SQLAlchemy (database)
- Rich (beautiful terminal UI)
- yfinance (market data)
- And many more...

**Estimated time:** 2-3 minutes depending on your internet speed.

### Step 4: Configure Environment Variables

**Create your .env file:**

```bash
# Copy the example file
cp .env.example .env

# On Windows if 'cp' doesn't work:
copy .env.example .env
```

**Edit the .env file:**

Open `.env` in any text editor (Notepad, VS Code, nano, etc.) and fill in your API keys:

```ini
# REQUIRED: Your OpenAI API key
OPENAI_API_KEY=sk-proj-YOUR_ACTUAL_KEY_HERE

# REQUIRED: Your Alpha Vantage API key
ALPHA_VANTAGE_API_KEY=YOUR_ACTUAL_KEY_HERE

# ⚠️ IMPORTANT: Change this to a valid model!
# The example file has gpt-5.2 which DOESN'T EXIST!
LLM_MODEL=gpt-4-turbo
# Options: gpt-4-turbo (recommended), gpt-4o (latest), gpt-4, gpt-3.5-turbo

LLM_TEMPERATURE=0.7
BASE_CURRENCY=USD
LOG_LEVEL=INFO
CACHE_TTL_MINUTES=30
```

**⚠️ CRITICAL:** The `.env.example` file contains `LLM_MODEL=gpt-5.2`, which is **invalid**. You **must** change this to one of:
- `gpt-4-turbo` - **Recommended** (best balance of performance and cost)
- `gpt-4o` - Latest model, most capable
- `gpt-4` - Reliable, well-tested
- `gpt-3.5-turbo` - Budget option (faster but less intelligent)

**Save the file** before continuing.

### Step 5: Initialize the Database

The agent uses SQLite to store your portfolio data. Initialize it:

```bash
python scripts/init_database.py
```

You should see output like:
```
[INFO] Initializing database at data/portfolio.db
[SUCCESS] Database initialized successfully!
[INFO] Created 9 tables: transactions, positions, market_data, user_preferences, etc.
```

This creates:
- `data/` folder (if it doesn't exist)
- `data/portfolio.db` - Your main portfolio database
- `data/agent_checkpoints.db` - Conversation memory storage

### Step 6: Verify Setup (Optional but Recommended)

Run the validation script to check everything is configured correctly:

```bash
python scripts/validate_setup.py
```

You should see checkmarks (✓) for all components:
```
✓ Python version (3.10+)
✓ Virtual environment active
✓ All dependencies installed
✓ OpenAI API key configured
✓ Alpha Vantage API key configured
✓ Database initialized
✓ All services operational
```

**If you see errors:**
- Check your `.env` file has correct API keys
- Ensure `LLM_MODEL` is set to a valid model
- Make sure you're in the virtual environment (see `(venv)` in prompt)
- See the [Troubleshooting](#troubleshooting) section below

---

## First Run

### Launch the Agent

With everything set up, you're ready to start the agent!

```bash
python scripts/run_agent.py
```

You should see a welcome screen like this:

```
╔══════════════════════════════════════════════════════════╗
║     AI Investment Portfolio Agent v1.0                   ║
║     Portfolio Value: $0.00 (Empty Portfolio)             ║
║     Last Updated: 2026-01-08 10:30:00                    ║
╚══════════════════════════════════════════════════════════╝

Type /help for available commands or just chat naturally!

You:
```

**Congratulations!** Your agent is running.

### Try Your First Command

Type `/help` and press Enter:

```
You: /help
```

You'll see a list of available commands:
```
Available Commands:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

/help       - Show this help message
/portfolio  - Display current portfolio summary
/report     - Generate comprehensive portfolio report
/log        - Start guided transaction logging
/history    - View conversation history
/clear      - Clear current session (keeps data)
/exit       - Save and exit agent

You can also just chat naturally! Examples:
• "I bought 10 shares of AAPL at $150"
• "Show me my Apple stock"
• "What should I invest in next?"
• "How is my portfolio performing?"
```

---

## Your First Transaction

Let's log your first investment transaction. There are three ways to do this.

### Method 1: Natural Language (Recommended)

Just talk to the agent like you would to a person:

```
You: I bought 10 shares of Apple stock at $150 each on January 5th

🤖 Agent: I understand you want to log a BUY transaction. Let me help you with that.

I've extracted the following information:
• Ticker: AAPL (Apple Inc.)
• Type: BUY
• Quantity: 10 shares
• Price: $150.00 per share
• Date: 2026-01-05

What were the transaction fees? (Enter 0 if none)

You: $5

🤖 Agent: Perfect! Here's the complete transaction:

📝 Transaction Summary
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Ticker: AAPL
• Type: BUY
• Quantity: 10 shares
• Price: $150.00 per share
• Transaction fees: $5.00
• Total cost: $1,505.00
• Date: 2026-01-05

Is this correct? (Type 'yes' to save, 'no' to cancel)

You: yes

🤖 Agent: ✓ Transaction saved successfully!

Your AAPL Position:
• Total shares: 10
• Average cost: $150.50 per share
• Total invested: $1,505.00
```

The agent:
1. Understands natural language
2. Extracts transaction details
3. Asks for missing information
4. Confirms before saving
5. Updates your position automatically

### Method 2: Using /log Command

For a more structured approach:

```
You: /log

🤖 Agent: I'll help you log a transaction. Let's start:

1. What's the ticker symbol? (e.g., AAPL, MSFT, TSLA)

You: MSFT

🤖 Agent: 2. What type of transaction? (BUY, SELL, DIVIDEND)

You: BUY

🤖 Agent: 3. How many shares?

You: 50

🤖 Agent: 4. What price per share?

You: $380

🤖 Agent: 5. When did this transaction occur? (YYYY-MM-DD or 'today', 'yesterday')

You: 2026-01-07

🤖 Agent: 6. What were the fees? (Enter 0 if none)

You: $7.50

[Agent confirms and saves the transaction...]
```

This method guides you step-by-step through the required information.

### Method 3: All at Once

For speed, provide all details in one message:

```
You: Log BUY 50 MSFT at $380 on 2026-01-07 with $7.50 fees

🤖 Agent: [Parses, confirms, and saves the transaction]
```

### Add a Few More Transactions

To make your portfolio more interesting, add a few more:

```
You: I bought 5 shares of Google at $145 on Jan 6 with $3 fees

[Wait for confirmation]

You: yes

You: I also bought 25 shares of Microsoft at $375 on Dec 20 with $6.25 fees

[Wait for confirmation]

You: yes
```

---

## Generating Reports

Now that you have some transactions, let's generate your first portfolio report!

### Quick Portfolio View

For a quick summary, use the `/portfolio` command:

```
You: /portfolio

🤖 Agent:
Portfolio Summary (as of 2026-01-08 10:45:00)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Total Value: $11,245.50
Total Cost:  $10,896.25
Total P&L:   +$349.25 (+3.21%)

Holdings (3 positions):

┏━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━━┓
┃ Ticker ┃ Shares  ┃ Avg Cost  ┃ Value     ┃ Return    ┃
┡━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━━┩
│ AAPL   │ 10      │ $150.50   │ $1,575.00 │ +4.65%    │
│ MSFT   │ 50      │ $380.15   │ $9,425.00 │ -0.79%    │
│ GOOGL  │ 5       │ $145.60   │ $735.50   │ +1.03%    │
└────────┴─────────┴───────────┴───────────┴───────────┘

Sector Allocation:
• Technology: 100%
```

This gives you a quick snapshot of your current positions.

### Full Portfolio Report

For a comprehensive analysis with charts and AI recommendations:

```
You: /report
```

Or say it naturally:
```
You: Generate a full portfolio report
You: I want to see my portfolio performance
You: Give me investment recommendations
```

The agent will:
1. **Fetch your portfolio data** from the database
2. **Get current market prices** for all your holdings
3. **Run performance analytics** (returns, CAGR, Sharpe ratio)
4. **Calculate risk metrics** (volatility, beta, max drawdown)
5. **Analyze diversification** (sector allocation, concentration)
6. **Generate AI recommendations** based on your risk tolerance
7. **Create charts** (portfolio composition, performance, allocation)
8. **Assemble a comprehensive report**

You'll see output like:
```
🤖 Agent: Generating comprehensive portfolio report...

[1/7] Fetching portfolio data...          ✓
[2/7] Retrieving current market prices... ✓
[3/7] Calculating performance metrics...  ✓
[4/7] Analyzing risk...                   ✓
[5/7] Evaluating diversification...       ✓
[6/7] Generating recommendations...       ✓
[7/7] Creating visualizations...          ✓

✓ Report generated successfully!

Report saved to: data/reports/portfolio_report_20260108.md

Key Highlights:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Total Portfolio Value: $11,245.50
• Total Return: +3.21% ($349.25)
• Sharpe Ratio: 1.24 (Good risk-adjusted returns)
• Max Drawdown: -2.15%
• Sector Concentration: 100% Technology (HIGH RISK!)

Top Recommendations:
1. Diversify into defensive sectors (Healthcare, Consumer Staples)
2. Consider adding bond ETFs to reduce volatility
3. Position size for MSFT is 83.8% (REBALANCE NEEDED)
```

### View the Report

The report is saved as a Markdown file. You can view it in:

**VS Code:**
```bash
code data/reports/portfolio_report_20260108.md
```

**Any text editor:**
```bash
# Windows
notepad data\reports\portfolio_report_20260108.md

# Mac
open data/reports/portfolio_report_20260108.md

# Linux
xdg-open data/reports/portfolio_report_20260108.md
```

The report includes:
- Portfolio summary table
- Performance metrics (all-time, monthly, weekly)
- Risk analysis (volatility, Sharpe ratio, beta)
- Diversification breakdown
- Embedded charts (PNG images)
- AI-generated recommendations
- Comparison to benchmarks (S&P 500)

---

## Understanding the CLI

### Available Commands

The agent supports both **commands** (prefixed with `/`) and **natural language**.

**Commands:**

- **`/help`** - Show all available commands
- **`/portfolio`** - Quick portfolio summary table
- **`/report`** - Generate full report with charts
- **`/log`** - Start guided transaction logging
- **`/history`** - View your conversation history
- **`/clear`** - Clear current session (keeps portfolio data safe)
- **`/exit`** or **`/quit`** - Save and exit the agent

**Natural Language:**

You don't need to memorize commands! Just talk naturally:

- "Show me my portfolio"
- "What's my best performing stock?"
- "I sold 5 shares of Microsoft at $380"
- "How much have I gained this year?"
- "Should I buy more AAPL?"
- "What's my risk level?"
- "Compare my returns to the S&P 500"
- "Which sector am I most invested in?"

The agent understands context and can handle multi-turn conversations.

### Session Management

Your conversations are automatically saved to `data/sessions/` with persistent memory.

**How it works:**

1. Each CLI session gets a unique `thread_id`
2. The agent saves conversation state to SQLite (`data/agent_checkpoints.db`)
3. When you restart, you can resume previous sessions
4. Even if the agent crashes mid-conversation, your progress is saved!

**Example:**

```
You: I bought 10 shares of AAPL
Agent: What was the price?
[You close the terminal or it crashes]

[Restart agent later]
Agent: Welcome back! You were in the middle of logging an AAPL purchase.
       What was the price per share?
```

This is powered by **SqliteSaver** with custom LangChain message serialization (see `SQLITESAVER_NOTES.md` for technical details).

---

## Customizing Preferences

The agent tailors its recommendations to your investment style and risk tolerance.

### View Current Preferences

```python
# Run this in a Python shell or script
from src.services.preferences_service import PreferencesService
from src.data.database import get_database

db = get_database()
service = PreferencesService(db.get_session())

prefs = service.get_preferences_dict("default")
print(prefs)
```

Output:
```python
{
    'risk_tolerance': 'balanced',
    'investment_goals': ['growth', 'income'],
    'time_horizon_years': 10,
    'base_currency': 'USD',
    'benchmark_ticker': 'SPY',
    'alert_threshold_percent': 10.0,
    'enable_notifications': True,
    'decimal_places': 2,
    'date_format': '%Y-%m-%d'
}
```

### Update Your Preferences

```python
# Set to aggressive growth strategy
service.update_preferences(
    "default",
    risk_tolerance="aggressive",
    investment_goals=["growth", "speculation"],
    time_horizon_years=5
)

# Or conservative income strategy
service.update_preferences(
    "default",
    risk_tolerance="conservative",
    investment_goals=["income", "preservation"],
    time_horizon_years=20
)
```

### Risk Tolerance Options

- **`conservative`** - Focus on stability, low volatility, dividend income
  - Agent will recommend: Blue chip stocks, dividend aristocrats, bonds, defensive sectors

- **`balanced`** (default) - Mix of growth and stability
  - Agent will recommend: Diversified portfolio, mix of growth and value, some risk

- **`aggressive`** - Higher growth potential, accepts more risk
  - Agent will recommend: Growth stocks, tech sector, emerging markets, higher volatility

### Investment Goals

Combine multiple goals:

- **`growth`** - Capital appreciation
- **`income`** - Dividend/interest income
- **`preservation`** - Wealth preservation
- **`speculation`** - High-risk/high-reward opportunities

**Example combinations:**

```python
# Retirement savings (20 years out)
service.update_preferences(
    "default",
    risk_tolerance="balanced",
    investment_goals=["growth", "income"],
    time_horizon_years=20
)

# Young investor seeking growth
service.update_preferences(
    "default",
    risk_tolerance="aggressive",
    investment_goals=["growth"],
    time_horizon_years=30
)

# Conservative retiree
service.update_preferences(
    "default",
    risk_tolerance="conservative",
    investment_goals=["income", "preservation"],
    time_horizon_years=15
)
```

The agent will automatically adjust its recommendations based on your preferences!

---

## Troubleshooting

### Error: "OpenAI API Key not found"

**Problem:** The `.env` file doesn't have your OpenAI API key.

**Solution:**
1. Open `.env` in a text editor
2. Make sure this line exists:
   ```
   OPENAI_API_KEY=sk-proj-YOUR_ACTUAL_KEY_HERE
   ```
3. Replace `YOUR_ACTUAL_KEY_HERE` with your real API key
4. Save the file
5. Restart the agent

### Error: "Invalid model gpt-5.2"

**Problem:** The default `.env.example` has an invalid model.

**Solution:**
1. Open `.env`
2. Change this line:
   ```
   LLM_MODEL=gpt-5.2
   ```
   To one of these valid models:
   ```
   LLM_MODEL=gpt-4-turbo    # Recommended
   # or
   LLM_MODEL=gpt-4o         # Latest
   # or
   LLM_MODEL=gpt-4          # Reliable
   # or
   LLM_MODEL=gpt-3.5-turbo  # Budget
   ```
3. Save and restart

### Error: "No module named 'openai'" or "ModuleNotFoundError"

**Problem:** Dependencies aren't installed, or virtual environment isn't activated.

**Solution:**
1. Make sure you see `(venv)` at the start of your command line
2. If not, activate the virtual environment:
   ```bash
   # Windows
   venv\Scripts\activate

   # Linux/Mac
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Error: "Alpha Vantage rate limit exceeded"

**Problem:** Free tier allows only 25 requests per day. You've hit that limit.

**Solutions:**

1. **Wait 24 hours** for the limit to reset
2. **Increase cache duration** to reduce API calls:
   ```bash
   # In .env file
   CACHE_TTL_MINUTES=60  # Cache for 1 hour instead of 30 minutes
   ```
3. **Use fewer stocks** - Free tier works best with 3-5 stocks
4. **Upgrade to premium** - $49.99/month for 75 requests/minute
5. **Use Yahoo Finance fallback** - The agent automatically falls back to yfinance (slower but unlimited)

### Error: "Database locked"

**Problem:** SQLite can't handle multiple processes accessing the database simultaneously.

**Solution:**
1. Close all agent windows/processes
2. Check if `data/portfolio.db-journal` exists:
   ```bash
   ls data/
   ```
3. If you see a `.db-journal` file, delete it:
   ```bash
   rm data/portfolio.db-journal  # Linux/Mac
   del data\portfolio.db-journal  # Windows
   ```
4. Restart the agent
5. **Important:** Only run ONE instance of the agent at a time!

### Unicode/Encoding Errors on Windows

**Problem:** Windows Command Prompt has trouble with UTF-8 characters used in the Rich UI.

**Symptoms:**
```
UnicodeEncodeError: 'charmap' codec can't encode character...
```

**Solution:**

**Option 1 - Use Windows Terminal (Recommended):**
1. Install [Windows Terminal](https://aka.ms/terminal) from Microsoft Store
2. Run the agent in Windows Terminal instead of CMD

**Option 2 - Use PowerShell:**
```powershell
# Instead of Command Prompt, use PowerShell
python scripts/run_agent.py
```

**Option 3 - Set encoding in CMD:**
```cmd
chcp 65001
python scripts/run_agent.py
```

**Note:** The validation script may show cosmetic encoding errors - this doesn't affect functionality.

### Import Error: "No module named 'src'"

**Problem:** Running scripts from the wrong directory.

**Solution:**

Make sure you're in the project root:
```bash
# Check current directory
pwd  # Linux/Mac
cd   # Windows

# You should be in .../InvestmentAgent/

# If not, navigate there:
cd path/to/InvestmentAgent

# Then run scripts:
python scripts/init_database.py
```

### Agent Slow or Hangs

**Possible causes:**

1. **Slow internet** - Market data APIs need internet access
2. **OpenAI API timeout** - GPT-4 can take 5-10 seconds for complex queries
3. **Large portfolio** - More stocks = more API calls

**Solutions:**

- Be patient - first run is slower due to data fetching
- Reduce portfolio size for testing
- Check your internet connection
- Try `gpt-3.5-turbo` for faster (but less intelligent) responses

---

## Next Steps

Congratulations! You've successfully set up and used the AI Investment Portfolio Agent. Here's what to do next:

### 1. Add Your Real Portfolio

Log all your actual investment transactions:

```
You: I bought 100 shares of VOO at $420 on 2023-06-15 with $0 fees
[Confirm]

You: I bought 50 shares of AAPL at $175 on 2024-01-10 with $5 fees
[Confirm]

You: I received $75.50 dividend from VOO on 2024-03-20
[Confirm]
```

### 2. Generate Your First Real Report

```
You: /report
```

Analyze your actual portfolio's:
- Performance vs S&P 500
- Risk metrics
- Sector diversification
- AI-powered recommendations

### 3. Explore Advanced Features

**Realized Gains Tracking:**
```
You: I sold 25 shares of AAPL at $195 on 2024-06-01
Agent: [Automatically calculates realized gain using FIFO method]
```

**Portfolio Analysis:**
```
You: What's my Sharpe ratio?
You: How correlated is my portfolio to the market?
You: Show me my risk exposure by sector
```

**AI Recommendations:**
```
You: I have $10,000 to invest. What should I buy?
You: Should I rebalance my portfolio?
You: What are my concentration risks?
```

### 4. Learn More

Read the detailed documentation:

- **[FEATURES.md](FEATURES.md)** - Complete feature reference with examples
- **[CLI_README.md](CLI_README.md)** - All CLI commands and options
- **[PREFERENCES_IMPLEMENTATION.md](PREFERENCES_IMPLEMENTATION.md)** - Customizing the agent's behavior
- **[REALIZED_GAINS_IMPLEMENTATION.md](REALIZED_GAINS_IMPLEMENTATION.md)** - Understanding FIFO cost basis

### 5. Run Tests

Verify everything works:

```bash
# Full test suite (627 tests)
pytest tests/

# Specific feature tests
python scripts/test_realized_gains.py
python scripts/test_preferences.py
```

### 6. Experiment!

The agent is designed to be conversational. Try:

- Multi-turn dialogues: "I'm thinking about investing in tech. What do you recommend? ... Tell me more about NVDA ... Compare it to AMD"
- Complex queries: "If I sell half my AAPL position, how would that affect my tax burden and portfolio diversification?"
- What-if scenarios: "What if the market drops 20%? How would my portfolio perform?"

---

## Getting Help

If you run into issues:

1. **Check this guide** - Most common problems are covered in [Troubleshooting](#troubleshooting)
2. **Read the docs** - [README.md](README.md) has configuration details
3. **Review implementation notes** - Technical documentation in project root
4. **Check logs** - Look in `logs/investment_agent.log` for error details
5. **Run validation** - `python scripts/validate_setup.py` to diagnose setup issues
6. **Create an issue** - If you find a bug, report it on GitHub (if applicable)

---

**Happy investing!** 🚀📈

The agent is here to help you make smarter investment decisions with AI-powered analysis and recommendations.

---

**Document Version:** 1.0
**Last Updated:** 2026-01-08
**For:** Investment Portfolio Agent v1.0 (Week 2 Complete)
