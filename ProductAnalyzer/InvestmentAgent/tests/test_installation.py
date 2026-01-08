"""
Comprehensive installation verification test.
Run this after installing dependencies to verify everything works.
"""
import sys
import os
from pathlib import Path

# Fix encoding for Windows console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass


class InstallationVerifier:
    def __init__(self):
        self.passed = []
        self.failed = []
        self.warnings = []

        # Use ASCII-compatible symbols for better Windows compatibility
        self.check_mark = "[OK]"
        self.cross_mark = "[FAIL]"
        self.warning_mark = "[WARN]"

    def test_section(self, section_name):
        print(f"\n{'='*60}")
        print(f"Testing: {section_name}")
        print('='*60)

    def success(self, msg):
        print(f"{self.check_mark} {msg}")
        self.passed.append(msg)

    def fail(self, msg, error=None):
        error_detail = f" - {error}" if error else ""
        print(f"{self.cross_mark} {msg}{error_detail}")
        self.failed.append(f"{msg}{error_detail}")

    def warn(self, msg):
        print(f"{self.warning_mark} {msg}")
        self.warnings.append(msg)

    def verify_python_version(self):
        """Check Python version compatibility."""
        self.test_section("Python Version")

        version = sys.version_info
        version_str = f"{version.major}.{version.minor}.{version.micro}"

        if version.major == 3 and version.minor >= 9:
            self.success(f"Python {version_str} (compatible)")
        else:
            self.fail(f"Python {version_str} - requires Python 3.9+")

    def verify_core_imports(self):
        """Verify all core dependencies can be imported."""
        self.test_section("Core Dependencies")

        core_packages = [
            ("langchain", "LangChain"),
            ("langgraph", "LangGraph"),
            ("langchain_openai", "LangChain OpenAI"),
            ("openai", "OpenAI"),
            ("sqlalchemy", "SQLAlchemy"),
            ("pandas", "Pandas"),
            ("numpy", "NumPy"),
        ]

        for package, name in core_packages:
            try:
                __import__(package)
                self.success(f"{name} imported successfully")
            except ImportError as e:
                self.fail(f"Failed to import {name}", str(e))

    def verify_data_dependencies(self):
        """Verify data processing and API dependencies."""
        self.test_section("Data & API Dependencies")

        packages = [
            ("yfinance", "Yahoo Finance"),
            ("alpha_vantage", "Alpha Vantage"),
            ("requests", "Requests"),
            ("google.oauth2", "Google Auth"),
            ("googleapiclient", "Google API Client"),
        ]

        for package, name in packages:
            try:
                __import__(package)
                self.success(f"{name} imported successfully")
            except ImportError as e:
                self.fail(f"Failed to import {name}", str(e))

    def verify_visualization_dependencies(self):
        """Verify visualization libraries."""
        self.test_section("Visualization Dependencies")

        packages = [
            ("matplotlib", "Matplotlib"),
            ("plotly", "Plotly"),
            ("seaborn", "Seaborn"),
        ]

        for package, name in packages:
            try:
                __import__(package)
                self.success(f"{name} imported successfully")
            except ImportError as e:
                self.fail(f"Failed to import {name}", str(e))

        # Test kaleido separately as it's often problematic
        try:
            import kaleido
            self.success("Kaleido imported successfully")
        except ImportError as e:
            self.warn(f"Kaleido not available - static image export will not work: {e}")

    def verify_utility_dependencies(self):
        """Verify utility libraries."""
        self.test_section("Utility Dependencies")

        packages = [
            ("pydantic", "Pydantic"),
            ("dotenv", "Python-dotenv"),
            ("yaml", "PyYAML"),
            ("rich", "Rich"),
            ("loguru", "Loguru"),
            ("pytest", "Pytest"),
        ]

        for package, name in packages:
            try:
                __import__(package)
                self.success(f"{name} imported successfully")
            except ImportError as e:
                self.fail(f"Failed to import {name}", str(e))

    def verify_project_structure(self):
        """Verify project structure exists."""
        self.test_section("Project Structure")

        project_root = Path(__file__).parent.parent

        required_dirs = [
            "src",
            "src/agent",
            "src/analytics",
            "src/data",
            "src/services",
            "src/tools",
            "src/integrations",
            "src/visualization",
            "src/reporting",
            "config",
            "tests",
            "scripts",
        ]

        for dir_path in required_dirs:
            full_path = project_root / dir_path
            if full_path.exists():
                self.success(f"Directory exists: {dir_path}")
            else:
                self.fail(f"Missing directory: {dir_path}")

    def verify_project_imports(self):
        """Verify project modules can be imported."""
        self.test_section("Project Module Imports")

        # Add project root to path
        project_root = Path(__file__).parent.parent
        sys.path.insert(0, str(project_root))

        modules = [
            ("src.config.settings", "Configuration Settings"),
            ("src.data.database", "Database Module"),
            ("src.data.models", "Data Models"),
            ("src.services.market_service", "Market Service"),
            ("src.services.portfolio_service", "Portfolio Service"),
            ("src.tools.market_data_tools", "Market Data Tools"),
            ("src.tools.portfolio_tools", "Portfolio Tools"),
            ("src.tools.transaction_tools", "Transaction Tools"),
            ("src.analytics.metrics", "Analytics Metrics"),
            ("src.analytics.performance", "Performance Analytics"),
            ("src.analytics.risk", "Risk Analytics"),
            ("src.visualization.charts", "Visualization Charts"),
            ("src.agent.graph", "Agent Graph"),
            ("src.agent.state", "Agent State"),
        ]

        for module, name in modules:
            try:
                __import__(module)
                self.success(f"{name} imported successfully")
            except Exception as e:
                self.fail(f"Failed to import {name}", str(e))

    def verify_config_files(self):
        """Verify configuration files exist."""
        self.test_section("Configuration Files")

        project_root = Path(__file__).parent.parent

        required_files = [
            "requirements.txt",
            "config/__init__.py",
        ]

        optional_files = [
            ".env",
            ".env.example",
        ]

        for file_path in required_files:
            full_path = project_root / file_path
            if full_path.exists():
                self.success(f"Required file exists: {file_path}")
            else:
                self.fail(f"Missing required file: {file_path}")

        for file_path in optional_files:
            full_path = project_root / file_path
            if full_path.exists():
                self.success(f"Optional file exists: {file_path}")
            else:
                self.warn(f"Optional file missing: {file_path}")

    def verify_environment_variables(self):
        """Check for required environment variables."""
        self.test_section("Environment Configuration")

        required_vars = [
            "OPENAI_API_KEY",
        ]

        optional_vars = [
            "ALPHA_VANTAGE_API_KEY",
            "GOOGLE_SHEETS_CREDENTIALS",
        ]

        for var in required_vars:
            if os.getenv(var):
                self.success(f"Required environment variable set: {var}")
            else:
                self.warn(f"Missing required environment variable: {var} (set in .env)")

        for var in optional_vars:
            if os.getenv(var):
                self.success(f"Optional environment variable set: {var}")
            else:
                self.warn(f"Optional environment variable not set: {var}")

    def test_basic_functionality(self):
        """Test basic functionality of key components."""
        self.test_section("Basic Functionality Tests")

        try:
            from pydantic import BaseModel

            class TestModel(BaseModel):
                name: str
                value: int

            obj = TestModel(name="test", value=42)
            assert obj.name == "test"
            assert obj.value == 42
            self.success("Pydantic models work correctly")
        except Exception as e:
            self.fail("Pydantic model test failed", str(e))

        try:
            import pandas as pd
            df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
            assert len(df) == 3
            self.success("Pandas DataFrame operations work")
        except Exception as e:
            self.fail("Pandas test failed", str(e))

        try:
            import numpy as np
            arr = np.array([1, 2, 3, 4, 5])
            assert arr.mean() == 3.0
            self.success("NumPy operations work")
        except Exception as e:
            self.fail("NumPy test failed", str(e))

        try:
            from sqlalchemy import create_engine, text
            engine = create_engine("sqlite:///:memory:")
            with engine.connect() as conn:
                result = conn.execute(text("SELECT 1"))
                assert result.fetchone()[0] == 1
            self.success("SQLAlchemy database operations work")
        except Exception as e:
            self.fail("SQLAlchemy test failed", str(e))

    def print_summary(self):
        """Print test summary."""
        print(f"\n{'='*60}")
        print("INSTALLATION VERIFICATION SUMMARY")
        print('='*60)

        print(f"\n{self.check_mark} Passed: {len(self.passed)}")
        print(f"{self.cross_mark} Failed: {len(self.failed)}")
        print(f"{self.warning_mark} Warnings: {len(self.warnings)}")

        if self.failed:
            print(f"\n{self.cross_mark} FAILED CHECKS:")
            for failure in self.failed:
                print(f"  - {failure}")

        if self.warnings:
            print(f"\n{self.warning_mark} WARNINGS:")
            for warning in self.warnings:
                print(f"  - {warning}")

        print("\n" + "="*60)

        if self.failed:
            print(f"{self.cross_mark} Installation verification FAILED")
            print("Please fix the issues above before proceeding.")
            return False
        elif self.warnings:
            print(f"{self.warning_mark} Installation verification PASSED with warnings")
            print("Some optional features may not work properly.")
            return True
        else:
            print(f"{self.check_mark} Installation verification PASSED")
            print("All systems ready!")
            return True

    def run_all_tests(self):
        """Run all verification tests."""
        print("\n" + "="*60)
        print("INVESTMENT AGENT - INSTALLATION VERIFICATION")
        print("="*60)

        self.verify_python_version()
        self.verify_core_imports()
        self.verify_data_dependencies()
        self.verify_visualization_dependencies()
        self.verify_utility_dependencies()
        self.verify_project_structure()
        self.verify_config_files()
        self.verify_environment_variables()
        self.verify_project_imports()
        self.test_basic_functionality()

        success = self.print_summary()

        return 0 if success else 1


if __name__ == "__main__":
    verifier = InstallationVerifier()
    sys.exit(verifier.run_all_tests())
