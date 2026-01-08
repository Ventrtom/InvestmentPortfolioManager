# Installation and Verification Guide

This guide helps you properly install and verify the Investment Agent project before starting user testing.

## Quick Start

Follow these steps in order:

### 1. Pre-Installation Check (BEFORE installing dependencies)
```bash
python scripts/verify_environment.py
```

This checks:
- Python version compatibility
- Virtual environment status
- Pip availability
- Git installation
- Disk space
- Network connectivity
- Project structure
- Configuration files

**Fix any FAILED checks before proceeding!**

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Post-Installation Verification (AFTER installing dependencies)
```bash
python tests/test_installation.py
```

This verifies:
- All dependencies can be imported
- Project modules are working
- Basic functionality tests pass
- Configuration is correct

### 4. Initialize Database
```bash
python scripts/init_database.py
```

### 5. Ready to Test!
Your installation is now verified and ready for user testing.

---

## Detailed Steps

### Step 1: Pre-Installation Environment Check

**Purpose:** Verify your system is ready BEFORE installing dependencies.

**Command:**
```bash
python scripts/verify_environment.py
```

**What it checks:**
- ✓ Python 3.9+ installed
- ✓ Virtual environment (recommended)
- ✓ Pip is available and working
- ✓ Git is installed (optional)
- ✓ Sufficient disk space (2+ GB)
- ✓ Network connectivity to PyPI
- ✓ C compiler availability (for some packages)
- ✓ Project structure exists
- ✓ .env file exists
- ✓ No conflicting package versions

**Expected Result:**
```
[OK] Environment is ready for installation
```

**If you see warnings:** You can usually proceed, but some features may not work.

**If you see failures:** Fix the issues before installing dependencies.

**Common Issues:**

1. **Not in virtual environment**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   source .venv/bin/activate  # Linux/Mac
   ```

2. **Old pip version**
   ```bash
   python -m pip install --upgrade pip
   ```

3. **No .env file**
   - Copy `.env.example` to `.env`
   - Fill in your API keys (especially `OPENAI_API_KEY`)

---

### Step 2: Install Dependencies

**Command:**
```bash
pip install -r requirements.txt
```

**What happens:**
- Installs ~35 packages including:
  - LangChain/LangGraph for AI agent framework
  - OpenAI for LLM integration
  - SQLAlchemy for database
  - Pandas/NumPy for data processing
  - Yahoo Finance/Alpha Vantage for market data
  - Matplotlib/Plotly for visualization

**Time:** Usually 2-5 minutes depending on your internet speed.

**Common Issues:**

1. **Kaleido installation fails on Windows**
   - This is normal, it's optional for static image export
   - The application will work fine without it

2. **Connection timeout**
   - Check your internet connection
   - Try again: `pip install -r requirements.txt --retries 5`

3. **Compilation errors**
   - May need Microsoft C++ Build Tools on Windows
   - Download from: https://visualstudio.microsoft.com/visual-cpp-build-tools/

---

### Step 3: Post-Installation Verification

**Purpose:** Verify ALL dependencies installed correctly and work together.

**Command:**
```bash
python tests/test_installation.py
```

**What it checks:**
- ✓ All required packages can be imported
- ✓ Project modules load without errors
- ✓ Basic functionality tests pass
- ✓ Configuration files exist
- ✓ Environment variables are set

**Expected Result:**
```
[OK] Installation verification PASSED
All systems ready!
```

**What the test does:**

1. **Core Dependencies Check** (35+ packages)
   - LangChain, LangGraph, OpenAI
   - SQLAlchemy, Pandas, NumPy
   - Yahoo Finance, Alpha Vantage
   - Matplotlib, Plotly, Seaborn
   - Pydantic, Rich, Loguru

2. **Project Structure Check**
   - All required directories exist
   - Configuration files present

3. **Module Import Check**
   - All project modules can be imported
   - No missing dependencies
   - No syntax errors

4. **Functionality Tests**
   - Pydantic models work
   - Pandas operations work
   - NumPy calculations work
   - SQLAlchemy database connections work

**If tests fail:**

1. **Import errors (No module named 'xxx')**
   - Package didn't install: `pip install xxx`
   - Check requirements.txt has the package

2. **Module errors in project code**
   - Check the error message
   - May indicate a code issue or missing file

3. **Environment variable warnings**
   - Update your .env file with required API keys

---

### Step 4: Database Initialization

**Command:**
```bash
python scripts/init_database.py
```

**What it does:**
- Creates the SQLite database
- Sets up all required tables
- Applies database migrations

**Expected Result:**
```
Database initialized successfully at: data/investment_agent.db
```

---

## Troubleshooting

### Issue: Tests keep failing after installation

**Solution:**
1. Completely remove and reinstall:
   ```bash
   pip uninstall -r requirements.txt -y
   pip install -r requirements.txt
   ```

2. Try with clean virtual environment:
   ```bash
   deactivate  # if in venv
   rm -rf .venv  # or delete .venv folder
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   pip install -r requirements.txt
   python tests/test_installation.py
   ```

### Issue: Specific package won't install

**Solution:**
1. Try installing it separately with verbose output:
   ```bash
   pip install package-name -v
   ```

2. Check the error message for specific issues
3. May need system dependencies (see package documentation)

### Issue: Import errors even though package is installed

**Solution:**
1. Verify you're using the correct Python:
   ```bash
   which python  # Linux/Mac
   where python  # Windows
   ```

2. Check package is in the right environment:
   ```bash
   pip list | grep package-name
   ```

3. Try reimporting in a fresh Python session

---

## What Gets Tested

### Environment Verification (Pre-Install)
- System requirements
- Tool availability
- Environment setup
- Configuration files

### Installation Verification (Post-Install)
- Package imports
- Project modules
- Basic functionality
- Integration points

### Why This Matters

Running these tests BEFORE user testing:
1. **Catches issues early** - Fix before users see them
2. **Saves time** - No mid-test failures
3. **Confidence** - Know everything works
4. **Documentation** - Clear record of working state

---

## Exit Codes

Both scripts return exit codes for automation:

- **0** = All tests passed
- **1** = Some tests failed

Use in CI/CD:
```bash
python scripts/verify_environment.py && \
pip install -r requirements.txt && \
python tests/test_installation.py && \
python scripts/init_database.py
```

---

## Next Steps After Verification

Once all tests pass:

1. **Run the agent:**
   ```bash
   python src/agent/graph.py
   ```

2. **Run existing tests:**
   ```bash
   pytest
   ```

3. **Start user testing** with confidence!

---

## Getting Help

If you encounter issues:

1. Check the error messages carefully
2. Review the troubleshooting section
3. Check package documentation for system requirements
4. Look for similar issues in package repositories

---

## Maintenance

**When to re-run verification:**

- After updating requirements.txt
- After pulling changes from git
- After system updates
- Before major releases
- When issues are reported

**Keep tests updated:**

- Add new dependencies to test_installation.py
- Update version checks as needed
- Add new project modules to import tests
